/*
 * Smart Zigbee Knob - accelerometro LIS3DH usato come "sensore di tocco" per uscire dal letargo
 */
#pragma once

#include <stdbool.h>
#include "esp_err.h"

/* Rileva il sensore (indirizzo 0x18 o 0x19) e configura il rilevamento movimento su INT1 (attivo basso, latch). */
esp_err_t lis3dh_init(void);

bool lis3dh_present(void);

/* Azzera il filtro passa-alto e il latch di INT1: da chiamare subito prima del deep sleep. */
esp_err_t lis3dh_clear_interrupt(void);
