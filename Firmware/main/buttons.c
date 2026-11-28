/*
 * Smart Zigbee Knob - riconoscimento gesti dei pulsanti
 *
 * Una sequenza di clic brevi ravvicinati (entro CONFIG_KNOB_DOUBLE_CLICK_MS) viene contata:
 * 1 = CLICK, 2 = DOUBLE, 3 = TRIPLE (emesso subito al terzo rilascio).
 * Una pressione tenuta interrompe la sequenza: VERY_LONG scatta mentre e' premuto (reset di
 * fabbrica); LONG e STORE al rilascio, in base alla durata (STORE se >= store_ms), cosi' chi tiene
 * premuto fino al reset non salva per sbaglio un preset. Con la manopola girata non si emette nulla.
 */
#include <string.h>
#include "sdkconfig.h"
#include "buttons.h"

#define DEBOUNCE_SAMPLES 4   /* 4 x 5 ms = 20 ms di stabilita' */

typedef enum {
    ST_IDLE = 0,
    ST_DOWN,       /* pressione in corso */
    ST_WAIT_NEXT,  /* rilasciato, in attesa di un eventuale clic successivo */
} btn_state_t;

typedef struct {
    button_cfg_t cfg;
    btn_state_t st;
    bool stable;          /* stato dopo il debounce */
    uint8_t cnt;          /* campioni consecutivi diversi da stable */
    uint32_t t_ms;        /* tempo nello stato corrente */
    uint8_t clicks;       /* clic brevi gia' contati nella sequenza */
    bool very_long_sent;
    bool suppressed;
} btn_t;

static btn_t s_btn[BTN_COUNT];
static button_event_cb_t s_cb;
static void *s_ctx;

static void emit(btn_id_t id, btn_ev_t ev)
{
    if (s_cb) {
        s_cb(id, ev, s_ctx);
    }
}

void buttons_init(const button_cfg_t cfg[BTN_COUNT], button_event_cb_t cb, void *ctx)
{
    memset(s_btn, 0, sizeof(s_btn));
    for (int i = 0; i < BTN_COUNT; i++) {
        s_btn[i].cfg = cfg[i];
        if (s_btn[i].cfg.max_clicks == 0) {
            s_btn[i].cfg.max_clicks = 1;
        }
    }
    s_cb = cb;
    s_ctx = ctx;
}

static void emit_clicks(btn_id_t id, uint8_t n)
{
    if (n == 1) {
        emit(id, BTN_EV_CLICK);
    } else if (n == 2) {
        emit(id, BTN_EV_DOUBLE);
    } else if (n >= 3) {
        emit(id, BTN_EV_TRIPLE);
    }
}

static void step(btn_id_t id, bool raw)
{
    btn_t *b = &s_btn[id];

    /* Debounce a integrazione: lo stato cambia solo dopo N campioni concordi */
    if (raw != b->stable) {
        if (++b->cnt >= DEBOUNCE_SAMPLES) {
            b->stable = raw;
            b->cnt = 0;
        }
    } else {
        b->cnt = 0;
    }

    b->t_ms += BUTTONS_SAMPLE_MS;
    const bool down = b->stable;

    switch (b->st) {
    case ST_IDLE:
    case ST_WAIT_NEXT:
        if (down) {
            if (b->st == ST_IDLE) {
                b->clicks = 0;
            }
            b->st = ST_DOWN;
            b->t_ms = 0;
            b->very_long_sent = b->suppressed = false;
        } else if (b->st == ST_WAIT_NEXT && b->t_ms >= (uint32_t)CONFIG_KNOB_DOUBLE_CLICK_MS) {
            b->st = ST_IDLE;
            emit_clicks(id, b->clicks);
        }
        break;

    case ST_DOWN:
        if (down) {
            if (b->suppressed) {
                break;
            }
            if (b->cfg.very_long_ms && !b->very_long_sent && b->t_ms >= b->cfg.very_long_ms) {
                b->very_long_sent = true;
                emit(id, BTN_EV_VERY_LONG);
            }
            break;
        }
        /* rilascio */
        if (b->suppressed || b->very_long_sent) {
            b->st = ST_IDLE;  /* gesto gia' gestito: la sequenza di clic si chiude qui */
        } else if (b->cfg.store_ms && b->t_ms >= b->cfg.store_ms) {
            b->st = ST_IDLE;
            emit(id, BTN_EV_STORE);
        } else if (b->cfg.long_ms && b->t_ms >= b->cfg.long_ms) {
            b->st = ST_IDLE;
            emit(id, BTN_EV_LONG);
        } else {
            b->clicks++;
            if (b->clicks >= b->cfg.max_clicks) {
                b->st = ST_IDLE;
                emit_clicks(id, b->clicks);
            } else {
                b->st = ST_WAIT_NEXT;
                b->t_ms = 0;
            }
        }
        break;
    }
}

void buttons_sample(uint32_t pressed_mask)
{
    for (int i = 0; i < BTN_COUNT; i++) {
        step((btn_id_t)i, (pressed_mask >> i) & 1u);
    }
}

void buttons_inject_click(btn_id_t id)
{
    if (id >= BTN_COUNT) {
        return;
    }
    btn_t *b = &s_btn[id];
    if (b->st != ST_IDLE || b->stable) {
        return;
    }
    if (b->cfg.max_clicks > 1) {
        /* Apre la finestra del doppio/triplo clic: un doppio clic al risveglio resta un doppio clic */
        b->st = ST_WAIT_NEXT;
        b->clicks = 1;
        b->t_ms = 0;
    } else {
        emit(id, BTN_EV_CLICK);
    }
}

void buttons_suppress(btn_id_t id)
{
    if (id < BTN_COUNT && s_btn[id].st == ST_DOWN) {
        s_btn[id].suppressed = true;
    }
}

bool buttons_is_down(btn_id_t id)
{
    return id < BTN_COUNT && s_btn[id].stable;
}

bool buttons_busy(void)
{
    for (int i = 0; i < BTN_COUNT; i++) {
        if (s_btn[i].st != ST_IDLE || s_btn[i].stable) {
            return true;
        }
    }
    return false;
}
