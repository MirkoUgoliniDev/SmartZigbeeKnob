/*
 * Smart Zigbee Knob - LED di stato SK6812MINI-E (indirizzabile, montaggio inverso)
 *
 * Hardware: LED a 3,3 V alimentato tramite P-MOS (PIN_LED_PWR basso = acceso), dato su PIN_LED_DATA.
 * Il driver RMT tiene un lock di power management mentre e' attivo: per questo viene creato
 * solo quando il LED deve accendersi e distrutto subito dopo (il chip torna in light sleep).
 * I passi delle animazioni sono scanditi da un esp_timer.
 */
#include <string.h>
#include "esp_log.h"
#include "esp_check.h"
#include "esp_timer.h"
#include "esp_pm.h"
#include "driver/gpio.h"
#include "esp_rom_sys.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "led_strip.h"
#include "board.h"
#include "led.h"

static const char *TAG = "led";

#define BRIGHT      CONFIG_KNOB_LED_BRIGHTNESS
#define STEP_MS     40          /* risoluzione delle animazioni */

typedef struct { uint8_t r, g, b; } rgb_t;

typedef enum { SHAPE_SOLID, SHAPE_BREATHE } shape_t;

typedef struct {
    rgb_t color;
    shape_t shape;
    uint16_t on_ms, off_ms;   /* per SOLID: lampeggio; per BREATHE: periodo = on_ms */
    uint8_t repeat;           /* 0 = infinito */
} anim_t;

static SemaphoreHandle_t s_mutex;
static esp_timer_handle_t s_timer;
static esp_pm_lock_handle_t s_pm_lock;
static led_strip_handle_t s_strip;
static bool s_hw_on;            /* lock PM preso e P-MOS acceso (anche se il driver RMT e' fallito) */

static anim_t s_fg;             /* segnale in corso */
static bool s_fg_active;
static uint32_t s_fg_t;         /* ms trascorsi nel ciclo corrente */
static uint8_t s_fg_count;      /* cicli completati */
static led_background_t s_bg = LED_BG_NONE;
static uint32_t s_bg_t;

/* Colori a piena scala: la luminosita' viene applicata in uscita */
static const rgb_t C_BLUE   = {0, 60, 255};
static const rgb_t C_GREEN  = {0, 255, 40};
static const rgb_t C_WHITE  = {255, 255, 255};
static const rgb_t C_RED    = {255, 0, 0};
static const rgb_t C_ORANGE = {255, 90, 0};
static const rgb_t C_YELLOW = {255, 200, 0};
static const rgb_t C_PRESET[4] = {
    {0, 220, 255},   /* 1 ciano  */
    {200, 0, 255},   /* 2 viola  */
    {255, 200, 0},   /* 3 giallo */
    {255, 255, 255}, /* 4 bianco */
};

/* ------------------------------------------------------------------ hardware */

/* Pin dato come uscita bassa, senza pull-up (gpio_reset_pin lo abilita: ~70 uA sprecati) */
static void data_pin_low(void)
{
    gpio_reset_pin(PIN_LED_DATA);
    gpio_set_pull_mode(PIN_LED_DATA, GPIO_FLOATING);
    gpio_set_direction(PIN_LED_DATA, GPIO_MODE_OUTPUT);
    gpio_set_level(PIN_LED_DATA, 0);
}

/* Accende l'alimentazione e crea il driver. Ritorna true se il LED e' pilotabile.
 * Se il driver RMT non e' disponibile si torna subito allo stato spento: niente lock PM
 * ne' P-MOS lasciati attivi (prima restavano presi per sempre e il light sleep era bloccato). */
