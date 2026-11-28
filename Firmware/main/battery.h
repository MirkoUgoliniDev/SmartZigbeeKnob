/*
 * Smart Zigbee Knob - misura della batteria LiPo (partitore 1M/1M + 100 nF su un ingresso ADC)
 */
#pragma once

#include <stdint.h>
#include "esp_err.h"

esp_err_t battery_init(void);

/* Tensione della cella in mV (media di 16 letture), 0 se non disponibile */
uint32_t battery_read_mv(void);

typedef enum {
    CHARGE_NONE = 0,   /* USB scollegata */
    CHARGE_ACTIVE,     /* USB collegata, carica in corso (STAT basso) */
    CHARGE_DONE,       /* USB collegata, carica completata (STAT alto) */
} charge_state_t;

/* Stato della ricarica da VBUS_DET e CHG_DET */
charge_state_t battery_charge_state(void);

/* Percentuale stimata 0-100 da curva di scarica LiPo */
uint8_t battery_percent(uint32_t mv);
