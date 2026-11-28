/*
 * Smart Zigbee Knob - LIS3DH
 *
 * Modalita' low-power 10 Hz (~3 uA), filtro passa-alto sull'interrupt (ignora la gravita',
 * quindi funziona in qualsiasi orientamento), soglia configurabile, INT1 attivo basso e
 * memorizzato (latch) finche' non si legge INT1_SRC.
 */
#include "esp_log.h"
#include "esp_check.h"
#include "driver/i2c_master.h"
#include "driver/gpio.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "board.h"
#include "lis3dh.h"

static const char *TAG = "lis3dh";

#define REG_WHO_AM_I    0x0F
#define REG_CTRL1       0x20
#define REG_CTRL2       0x21
#define REG_CTRL3       0x22
#define REG_CTRL4       0x23
#define REG_CTRL5       0x24
#define REG_CTRL6       0x25
#define REG_REFERENCE   0x26
#define REG_INT1_CFG    0x30
#define REG_INT1_SRC    0x31
#define REG_INT1_THS    0x32
#define REG_INT1_DUR    0x33
#define WHO_AM_I_VALUE  0x33

#ifndef CONFIG_KNOB_LIS3DH_THRESHOLD
#define CONFIG_KNOB_LIS3DH_THRESHOLD 4
#endif

static i2c_master_bus_handle_t s_bus;
static i2c_master_dev_handle_t s_dev;
static bool s_present;

static esp_err_t wr(uint8_t reg, uint8_t val)
{
    uint8_t buf[2] = {reg, val};
    return i2c_master_transmit(s_dev, buf, 2, 50);
}

static esp_err_t rd(uint8_t reg, uint8_t *val)
{
    return i2c_master_transmit_receive(s_dev, &reg, 1, val, 1, 50);
}

static esp_err_t try_addr(uint8_t addr)
{
    if (i2c_master_probe(s_bus, addr, 50) != ESP_OK) {
        return ESP_ERR_NOT_FOUND;
    }
    i2c_device_config_t dev_cfg = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = addr,
        .scl_speed_hz = 400000,
    };
    ESP_RETURN_ON_ERROR(i2c_master_bus_add_device(s_bus, &dev_cfg, &s_dev), TAG, "add device");
    uint8_t who = 0;
    if (rd(REG_WHO_AM_I, &who) != ESP_OK || who != WHO_AM_I_VALUE) {
        i2c_master_bus_rm_device(s_dev);
        s_dev = NULL;
        return ESP_ERR_NOT_FOUND;
    }
    ESP_LOGI(TAG, "LIS3DH trovato a 0x%02x", addr);
    return ESP_OK;
}

static void deinit(void)
{
    if (s_dev) {
        i2c_master_bus_rm_device(s_dev);
        s_dev = NULL;
    }
    if (s_bus) {
        i2c_del_master_bus(s_bus);
        s_bus = NULL;
    }
}

esp_err_t lis3dh_init(void)
{
    /* INT1 come ingresso digitale: dopo un risveglio ext1 il pad resta instradato al modulo LP e
     * gpio_get_level leggerebbe sempre 0 (sensore "sempre attivo", escluso dal risveglio);
     * gpio_config lo riporta al GPIO digitale e toglie i pull di reset del pad JTAG. */
    gpio_config_t io = {
        .pin_bit_mask = 1ULL << PIN_LIS_INT,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,     /* uscita push-pull del sensore */
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
    };
    ESP_RETURN_ON_ERROR(gpio_config(&io), TAG, "int pin");

    i2c_master_bus_config_t bus_cfg = {
        .i2c_port = -1,
        .sda_io_num = PIN_I2C_SDA,
        .scl_io_num = PIN_I2C_SCL,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7,
        .flags.enable_internal_pullup = true,  /* sulla scheda ci sono comunque 4k7 esterni */
    };
    ESP_RETURN_ON_ERROR(i2c_new_master_bus(&bus_cfg, &s_bus), TAG, "i2c bus");

    esp_err_t ret = ESP_OK;
    if (try_addr(0x18) != ESP_OK && try_addr(0x19) != ESP_OK) {
        ESP_LOGW(TAG, "LIS3DH non trovato: il risveglio da movimento e' disattivato");
        ret = ESP_ERR_NOT_FOUND;
        goto fail;
    }

    /* Reboot della memoria interna, poi configurazione */
    ESP_GOTO_ON_ERROR(wr(REG_CTRL5, 0x80), fail, TAG, "boot");
    vTaskDelay(pdMS_TO_TICKS(10));

    ESP_GOTO_ON_ERROR(wr(REG_CTRL1, 0x2F), fail, TAG, "ctrl1");   /* ODR 10 Hz, low-power, XYZ on */
    ESP_GOTO_ON_ERROR(wr(REG_CTRL2, 0x01), fail, TAG, "ctrl2");   /* passa-alto su INT1 */
    ESP_GOTO_ON_ERROR(wr(REG_CTRL3, 0x40), fail, TAG, "ctrl3");   /* IA1 -> INT1 */
    ESP_GOTO_ON_ERROR(wr(REG_CTRL4, 0x00), fail, TAG, "ctrl4");   /* +/-2 g */
    ESP_GOTO_ON_ERROR(wr(REG_CTRL5, 0x08), fail, TAG, "ctrl5");   /* latch INT1 */
    ESP_GOTO_ON_ERROR(wr(REG_CTRL6, 0x02), fail, TAG, "ctrl6");   /* INT attivo basso */
    ESP_GOTO_ON_ERROR(wr(REG_INT1_THS, CONFIG_KNOB_LIS3DH_THRESHOLD & 0x7F), fail, TAG, "ths");
    ESP_GOTO_ON_ERROR(wr(REG_INT1_DUR, 0x00), fail, TAG, "dur");
    ESP_GOTO_ON_ERROR(wr(REG_INT1_CFG, 0x2A), fail, TAG, "cfg");  /* OR di XH, YH, ZH */

    s_present = true;
    /* Il latch di INT1 viene azzerato prima del letargo (main.c): qui non serve e costerebbe
     * 120 ms di ritardo al clic che ha svegliato il chip. */
    return ESP_OK;

fail:
    deinit();  /* niente bus/device orfani: l'app prosegue senza sensore */
    return ret;
}

esp_err_t lis3dh_clear_interrupt(void)
{
    if (!s_present) {
        return ESP_ERR_INVALID_STATE;
    }
    uint8_t v;
    ESP_RETURN_ON_ERROR(rd(REG_REFERENCE, &v), TAG, "reference");  /* riallinea il passa-alto */
    vTaskDelay(pdMS_TO_TICKS(120));                                /* > 1 campione a 10 Hz */
    ESP_RETURN_ON_ERROR(rd(REG_INT1_SRC, &v), TAG, "int1_src");     /* sblocca il latch */
    return ESP_OK;
}
