/*
 * Smart Zigbee Knob - gestione energia: light sleep automatico e letargo (deep sleep)
 */
#pragma once

#include <stdint.h>
#include <stdbool.h>
#include "esp_err.h"

typedef enum {
    WAKE_POWER_ON = 0,   /* accensione / reset */
    WAKE_BUTTON,         /* pulsante o push dell'encoder dal letargo */
    WAKE_MOTION,         /* LIS3DH: qualcuno ha toccato/mosso il dispositivo */
    WAKE_TIMER,          /* risveglio periodico (batteria, keep-alive) */
    WAKE_USB,            /* collegato il cavo USB (mostra lo stato di carica) */
} wake_reason_t;

/* Configura il power management (light sleep automatico). Da chiamare per primo. */
esp_err_t power_init(void);

/* Causa del risveglio e, se WAKE_BUTTON, maschera GPIO dei pin che l'hanno provocato */
wake_reason_t power_wake_reason(void);
uint64_t power_wake_gpio_mask(void);
const char *power_wake_reason_str(wake_reason_t r);

typedef enum {
    MOTION_NONE = 0,
    MOTION_LIS3DH,      /* INT1 push-pull attivo basso */
    MOTION_SWITCH,      /* sensore a vibrazione verso GND, serve il pull-up */
} motion_mode_t;

/* Entra in letargo. Non ritorna. */
void power_enter_deep_sleep(uint64_t button_gpio_mask, motion_mode_t motion);