static bool hw_on(void)
{
    if (s_hw_on) {
        return s_strip != NULL;
    }
    esp_pm_lock_acquire(s_pm_lock);
    s_hw_on = true;
    gpio_set_level(PIN_LED_PWR, 0);   /* P-MOS acceso */
    esp_rom_delay_us(300);            /* il LED si resetta all'accensione */
    led_strip_config_t cfg = {
        .strip_gpio_num = PIN_LED_DATA,
        .max_leds = 1,
        .led_model = LED_MODEL_SK6812,   /* SK6812MINI-E (LCSC C5149201), montaggio inverso sul lato sotto */
        .color_component_format = LED_STRIP_COLOR_COMPONENT_FMT_GRB,
    };
    led_strip_rmt_config_t rmt = {
        .clk_src = RMT_CLK_SRC_DEFAULT,
        .resolution_hz = 10 * 1000 * 1000,
    };
    if (led_strip_new_rmt_device(&cfg, &rmt, &s_strip) != ESP_OK) {
        ESP_LOGW(TAG, "driver RMT non disponibile");
        s_strip = NULL;
        data_pin_low();
        gpio_set_level(PIN_LED_PWR, 1);
        esp_pm_lock_release(s_pm_lock);
        s_hw_on = false;
        return false;
    }
    return true;
}

static void hw_off(void)
{
    if (!s_hw_on) {
        return;
    }
    if (s_strip) {
        led_strip_clear(s_strip);
        led_strip_del(s_strip);
        s_strip = NULL;
    }
    /* dato basso e alimentazione tolta: niente correnti parassite nel LED spento */
    data_pin_low();
    gpio_set_level(PIN_LED_PWR, 1);
    esp_pm_lock_release(s_pm_lock);
    s_hw_on = false;
}

static void hw_show(rgb_t c, uint8_t level /* 0-255 */)
{
    const uint32_t k = (uint32_t)level * BRIGHT;  /* /255/255 */
    if (s_strip) {
        led_strip_set_pixel(s_strip, 0, c.r * k / 65025, c.g * k / 65025, c.b * k / 65025);
        led_strip_refresh(s_strip);
    }
}

/* ------------------------------------------------------------------ animazioni */

/* Valore 0-255 dell'animazione all'istante t; -1 = finita */
static int anim_level(const anim_t *a, uint32_t t, uint8_t done)
{
    if (a->repeat && done >= a->repeat) {
        return -1;
    }
    if (a->shape == SHAPE_BREATHE) {
        const uint32_t half = a->on_ms / 2;
        const uint32_t x = t % a->on_ms;
        const uint32_t v = (x < half) ? x * 255 / half : (a->on_ms - x) * 255 / half;
        return 20 + v * 235 / 255;  /* non si spegne mai del tutto */
    }
    return (t < a->on_ms) ? 255 : 0;
}

static uint32_t anim_period(const anim_t *a)
{
    return a->shape == SHAPE_BREATHE ? a->on_ms : (uint32_t)(a->on_ms + a->off_ms);
}

static anim_t bg_anim(void)
{
    switch (s_bg) {
    case LED_BG_CHARGING: return (anim_t){C_ORANGE, SHAPE_BREATHE, 2400, 0, 0};
    case LED_BG_FULL:     return (anim_t){C_GREEN, SHAPE_SOLID, 1000, 0, 0};
    default:              return (anim_t){{0, 0, 0}, SHAPE_SOLID, 0, 0, 0};
    }
}

static void tick(void *arg)
{
    (void)arg;
    xSemaphoreTake(s_mutex, portMAX_DELAY);
    bool lit = false;

    if (s_fg_active) {
        int lv = anim_level(&s_fg, s_fg_t, s_fg_count);
        if (lv < 0) {
            s_fg_active = false;
        } else {
            lit = hw_on();
            hw_show(s_fg.color, (uint8_t)lv);
            s_fg_t += STEP_MS;
            if (s_fg_t >= anim_period(&s_fg)) {
                s_fg_t = 0;
                s_fg_count++;
            }
        }
    }
    if (!s_fg_active && s_bg != LED_BG_NONE) {
        anim_t b = bg_anim();
        lit = hw_on();
        hw_show(b.color, (uint8_t)anim_level(&b, s_bg_t, 0));
        s_bg_t = (s_bg_t + STEP_MS) % anim_period(&b);
    }

    if (!lit) {
        hw_off();  /* idempotente */
        esp_timer_stop(s_timer);
    }
    xSemaphoreGive(s_mutex);
}

