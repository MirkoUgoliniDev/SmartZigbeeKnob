/*
 * Smart Zigbee Knob - task di input
 *
 * Funzionamento:
 *  - ATTIVO: un lock PM impedisce il light sleep; l'encoder e' contato in hardware dal PCNT
 *    (quadratura x4 con filtro glitch) e i pulsanti sono campionati ogni 5 ms.
 *  - INATTIVO: dopo CONFIG_KNOB_ACTIVE_HOLD_MS senza attivita' il PCNT viene spento, ogni pin
 *    di ingresso viene armato come sorgente di risveglio sul livello OPPOSTO a quello attuale
 *    e il lock viene rilasciato: il chip entra in light sleep automatico (Zigbee resta in rete).
 *    Qualsiasi movimento della manopola o pressione sveglia il chip in ~1 ms tramite un
 *    interrupt di livello, che riattiva il task.
 *
 *  Il primo fronte dell'encoder (quello che sveglia il chip) avviene a PCNT spento: viene
 *  ricostruito confrontando i livelli A/B con quelli memorizzati a riposo.
 */
#include "esp_log.h"
#include "esp_check.h"
#include "esp_timer.h"
#include "esp_pm.h"
#include "esp_sleep.h"
#include "esp_attr.h"
#include "driver/gpio.h"
#include "driver/pulse_cnt.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include "board.h"
#include "app_events.h"
#include "buttons.h"
#include "input.h"

static const char *TAG = "input";

#define ENC_CPD        CONFIG_KNOB_ENC_COUNTS_PER_DETENT
#define ENC_THRESHOLD  ((ENC_CPD > 1) ? (ENC_CPD - 1) : 1)  /* isteresi: 3 fronti su 4 per uno scatto */

static QueueHandle_t s_queue;
static TaskHandle_t s_task;
static esp_pm_lock_handle_t s_pm_lock;
static pcnt_unit_handle_t s_pcnt;

static volatile uint32_t s_last_activity_ms;
static volatile bool s_user_activity;
static volatile bool s_active;
static uint32_t s_woke_btn_mask;

/* Encoder */
static int s_rest_a = 1, s_rest_b = 1;  /* livelli A/B a riposo (ultimo scatto) */
static int s_enc_base;                  /* fronti persi durante il risveglio */
static int s_enc_emitted;               /* scatti gia' segnalati dall'attivazione */

/* GPIO dei pulsanti in ordine btn_id_t */
static const gpio_num_t s_btn_gpio[BTN_COUNT] = {
    [BTN_ENC]  = PIN_ENC_SW,
    [BTN_BOOT] = PIN_BOOT,
};

/* Pin che svegliano il chip dal light sleep. VBUS_DET e' incluso perche' collegando il cavo USB
 * il task diventa attivo e l'app aggiorna subito il LED di ricarica senza dover fare polling. */
static DRAM_ATTR gpio_num_t s_wake_pins[] = {
    PIN_ENC_A, PIN_ENC_B, PIN_ENC_SW, PIN_BOOT, PIN_VBUS_DET,
};
#define WAKE_PIN_COUNT (sizeof(s_wake_pins) / sizeof(s_wake_pins[0]))

uint32_t app_millis(void)
{
    return (uint32_t)(esp_timer_get_time() / 1000);
}

uint32_t input_last_activity_ms(void)
{
    return s_last_activity_ms;
}

bool input_had_user_activity(void)
{
    return s_user_activity;
}

bool input_is_active(void)
{
    return s_active;
}

uint64_t input_deep_sleep_wake_mask(void)
{
    return 1ULL << s_btn_gpio[BTN_ENC];  /* dal letargo sveglia solo il push della manopola */
}

void input_prepare_deep_sleep(void)
{
    /* I wakeup di livello del light sleep resterebbero armati anche in letargo */
    for (int i = 0; i < WAKE_PIN_COUNT; i++) {
        gpio_intr_disable(s_wake_pins[i]);
        gpio_wakeup_disable(s_wake_pins[i]);
    }
}

uint32_t input_gpio_mask_to_btn_mask(uint64_t gpio_mask)
{
    uint32_t m = 0;
    for (int i = 0; i < BTN_COUNT; i++) {
        if (gpio_mask & (1ULL << s_btn_gpio[i])) {
            m |= 1u << i;
        }
    }
    return m;
}

