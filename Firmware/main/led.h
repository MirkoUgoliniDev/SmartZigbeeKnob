/*
 * Smart Zigbee Knob - LED di stato indirizzabile (SK6812MINI-E)
 *
 * Due livelli:
 *  - SFONDO: stato persistente, oggi solo la ricarica (in carica / carica completa)
 *  - SEGNALI: sequenze brevi (pairing, preset salvato, batteria...) che si sovrappongono
 *    allo sfondo e, finite, lo lasciano riapparire.
 * Il LED e' alimentato solo quando mostra qualcosa: da spento consuma 0 uA.
 */
#pragma once

#include <stdint.h>
#include "esp_err.h"
#include <stdbool.h>

typedef enum {
    LED_OFF = 0,
    LED_PAIRING,     /* blu che respira, continuo finche' non arriva un altro segnale */
    LED_JOINED,      /* verde, 3 lampeggi */
    LED_RESET,       /* bianco fisso 1 s */
    LED_LOW_BATT,    /* rosso, 2 lampeggi brevi */
} led_pattern_t;

typedef enum {
    LED_BG_NONE = 0,
    LED_BG_CHARGING,  /* arancio che respira lentamente */
    LED_BG_FULL,      /* verde fisso tenue */
} led_background_t;

esp_err_t led_init(void);

/* Segnale breve (sostituisce quello in corso) */
void led_set_pattern(led_pattern_t p);

/* Preset 1-4 richiamato: 1 lampo lungo con il colore del preset */
void led_preset_show(uint8_t preset);

/* Preset 1-4 salvato: 2 lampeggi con il colore del preset */
void led_preset_stored(uint8_t preset);

/* Lampo singolo che indica la carica: verde > 50 %, giallo 20-50 %, rosso < 20 % */
void led_battery_level(uint8_t percent);

/* Stato persistente (ricarica) */
void led_set_background(led_background_t bg);

/* Spegne subito tutto (prima del letargo) */
void led_shutdown(void);

