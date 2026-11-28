/*
 * Smart Zigbee Knob - mappatura hardware (valori da menuconfig -> "Smart Zigbee Knob")
 */
#pragma once

#include "sdkconfig.h"
#include "driver/gpio.h"

#define PIN_ENC_SW      ((gpio_num_t)CONFIG_KNOB_GPIO_ENC_SW)
#define PIN_ENC_A       ((gpio_num_t)CONFIG_KNOB_GPIO_ENC_A)
#define PIN_ENC_B       ((gpio_num_t)CONFIG_KNOB_GPIO_ENC_B)
#define PIN_LIS_INT     ((gpio_num_t)CONFIG_KNOB_GPIO_LIS3DH_INT)
#define PIN_I2C_SDA     ((gpio_num_t)CONFIG_KNOB_GPIO_I2C_SDA)
#define PIN_I2C_SCL     ((gpio_num_t)CONFIG_KNOB_GPIO_I2C_SCL)
#define PIN_VBAT_ADC    ((gpio_num_t)CONFIG_KNOB_GPIO_VBAT_ADC)
#define PIN_LED_DATA    ((gpio_num_t)CONFIG_KNOB_GPIO_LED_DATA)
#define PIN_LED_PWR     ((gpio_num_t)CONFIG_KNOB_GPIO_LED_PWR)
#define PIN_VBUS_DET    ((gpio_num_t)CONFIG_KNOB_GPIO_VBUS_DET)
#define PIN_CHG_DET     ((gpio_num_t)CONFIG_KNOB_GPIO_CHG_DET)
#define PIN_BOOT        ((gpio_num_t)CONFIG_KNOB_GPIO_BOOT)

/* Endpoint Zigbee unico del dispositivo */
#define KNOB_ENDPOINT   1

/* Identificazione Zigbee (stringhe ZCL: primo byte = lunghezza) */
#define KNOB_MANUFACTURER   "\x03" "DIY"
#define KNOB_MODEL          "\x0F" "SmartZigbeeKnob"
#define KNOB_SW_BUILD       "\x05" "1.0.0"