static void touch_activity(void)
{
    s_last_activity_ms = app_millis();
    s_user_activity = true;
}

void input_touch_activity(void)
{
    s_last_activity_ms = app_millis();
}

/* ------------------------------------------------------------------ eventi */

static void post_event(const app_event_t *ev)
{
    /* I gesti dei pulsanti passano davanti alle rotazioni e aspettano un posto: con la coda
     * piena di scatti (rete assente, app in attesa) un clic o il reset non devono andare persi */
    const BaseType_t ok = (ev->type == EV_BUTTON)
                              ? xQueueSendToFront(s_queue, ev, pdMS_TO_TICKS(20))
                              : xQueueSend(s_queue, ev, 0);
    if (ok != pdTRUE) {
        ESP_LOGW(TAG, "coda eventi piena, evento perso");
    }
}

static void on_button_event(btn_id_t id, btn_ev_t bev, void *ctx)
{
    (void)ctx;
    app_event_t ev = {
        .type = EV_BUTTON,
        .ts_ms = app_millis(),
        .btn = {.id = id, .ev = bev},
    };
    post_event(&ev);
}

static void post_rotation(int detents, bool shifted)
{
#if CONFIG_KNOB_ENC_INVERT
    detents = -detents;
#endif
    app_event_t ev = {
        .type = EV_ROTATE,
        .ts_ms = app_millis(),
        .rot = {.detents = (int16_t)detents, .shifted = shifted},
    };
    post_event(&ev);
}

/* ------------------------------------------------------------------ ISR risveglio */

static void IRAM_ATTR wake_isr(void *arg)
{
    (void)arg;
    for (int i = 0; i < WAKE_PIN_COUNT; i++) {
        gpio_intr_disable(s_wake_pins[i]);
    }
    BaseType_t hp = pdFALSE;
    vTaskNotifyGiveFromISR(s_task, &hp);
    portYIELD_FROM_ISR(hp);
}

/* Arma ogni pin sul livello opposto a quello attuale: qualunque cambiamento sveglia. */
static void arm_wakeup(void)
{
    for (int i = 0; i < WAKE_PIN_COUNT; i++) {
        gpio_num_t p = s_wake_pins[i];
        gpio_intr_disable(p);
        gpio_int_type_t t = gpio_get_level(p) ? GPIO_INTR_LOW_LEVEL : GPIO_INTR_HIGH_LEVEL;
        gpio_wakeup_enable(p, t);  /* imposta anche il tipo di interrupt */
    }
    for (int i = 0; i < WAKE_PIN_COUNT; i++) {
        gpio_intr_enable(s_wake_pins[i]);
    }
}

/* ------------------------------------------------------------------ encoder */

static esp_err_t encoder_init(void)
{
    pcnt_unit_config_t unit_cfg = {
        .high_limit = 30000,
        .low_limit = -30000,
    };
    ESP_RETURN_ON_ERROR(pcnt_new_unit(&unit_cfg, &s_pcnt), TAG, "pcnt unit");

    pcnt_glitch_filter_config_t filter = {.max_glitch_ns = 1000};
    ESP_RETURN_ON_ERROR(pcnt_unit_set_glitch_filter(s_pcnt, &filter), TAG, "pcnt filter");

    pcnt_chan_config_t cha_cfg = {.edge_gpio_num = PIN_ENC_A, .level_gpio_num = PIN_ENC_B};
    pcnt_chan_config_t chb_cfg = {.edge_gpio_num = PIN_ENC_B, .level_gpio_num = PIN_ENC_A};
    pcnt_channel_handle_t cha, chb;
    ESP_RETURN_ON_ERROR(pcnt_new_channel(s_pcnt, &cha_cfg, &cha), TAG, "pcnt ch A");
    ESP_RETURN_ON_ERROR(pcnt_new_channel(s_pcnt, &chb_cfg, &chb), TAG, "pcnt ch B");

    /* Quadratura x4: con questa configurazione "solo A cambia da riposo" = +1, "solo B" = -1 */
    pcnt_channel_set_edge_action(cha, PCNT_CHANNEL_EDGE_ACTION_DECREASE, PCNT_CHANNEL_EDGE_ACTION_INCREASE);
    pcnt_channel_set_level_action(cha, PCNT_CHANNEL_LEVEL_ACTION_KEEP, PCNT_CHANNEL_LEVEL_ACTION_INVERSE);
    pcnt_channel_set_edge_action(chb, PCNT_CHANNEL_EDGE_ACTION_INCREASE, PCNT_CHANNEL_EDGE_ACTION_DECREASE);
    pcnt_channel_set_level_action(chb, PCNT_CHANNEL_LEVEL_ACTION_KEEP, PCNT_CHANNEL_LEVEL_ACTION_INVERSE);

    /* Il PCNT riconfigura i pin: rimettiamo i pull-up per sicurezza */
    gpio_set_pull_mode(PIN_ENC_A, GPIO_PULLUP_ONLY);
    gpio_set_pull_mode(PIN_ENC_B, GPIO_PULLUP_ONLY);
    return ESP_OK;
}

