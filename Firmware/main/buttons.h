/*
 * Smart Zigbee Knob - riconoscimento gesti dei pulsanti
 * (debounce, clic singolo/doppio/triplo, pressione lunga, salvataggio, reset)
 *
 * Il modulo e' puro: riceve campioni (premuto si/no) a intervallo fisso e produce eventi.
 */
#pragma once

#include <stdint.h>
#include <stdbool.h>
#include "app_events.h"

#define BUTTONS_SAMPLE_MS 5

typedef struct {
    uint8_t max_clicks;     /* 1 = clic immediato; 2-3 = attende doppio/triplo clic */
    uint32_t long_ms;       /* 0 = disabilitato; LONG emesso al rilascio */
    uint32_t store_ms;      /* 0 = disabilitato; STORE emesso mentre e' premuto */
    uint32_t very_long_ms;  /* 0 = disabilitato; VERY_LONG emesso mentre e' premuto */
} button_cfg_t;

typedef void (*button_event_cb_t)(btn_id_t id, btn_ev_t ev, void *ctx);

void buttons_init(const button_cfg_t cfg[BTN_COUNT], button_event_cb_t cb, void *ctx);

/* Da chiamare ogni BUTTONS_SAMPLE_MS con lo stato grezzo dei pulsanti (bit i = pulsante i premuto). */
void buttons_sample(uint32_t pressed_mask);

/* Pressione gia' avvenuta (es. pulsante che ha svegliato dal deep sleep e poi rilasciato). */
void buttons_inject_click(btn_id_t id);

/* Sopprime i gesti della pressione in corso (es. manopola ruotata mentre premuta). */
void buttons_suppress(btn_id_t id);

/* Stato stabilizzato del pulsante. */
bool buttons_is_down(btn_id_t id);

/* true se qualche pulsante e' premuto o in attesa di un clic successivo. */
bool buttons_busy(void);
