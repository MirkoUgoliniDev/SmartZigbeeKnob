/*
 * Smart Zigbee Knob - stack Zigbee (Sleepy End Device) e comandi verso le luci
 *
 * Endpoint 1, profilo HA, device "Color Dimmer Switch" (0x0105)
 *   server: Basic, Identify, Power Configuration (batteria)
 *   client: Identify, On/Off, Level Control, Color Control, Scenes, Groups
 *
 * I comandi sono inviati tramite binding: in Zigbee2MQTT/ZHA arrivano come "action"
 * e, se si crea un binding verso lampade o gruppi, funzionano anche senza Home Assistant.
 */
#pragma once

#include <stdint.h>
#include <stdbool.h>
#include "esp_err.h"

esp_err_t zb_knob_start(void);

bool zb_knob_joined(void);       /* in rete e pronto a inviare */

/* Attende fino a timeout_ms che il dispositivo sia in rete */
bool zb_knob_wait_joined(uint32_t timeout_ms);

/* Comandi (thread-safe: acquisiscono il lock dello stack) */
void zb_knob_send_toggle(void);
void zb_knob_send_level_step(bool up, uint8_t step, uint16_t transition_ds);
void zb_knob_send_move_to_level(uint8_t level, uint16_t transition_ds);
void zb_knob_send_ct_step(bool warmer, uint16_t step_mired, uint16_t transition_ds);
void zb_knob_send_recall_scene(uint8_t scene_id);
void zb_knob_send_store_scene(uint8_t scene_id);
void zb_knob_report_battery(uint32_t mv, uint8_t percent);

/* Cancella l'associazione e riavvia in modalita' pairing */
void zb_knob_factory_reset(void);