static void encoder_activate(void)
{
    const int a = gpio_get_level(PIN_ENC_A);
    const int b = gpio_get_level(PIN_ENC_B);
    const bool ca = (a != s_rest_a), cb = (b != s_rest_b);
    /* Segno del fronte perso, valido per qualunque livello di riposo (anche a meta' scatto):
     * con la configurazione PCNT sopra, "solo A cambia" vale +1 se dopo il fronte A != B */
    s_enc_base = (ca && !cb) ? ((a ^ b) ? 1 : -1)
               : (cb && !ca) ? ((a ^ b) ? -1 : 1) : 0;
    s_enc_emitted = 0;

    pcnt_unit_enable(s_pcnt);
    pcnt_unit_clear_count(s_pcnt);
    pcnt_unit_start(s_pcnt);
}

static void encoder_deactivate(void)
{
    pcnt_unit_stop(s_pcnt);
    pcnt_unit_disable(s_pcnt);
    s_rest_a = gpio_get_level(PIN_ENC_A);
    s_rest_b = gpio_get_level(PIN_ENC_B);
}

/* Ritorna gli scatti nuovi dall'ultima chiamata (con isteresi) */
static int encoder_poll(void)
{
    int cnt = 0;
    pcnt_unit_get_count(s_pcnt, &cnt);
    const int total = cnt + s_enc_base;
    int delta = 0;
    while (total - s_enc_emitted * ENC_CPD >= ENC_THRESHOLD) {
        s_enc_emitted++;
        delta++;
    }
    while (total - s_enc_emitted * ENC_CPD <= -ENC_THRESHOLD) {
        s_enc_emitted--;
        delta--;
    }
    return delta;
}

/* ------------------------------------------------------------------ task */

static uint32_t read_buttons(void)
{
    uint32_t m = 0;
    for (int i = 0; i < BTN_COUNT; i++) {
        if (gpio_get_level(s_btn_gpio[i]) == 0) {
            m |= 1u << i;
        }
    }
    return m;
}

static void go_active(void)
{
    esp_pm_lock_acquire(s_pm_lock);
    encoder_activate();
    s_active = true;
}

static void go_idle(void)
{
    encoder_deactivate();
    s_active = false;
    ulTaskNotifyTake(pdTRUE, 0);  /* scarta una notifica spuria lasciata da un pin scattato mentre si armava */
    arm_wakeup();
    esp_pm_lock_release(s_pm_lock);
}