static void start(const anim_t *a)
{
    xSemaphoreTake(s_mutex, portMAX_DELAY);
    if (a) {
        s_fg = *a;
        s_fg_t = 0;
        s_fg_count = 0;
        s_fg_active = true;
    }
    if (!esp_timer_is_active(s_timer)) {
        esp_timer_start_periodic(s_timer, STEP_MS * 1000);
    }
    xSemaphoreGive(s_mutex);
}

/* ------------------------------------------------------------------ API */

esp_err_t led_init(void)
{
    s_mutex = xSemaphoreCreateMutex();
    ESP_RETURN_ON_FALSE(s_mutex, ESP_ERR_NO_MEM, TAG, "mutex");
    ESP_RETURN_ON_ERROR(esp_pm_lock_create(ESP_PM_NO_LIGHT_SLEEP, 0, "led", &s_pm_lock), TAG, "pm lock");

    /* Dopo il letargo il pin di alimentazione era tenuto (hold): si libera solo dopo averlo
     * riconfigurato alto, cosi' il LED non lampeggia al risveglio. */
    gpio_config_t io = {
        .pin_bit_mask = 1ULL << PIN_LED_PWR,
        .mode = GPIO_MODE_OUTPUT,
    };
    ESP_RETURN_ON_ERROR(gpio_config(&io), TAG, "gpio");
    gpio_set_level(PIN_LED_PWR, 1);   /* spento (c'e' anche il pull-up esterno) */
    gpio_hold_dis(PIN_LED_PWR);   /* sul C6 gpio_hold_en basta anche per il letargo */
    /* Il pin dato NON passa da gpio_config: lo riserverebbe e il driver RMT avviserebbe
     * "GPIO 22 is not usable" a ogni accensione */
    data_pin_low();

    const esp_timer_create_args_t args = {.callback = tick, .name = "led"};
    ESP_RETURN_ON_ERROR(esp_timer_create(&args, &s_timer), TAG, "timer");
    return ESP_OK;
}

void led_set_pattern(led_pattern_t p)
{
    anim_t a;
    switch (p) {
    case LED_PAIRING:  a = (anim_t){C_BLUE, SHAPE_BREATHE, 1600, 0, 0}; break;
    case LED_JOINED:   a = (anim_t){C_GREEN, SHAPE_SOLID, 120, 120, 3}; break;
    case LED_RESET:    a = (anim_t){C_WHITE, SHAPE_SOLID, 1000, 0, 1}; break;
    case LED_LOW_BATT: a = (anim_t){C_RED, SHAPE_SOLID, 80, 160, 2}; break;
    case LED_OFF:
    default:
        xSemaphoreTake(s_mutex, portMAX_DELAY);
        s_fg_active = false;
        xSemaphoreGive(s_mutex);
        start(NULL);  /* il tick spegne o torna allo sfondo */
        return;
    }
    start(&a);
}

void led_preset_stored(uint8_t preset)
{
    if (preset < 1 || preset > 4) {
        return;
    }
    anim_t a = {C_PRESET[preset - 1], SHAPE_SOLID, 160, 160, 2};
    start(&a);
}

void led_preset_show(uint8_t preset)
{
    if (preset < 1 || preset > 4) {
        return;
    }
    anim_t a = {C_PRESET[preset - 1], SHAPE_SOLID, 600, 40, 1};
    start(&a);
}

void led_battery_level(uint8_t percent)
{
    rgb_t c = percent > 50 ? C_GREEN : percent >= 20 ? C_YELLOW : C_RED;
    anim_t a = {c, SHAPE_SOLID, 400, 40, 1};
    start(&a);
}

void led_set_background(led_background_t bg)
{
    xSemaphoreTake(s_mutex, portMAX_DELAY);
    const bool changed = (bg != s_bg);
    s_bg = bg;
    if (changed) {
        s_bg_t = 0;
    }
    xSemaphoreGive(s_mutex);
    if (changed) {
        start(NULL);
    }
}

void led_shutdown(void)
{
    xSemaphoreTake(s_mutex, portMAX_DELAY);
    esp_timer_stop(s_timer);
    s_fg_active = false;
    s_bg = LED_BG_NONE;
    hw_off();
    xSemaphoreGive(s_mutex);
}
