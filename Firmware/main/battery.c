/*
 * Smart Zigbee Knob - misura della batteria
 */
#include <stdbool.h>
#include "esp_log.h"
#include "esp_check.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "driver/gpio.h"
#include "board.h"
#include "battery.h"

static const char *TAG = "battery";

static adc_oneshot_unit_handle_t s_adc;
static adc_cali_handle_t s_cali;
static adc_channel_t s_chan;
static bool s_ready;

esp_err_t battery_init(void)
{
    /* Rilevamento USB e stato carica: partitori esterni, nessun pull interno */
    gpio_config_t io = {
        .pin_bit_mask = (1ULL << PIN_VBUS_DET) | (1ULL << PIN_CHG_DET),
        .mode = GPIO_MODE_INPUT,
    };
    gpio_config(&io);

    adc_unit_t unit;
    ESP_RETURN_ON_ERROR(adc_oneshot_io_to_channel(PIN_VBAT_ADC, &unit, &s_chan), TAG, "GPIO%d non e' un ingresso ADC", PIN_VBAT_ADC);

    adc_oneshot_unit_init_cfg_t unit_cfg = {.unit_id = unit};
    ESP_RETURN_ON_ERROR(adc_oneshot_new_unit(&unit_cfg, &s_adc), TAG, "adc unit");

    adc_oneshot_chan_cfg_t chan_cfg = {
        .atten = ADC_ATTEN_DB_12,
        .bitwidth = ADC_BITWIDTH_DEFAULT,
    };
    esp_err_t err = adc_oneshot_config_channel(s_adc, s_chan, &chan_cfg);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "adc chan: %s", esp_err_to_name(err));
        adc_oneshot_del_unit(s_adc);  /* niente unita' orfana */
        s_adc = NULL;
        return err;
    }

    adc_cali_curve_fitting_config_t cali_cfg = {
        .unit_id = unit,
        .chan = s_chan,
        .atten = ADC_ATTEN_DB_12,
        .bitwidth = ADC_BITWIDTH_DEFAULT,
    };
    if (adc_cali_create_scheme_curve_fitting(&cali_cfg, &s_cali) != ESP_OK) {
        ESP_LOGW(TAG, "calibrazione ADC non disponibile, misura approssimata");
        s_cali = NULL;
    }
    s_ready = true;
    return ESP_OK;
}

uint32_t battery_read_mv(void)
{
    if (!s_ready) {
        return 0;
    }
    int sum = 0, n = 0;
    /* GPIO6 e' un pin JTAG con pull-up debole durante il reset: il nodo del partitore (500k, 100 nF)
     * puo' essere ancora alto alla prima misura dopo il boot. La prima conversione si scarta e si
     * lascia assestare il nodo prima di mediare. */
    int scarto = 0;
    adc_oneshot_read(s_adc, s_chan, &scarto);
    for (int i = 0; i < 16; i++) {
        int raw = 0, mv = 0;
        if (adc_oneshot_read(s_adc, s_chan, &raw) != ESP_OK) {
            continue;
        }
        if (s_cali) {
            adc_cali_raw_to_voltage(s_cali, raw, &mv);
        } else {
            mv = raw * 3300 / 4095;
        }
        sum += mv;
        n++;
    }
    if (n == 0) {
        return 0;
    }
    return (uint32_t)(sum / n) * CONFIG_KNOB_VBAT_DIVIDER_X100 / 100;
}

charge_state_t battery_charge_state(void)
{
    if (!gpio_get_level(PIN_VBUS_DET)) {
        return CHARGE_NONE;
    }
    /* STAT del MCP73831: basso = in carica, alto = finita, alta impedenza (letto basso) = nessuna cella */
    return gpio_get_level(PIN_CHG_DET) ? CHARGE_DONE : CHARGE_ACTIVE;
}

/* Curva tipica di una cella LiPo a basso carico */
static const struct { uint16_t mv; uint8_t pct; } s_curve[] = {
    {4200, 100}, {4150, 95}, {4110, 90}, {4080, 85}, {4020, 80}, {3980, 75},
    {3950, 70}, {3910, 65}, {3870, 60}, {3850, 55}, {3840, 50}, {3820, 45},
    {3800, 40}, {3790, 35}, {3770, 30}, {3750, 25}, {3730, 20}, {3710, 15},
    {3690, 10}, {3610, 5}, {3300, 0},
};

uint8_t battery_percent(uint32_t mv)
{
    const int n = sizeof(s_curve) / sizeof(s_curve[0]);
    if (mv >= s_curve[0].mv) {
        return 100;
    }
    for (int i = 1; i < n; i++) {
        if (mv >= s_curve[i].mv) {
            const int dv = s_curve[i - 1].mv - s_curve[i].mv;
            const int dp = s_curve[i - 1].pct - s_curve[i].pct;
            return (uint8_t)(s_curve[i].pct + (int)(mv - s_curve[i].mv) * dp / dv);
        }
    }
    return 0;
}