static void input_task(void *arg)
{
    (void)arg;
    uint32_t last_change = app_millis();
    uint32_t prev_raw = 0;
    uint32_t since_start = 0;
    bool woke_checked = (s_woke_btn_mask == 0);

    go_active();

    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(BUTTONS_SAMPLE_MS));
        const uint32_t now = app_millis();

        /* Pulsanti */
        const uint32_t raw = read_buttons();
        buttons_sample(raw);
        if (raw != prev_raw) {
            prev_raw = raw;
            last_change = now;
            touch_activity();
        }

        /* Pulsanti che hanno svegliato dal deep sleep ma sono gia' stati rilasciati */
        if (!woke_checked) {
            since_start += BUTTONS_SAMPLE_MS;
            if (since_start >= 40) {
                for (int i = 0; i < BTN_COUNT; i++) {
                    if ((s_woke_btn_mask >> i) & 1u) {
                        buttons_inject_click((btn_id_t)i);
                    }
                }
                woke_checked = true;
                touch_activity();
            }
        }

        /* Encoder */
        const int d = encoder_poll();
        if (d != 0) {
            const bool shifted = buttons_is_down(BTN_ENC);
            if (shifted) {
                buttons_suppress(BTN_ENC);  /* niente clic al rilascio */
            }
            post_rotation(d, shifted);
            last_change = now;
            touch_activity();
        }

        /* Inattivo da abbastanza tempo? -> light sleep */
        if (woke_checked && !buttons_busy() && (now - last_change) >= CONFIG_KNOB_ACTIVE_HOLD_MS) {
            go_idle();
            ulTaskNotifyTake(pdTRUE, portMAX_DELAY);  /* svegliato da wake_isr */
            go_active();
            last_change = app_millis();
            prev_raw = read_buttons();
            if (prev_raw) {
                touch_activity();
            }
        }
    }
}

esp_err_t input_init(QueueHandle_t q, uint32_t woke_btn_mask)
{
    s_queue = q;
    s_woke_btn_mask = woke_btn_mask;
    s_last_activity_ms = app_millis();

    /* Ingressi con pull-up interno (pulsanti e encoder verso GND). VBUS_DET ha il partitore
     * esterno e NON deve avere pull-up: lo configura battery.c. */
    uint64_t mask = 0;
    for (int i = 0; i < WAKE_PIN_COUNT; i++) {
        if (s_wake_pins[i] != PIN_VBUS_DET) {
            mask |= 1ULL << s_wake_pins[i];
        }
    }
    gpio_config_t io = {
        .pin_bit_mask = mask,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    ESP_RETURN_ON_ERROR(gpio_config(&io), TAG, "gpio_config");

    ESP_RETURN_ON_ERROR(encoder_init(), TAG, "encoder");
    s_rest_a = gpio_get_level(PIN_ENC_A);
    s_rest_b = gpio_get_level(PIN_ENC_B);

    const button_cfg_t cfg[BTN_COUNT] = {
        [BTN_ENC]  = {.max_clicks = 3, .long_ms = CONFIG_KNOB_LONG_PRESS_MS,
                      .store_ms = CONFIG_KNOB_STORE_PRESS_MS, .very_long_ms = CONFIG_KNOB_FACTORY_RESET_MS},
        [BTN_BOOT] = {.very_long_ms = 5000},
    };
    buttons_init(cfg, on_button_event, NULL);

    ESP_RETURN_ON_ERROR(esp_pm_lock_create(ESP_PM_NO_LIGHT_SLEEP, 0, "input", &s_pm_lock), TAG, "pm lock");

    esp_err_t err = gpio_install_isr_service(0);
    ESP_RETURN_ON_FALSE(err == ESP_OK || err == ESP_ERR_INVALID_STATE, err, TAG, "isr service");
    for (int i = 0; i < WAKE_PIN_COUNT; i++) {
        /* interrupt disabilitato finche' arm_wakeup() non lo arma: l'ISR non gira prima che
         * s_task esista. Se la registrazione fallisse il risveglio dal light sleep non
         * funzionerebbe mai: meglio fermarsi qui. */
        ESP_RETURN_ON_ERROR(gpio_isr_handler_add(s_wake_pins[i], wake_isr, NULL), TAG, "isr add");
        gpio_intr_disable(s_wake_pins[i]);
    }
    ESP_RETURN_ON_ERROR(esp_sleep_enable_gpio_wakeup(), TAG, "gpio wakeup");

    BaseType_t ok = xTaskCreate(input_task, "input", 4096, NULL, 6, &s_task);
    ESP_RETURN_ON_FALSE(ok == pdPASS, ESP_ERR_NO_MEM, TAG, "task");
    ESP_LOGI(TAG, "input pronto (encoder GPIO%d/%d, %d fronti/scatto)", PIN_ENC_A, PIN_ENC_B, ENC_CPD);
    return ESP_OK;
}
