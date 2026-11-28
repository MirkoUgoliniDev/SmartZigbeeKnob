/*
 * Smart Zigbee Knob - gestione energia
 */
#include "esp_log.h"
#include "esp_check.h"
#include "esp_idf_version.h"
#include "esp_bit_defs.h"
#include "esp_pm.h"
#include "esp_sleep.h"
#include "driver/gpio.h"
#include "driver/rtc_io.h"
#include "board.h"
#include "led.h"
#include "power.h"

static const char *TAG = "power";

static wake_reason_t s_reason = WAKE_POWER_ON;
static uint64_t s_wake_mask;

esp_err_t power_init(void)
{
    /* Frequenza fissa come negli esempi Espressif per 802.15.4 + light sleep automatico */
    esp_pm_config_t pm = {
        .max_freq_mhz = CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ,
        .min_freq_mhz = CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ,
        .light_sleep_enable = true,
    };
    ESP_RETURN_ON_ERROR(esp_pm_configure(&pm), TAG, "esp_pm_configure");

#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(6, 0, 0)
    const uint32_t causes = esp_sleep_get_wakeup_causes();
#else
    const uint32_t causes = BIT(esp_sleep_get_wakeup_cause());
#endif
    if (causes & BIT(ESP_SLEEP_WAKEUP_EXT1)) {
        s_wake_mask = esp_sleep_get_ext1_wakeup_status();
        const uint64_t lis = 1ULL << PIN_LIS_INT, usb = 1ULL << PIN_VBUS_DET;
        if (s_wake_mask & ~(lis | usb)) {
            s_reason = WAKE_BUTTON;
        } else if (s_wake_mask & usb) {
            s_reason = WAKE_USB;
        } else {
            s_reason = WAKE_MOTION;
        }
    } else if (causes & BIT(ESP_SLEEP_WAKEUP_TIMER)) {
        s_reason = WAKE_TIMER;
    } else {
        s_reason = WAKE_POWER_ON;
    }
    ESP_LOGI(TAG, "risveglio: %s (gpio mask 0x%llx)", power_wake_reason_str(s_reason), s_wake_mask);
    return ESP_OK;
}

wake_reason_t power_wake_reason(void)
{
    return s_reason;
}

uint64_t power_wake_gpio_mask(void)
{
    return s_wake_mask;
}

const char *power_wake_reason_str(wake_reason_t r)
{
    switch (r) {
    case WAKE_BUTTON: return "pulsante";
    case WAKE_MOTION: return "movimento";
    case WAKE_TIMER:  return "timer";
    case WAKE_USB:    return "USB collegata";
    default:          return "accensione";
    }
}

void power_enter_deep_sleep(uint64_t button_gpio_mask, motion_mode_t motion)
{
    led_shutdown();
    /* Il trigger GPIO del light sleep (esp_sleep_enable_gpio_wakeup in input.c) resterebbe attivo e
     * terrebbe acceso il dominio RTC_PERIPH anche in letargo: ext1 sul C6 non ne ha bisogno. */
    esp_sleep_disable_wakeup_source(ESP_SLEEP_WAKEUP_GPIO);

    uint64_t mask = 0;
    for (int pin = 0; pin < 8; pin++) {
        if (!(button_gpio_mask & (1ULL << pin))) {
            continue;
        }
        /* Un pin gia' basso (tasto bloccato) sveglierebbe subito: lo escludiamo */
        if (gpio_get_level(pin) == 0) {
            ESP_LOGW(TAG, "GPIO%d basso, escluso dal risveglio", pin);
            continue;
        }
        rtc_gpio_pulldown_dis(pin);
        rtc_gpio_pullup_en(pin);
        mask |= 1ULL << pin;
    }

    if (motion != MOTION_NONE) {
        if (motion == MOTION_SWITCH) {
            rtc_gpio_pullup_en(PIN_LIS_INT);    /* contatto verso GND */
        } else {
            rtc_gpio_pullup_dis(PIN_LIS_INT);   /* uscita push-pull del LIS3DH */
        }
        rtc_gpio_pulldown_dis(PIN_LIS_INT);
        if (gpio_get_level(PIN_LIS_INT) == 0) {
            ESP_LOGW(TAG, "sensore di movimento ancora attivo, escluso dal risveglio");
        } else {
            mask |= 1ULL << PIN_LIS_INT;
        }
    }

    /* USB collegata = livello alto su VBUS_DET (partitore esterno verso GND, niente pull interni).
     * Il C6 permette un livello di risveglio diverso per ogni pin. */
    uint64_t high_mask = 0;
    if (gpio_get_level(PIN_VBUS_DET) == 0) {
        rtc_gpio_pullup_dis(PIN_VBUS_DET);
        rtc_gpio_pulldown_dis(PIN_VBUS_DET);
        mask |= 1ULL << PIN_VBUS_DET;
        high_mask |= 1ULL << PIN_VBUS_DET;
    }
    /* Il C6 supporta un livello per pin: si aggiungono i pin a gruppi con il loro livello */
    if (mask & ~high_mask) {
        ESP_ERROR_CHECK(esp_sleep_enable_ext1_wakeup_io(mask & ~high_mask, ESP_EXT1_WAKEUP_ANY_LOW));
    }
    if (high_mask) {
        ESP_ERROR_CHECK(esp_sleep_enable_ext1_wakeup_io(high_mask, ESP_EXT1_WAKEUP_ANY_HIGH));
    }
#if CONFIG_KNOB_DEEP_SLEEP_ENABLE && (CONFIG_KNOB_PERIODIC_WAKE_H > 0)
    esp_sleep_enable_timer_wakeup((uint64_t)CONFIG_KNOB_PERIODIC_WAKE_H * 3600ULL * 1000000ULL);
#endif
    if (!mask) {
        /* Nessuna sorgente GPIO valida: almeno un risveglio di sicurezza ogni ora */
        esp_sleep_enable_timer_wakeup(3600ULL * 1000000ULL);
    }

    /* Alimentazione del LED tenuta spenta anche in letargo (cintura oltre al pull-up esterno) */
    gpio_set_level(PIN_LED_PWR, 1);
    gpio_hold_en(PIN_LED_PWR);   /* sul C6 l'hold del singolo pad vale anche in deep sleep */

    ESP_LOGI(TAG, "letargo (wake mask 0x%llx)", mask);
    esp_deep_sleep_start();
}
