/*
 * Smart Zigbee Knob - task di input: encoder (PCNT hardware) + pulsanti + risveglio dal light sleep
 */
#pragma once

#include <stdint.h>
#include <stdbool.h>
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"

/*
 * q              coda di app_event_t verso il task applicativo
 * woke_btn_mask  pulsanti (bit = btn_id_t) che hanno svegliato il chip dal deep sleep:
 *                se gia' rilasciati quando il task parte, viene generato comunque il clic.
 */
esp_err_t input_init(QueueHandle_t q, uint32_t woke_btn_mask);

/* ms (dall'avvio) dell'ultima interazione dell'utente */
uint32_t input_last_activity_ms(void);

/* Azzera il conteggio di inattivita' (es. cavo USB scollegato) */
void input_touch_activity(void);

/* true dall'avvio se l'utente ha toccato manopola o pulsanti */
bool input_had_user_activity(void);

/* true mentre il task e' in modalita' attiva (manopola/pulsanti in uso) */
bool input_is_active(void);

/* Maschera GPIO (bit = numero GPIO) dei pulsanti per il risveglio ext1 dal deep sleep */
uint64_t input_deep_sleep_wake_mask(void);

/* Da chiamare prima del letargo: disarma i wakeup di livello usati per il light sleep */
void input_prepare_deep_sleep(void);

/* Converte la maschera ext1 del risveglio in maschera di btn_id_t */
uint32_t input_gpio_mask_to_btn_mask(uint64_t gpio_mask);

uint32_t app_millis(void);
