/*
 * Smart Zigbee Knob - eventi scambiati tra il task di input e il task applicativo
 */
#pragma once

#include <stdint.h>
#include <stdbool.h>

typedef enum {
    BTN_ENC = 0,   /* push della manopola (unico comando dell'utente) */
    BTN_BOOT,      /* pulsante BOOT sulla scheda (pairing/reset, batteria) */
    BTN_COUNT
} btn_id_t;

typedef enum {
    BTN_EV_CLICK = 0,
    BTN_EV_DOUBLE,
    BTN_EV_TRIPLE,
    BTN_EV_LONG,       /* pressione lunga, emessa al rilascio se non si e' girata la manopola */
    BTN_EV_STORE,      /* superata la soglia "salva preset" (ancora premuto) */
    BTN_EV_VERY_LONG,  /* superata la soglia reset di fabbrica (ancora premuto) */
} btn_ev_t;

typedef enum {
    EV_ROTATE = 0,
    EV_BUTTON,
} app_ev_type_t;

typedef struct {
    app_ev_type_t type;
    uint32_t ts_ms;        /* istante dell'evento (ms dall'avvio) */
    union {
        struct {
            int16_t detents;   /* scatti, positivo = orario */
            bool shifted;      /* ruotato tenendo premuta la manopola */
        } rot;
        struct {
            btn_id_t id;
            btn_ev_t ev;
        } btn;
    };
} app_event_t;

static inline const char *btn_name(btn_id_t id)
{
    static const char *n[] = {"ENC", "BOOT"};
    return (id < BTN_COUNT) ? n[id] : "?";
}

static inline const char *btn_ev_name(btn_ev_t ev)
{
    static const char *n[] = {"click", "double", "triple", "long", "store", "very_long"};
    return (ev <= BTN_EV_VERY_LONG) ? n[ev] : "?";
}
