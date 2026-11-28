/*
 * Smart Zigbee Knob
 * Manopola Zigbee a batteria, un solo comando (la manopola) - ESP32-C6 (modulo ESP32-C6-MINI-1)
 *
 * Comandi (inviati tramite binding, arrivano come "action" in Zigbee2MQTT / ZHA):
 *   ruota                      -> luminosita' +/-  (Level Control step with on/off)
 *   ruota tenendo premuto      -> temperatura colore (Color Control step color temperature)
 *   clic manopola              -> accendi/spegni   (On/Off toggle)
 *   doppio clic manopola       -> luminosita' massima
 *   pressione lunga (0,8-3 s)  -> luce notte (livello basso)
 *   triplo clic                -> preset successivo 1->2->3->4->1 (Scenes recall), LED del colore del preset
 *   tieni premuto 3 s          -> salva lo stato attuale delle luci nel preset corrente (Scenes store)
 *   manopola 10 s / BOOT 5 s   -> reset di fabbrica e nuovo pairing
 *   clic BOOT                  -> invia subito lo stato della batteria
 *
 * Energia:
 *   attivo -> light sleep dopo 1,5 s (resta in rete, risposta in pochi ms)
 *          -> letargo (deep sleep) dopo 10 min senza tocchi; si sveglia con il push della
 *             manopola, il sensore di movimento LIS3DH, collegando l'USB o con il timer
 *             periodico (6 h) per riportare la batteria e restare nella rete.
 */
#include <stdlib.h>
#include <time.h>
#include "esp_log.h"
#include "esp_attr.h"
#include "nvs_flash.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "driver/gpio.h"
#include "esp_zigbee_core.h"

#include "board.h"
#include "app_events.h"
#include "input.h"
#include "power.h"
#include "lis3dh.h"
#include "battery.h"
#include "led.h"
#include "zb_knob.h"

static const char *TAG = "knob";

/* Un comando eseguito troppo tardi (rete che rientra lentamente) viene percepito come "non ha
 * funzionato" e l'utente ripreme: oltre questo ritardo l'evento viene scartato. */
#define EVENT_MAX_AGE_MS      3000
#define BATTERY_PERIOD_MS     (4u * 3600u * 1000u)   /* da svegli */
#define BATTERY_PERIOD_S      (4 * 3600)             /* fra un letargo e l'altro (orologio RTC) */
#define LAST_CMD_MARGIN_MS    2000   /* ritrasmissioni APS dell'ultimo comando prima del letargo */
#define BATT_REPORT_MARGIN_MS 5000   /* idem per il report batteria del risveglio da timer */
#define LOW_BATT_PCT          10
#define BATT_VALID_MIN_MV     2500   /* sotto: misura non valida (ADC assente) */
#define NIGHT_LEVEL           25
#define FULL_LEVEL            254
#define PRESET_MAX            4

static QueueHandle_t s_queue;
/* preset corrente (1-4, 0 = nessuno ancora scelto): sopravvive al letargo */
static RTC_DATA_ATTR uint8_t s_preset;
/* istante (orologio di sistema, mantenuto dall'RTC anche in letargo) dell'ultimo report batteria */
static RTC_DATA_ATTR time_t s_batt_last_t;
static motion_mode_t s_motion = MOTION_NONE;

/* ------------------------------------------------------------------ rotazione */

typedef struct {
    int level_acc;          /* scatti accumulati per la luminosita' */
    int ct_acc;             /* scatti accumulati per la temperatura colore */
    uint32_t last_send_ms;
} rot_state_t;

static int accel_mult(int n)
{
#if CONFIG_KNOB_ACCEL_ENABLE
    if (n >= 4) {
        return 3;
    }
    if (n >= 2) {
        return 2;
    }
#endif
    (void)n;
    return 1;
}

static void flush_rotation(rot_state_t *r)
{
    if (r->level_acc) {
        const int n = abs(r->level_acc);
        int step = n * CONFIG_KNOB_BRIGHTNESS_STEP * accel_mult(n);
        if (step > 254) {
            step = 254;
        }
        zb_knob_send_level_step(r->level_acc > 0, (uint8_t)step, CONFIG_KNOB_TRANSITION_DS);
        r->level_acc = 0;
    }
    if (r->ct_acc) {
        const int n = abs(r->ct_acc);
        const int step = n * CONFIG_KNOB_CT_STEP * accel_mult(n);
        /* orario = luce piu' fredda (meno mired), antiorario = piu' calda */
        zb_knob_send_ct_step(r->ct_acc < 0, (uint16_t)step, CONFIG_KNOB_TRANSITION_DS);
        r->ct_acc = 0;
    }
    r->last_send_ms = app_millis();
}

/* ------------------------------------------------------------------ pulsanti */

static void handle_button(btn_id_t id, btn_ev_t ev)
{
    ESP_LOGI(TAG, "%s %s", btn_name(id), btn_ev_name(ev));

    if (id == BTN_ENC) {
        switch (ev) {
        case BTN_EV_CLICK:  zb_knob_send_toggle(); break;
        case BTN_EV_DOUBLE: zb_knob_send_move_to_level(FULL_LEVEL, 3); break;
        case BTN_EV_LONG:   zb_knob_send_move_to_level(NIGHT_LEVEL, 5); break;
        case BTN_EV_TRIPLE:
            s_preset = (s_preset % PRESET_MAX) + 1;
            zb_knob_send_recall_scene(s_preset);
            led_preset_show(s_preset);
            break;
        case BTN_EV_STORE:
            if (s_preset < 1 || s_preset > PRESET_MAX) {
                s_preset = 1;  /* mai scelto, o RAM RTC non valida (brownout) */
            }
            zb_knob_send_store_scene(s_preset);
            led_preset_stored(s_preset);
            break;
        default: break;
        }
        return;
    }

    if (id == BTN_BOOT && ev == BTN_EV_CLICK) {
        const uint32_t mv = battery_read_mv();
        zb_knob_report_battery(mv, battery_percent(mv));
    }
}

/* ------------------------------------------------------------------ batteria */

static uint32_t s_batt_reported_ms;
static bool s_batt_reported;
static bool s_batt_level_shown;

static void report_battery(void)
{
    const uint32_t mv = battery_read_mv();
    s_batt_reported = true;
    s_batt_reported_ms = app_millis();
    s_batt_last_t = time(NULL);
    if (mv < BATT_VALID_MIN_MV) {
        ESP_LOGW(TAG, "misura batteria non valida (%lu mV): nessun report", (unsigned long)mv);
        return;
    }
    const uint8_t pct = battery_percent(mv);
    zb_knob_report_battery(mv, pct);
    if (battery_charge_state() != CHARGE_NONE) {
        return;  /* in carica il LED mostra gia' lo stato della ricarica */
    }
    const wake_reason_t w = power_wake_reason();
    if (pct <= LOW_BATT_PCT) {
        ESP_LOGW(TAG, "batteria scarica (%lu mV): ricaricare", (unsigned long)mv);
        led_set_pattern(LED_LOW_BATT);
    } else if (!s_batt_level_shown && (w == WAKE_BUTTON || w == WAKE_POWER_ON)) {
        led_battery_level(pct);  /* un lampo quando e' l'utente a svegliarla: verde / giallo / rosso */
    }
    s_batt_level_shown = true;
}

/* Il report e' dovuto al primo avvio, al risveglio da timer, oppure se dall'ultimo sono passate
 * piu' di 4 ore: un urto che sveglia il LIS3DH non deve costare un report (e il LED) ogni volta. */
static bool battery_report_due(void)
{
    const wake_reason_t w = power_wake_reason();
    if (w == WAKE_POWER_ON || w == WAKE_TIMER) {
        return true;
    }
    return (time(NULL) - s_batt_last_t) >= BATTERY_PERIOD_S;
}

/* ------------------------------------------------------------------ ricarica */

static charge_state_t s_charge = CHARGE_NONE;

static void update_charge_led(void)
{
    const charge_state_t c = battery_charge_state();
    if (c == s_charge) {
        return;
    }
    s_charge = c;
    ESP_LOGI(TAG, "USB: %s", c == CHARGE_NONE ? "scollegata" : c == CHARGE_ACTIVE ? "in carica" : "carica completa");
    led_set_background(c == CHARGE_ACTIVE ? LED_BG_CHARGING : c == CHARGE_DONE ? LED_BG_FULL : LED_BG_NONE);
    if (c == CHARGE_NONE) {
        input_touch_activity();  /* scollegato il cavo: il conteggio per il letargo riparte da ora */
    }
}

/* ------------------------------------------------------------------ letargo */

#if CONFIG_KNOB_DEEP_SLEEP_ENABLE
static bool deep_sleep_due(const rot_state_t *r)
{
    const uint32_t now = app_millis();
    if (input_is_active() || uxQueueMessagesWaiting(s_queue) || r->level_acc || r->ct_acc) {
        return false;
    }
    if (s_charge != CHARGE_NONE) {
        return false;  /* con l'USB collegata si resta svegli e si mostra la ricarica */
    }
    if (now - r->last_send_ms < LAST_CMD_MARGIN_MS) {
        return false;  /* lascia partire l'ultimo comando (con le ritrasmissioni APS) */
    }
    const uint32_t idle = now - input_last_activity_ms();

    if (!zb_knob_joined()) {
        /* rete assente o pairing senza esito: non consumare la batteria all'infinito */
        return now >= (uint32_t)CONFIG_KNOB_PAIRING_TIMEOUT_S * 1000u && idle >= 30000;
    }
    if (!input_had_user_activity()) {
        if (power_wake_reason() == WAKE_TIMER) {
            return s_batt_reported && (now - s_batt_reported_ms) >= BATT_REPORT_MARGIN_MS;
        }
        if (power_wake_reason() == WAKE_MOTION) {
            return idle >= (uint32_t)CONFIG_KNOB_MOTION_WAKE_TIMEOUT_S * 1000u;
        }
    }
    return idle >= (uint32_t)CONFIG_KNOB_DEEP_SLEEP_AFTER_S * 1000u;
}

static void enter_deep_sleep(void)
{
    ESP_LOGI(TAG, "nessuna attivita': letargo");
    if (s_motion == MOTION_LIS3DH) {
        /* Azzera il latch di INT1; se il dispositivo sta ancora vibrando il latch si riarma:
         * meglio rimandare il letargo che dormire senza risveglio da movimento. */
        for (int i = 0; i < 3 && gpio_get_level(PIN_LIS_INT) == 0; i++) {
            if (lis3dh_clear_interrupt() != ESP_OK) {
                ESP_LOGW(TAG, "LIS3DH non risponde: letargo senza risveglio da movimento");
                break;
            }
        }
        if (gpio_get_level(PIN_LIS_INT) == 0) {
            ESP_LOGW(TAG, "movimento in corso: letargo rimandato");
            input_touch_activity();
            return;
        }
    }
    if (input_is_active() || uxQueueMessagesWaiting(s_queue)) {
        return;  /* un tocco e' arrivato mentre azzeravamo il LIS3DH (fino a 360 ms): si riprova al giro dopo */
    }
    input_prepare_deep_sleep();
    /* Con il lock dello stack nessuna scrittura su zb_storage o trasmissione resta a meta' */
    esp_zb_lock_acquire(portMAX_DELAY);
    power_enter_deep_sleep(input_deep_sleep_wake_mask(), s_motion);
}
#endif

/* ------------------------------------------------------------------ task applicativo */

static void app_task(void *arg)
{
    (void)arg;
    rot_state_t rot = {0};

    if (s_preset > PRESET_MAX) {
        s_preset = 0;  /* RAM RTC non valida (brownout, reset) */
    }

    for (;;) {
        const bool pending = rot.level_acc || rot.ct_acc;
        /* Da fermi e non in carica il task si sveglia di rado: ogni risveglio dal light sleep
         * costa 1-2 ms a 20 mA. Il cavo USB sveglia il task di input (VBUS_DET), quindi
         * input_is_active() torna true e il LED di ricarica si aggiorna subito. */
        const TickType_t to = pending ? pdMS_TO_TICKS(10)
                              : (s_charge != CHARGE_NONE || input_is_active() || !zb_knob_joined())
                                    ? pdMS_TO_TICKS(500)
                                    : pdMS_TO_TICKS(5000);
        app_event_t ev;
        if (xQueueReceive(s_queue, &ev, to) == pdTRUE) {

            /* Reset di fabbrica: funziona anche fuori rete */
            if (ev.type == EV_BUTTON && ev.btn.ev == BTN_EV_VERY_LONG &&
                (ev.btn.id == BTN_ENC || ev.btn.id == BTN_BOOT)) {
                zb_knob_factory_reset();
            } else if (app_millis() - ev.ts_ms > EVENT_MAX_AGE_MS) {
                ESP_LOGW(TAG, "evento troppo vecchio, scartato");
            } else if (!zb_knob_joined()) {
                /* Dopo il letargo la rete richiede qualche centinaio di ms: l'evento torna in
                 * testa alla coda e si riprova fra poco, senza bloccare il resto del loop */
                if (xQueueSendToFront(s_queue, &ev, pdMS_TO_TICKS(20)) != pdTRUE) {
                    ESP_LOGW(TAG, "coda piena, evento perso");  /* input_task (prio 6) ha riempito il posto liberato */
                }
                zb_knob_wait_joined(100);
            } else if (ev.type == EV_ROTATE) {
                if (ev.rot.shifted) {
                    rot.ct_acc += ev.rot.detents;
                } else {
                    rot.level_acc += ev.rot.detents;
                }
            } else {
                if (rot.level_acc || rot.ct_acc) {
                    flush_rotation(&rot);  /* mantiene l'ordine dei comandi */
                }
                handle_button(ev.btn.id, ev.btn.ev);
            }
        }

        const uint32_t now = app_millis();
        update_charge_led();

        if ((rot.level_acc || rot.ct_acc) && zb_knob_joined() &&
            now - rot.last_send_ms >= CONFIG_KNOB_SEND_INTERVAL_MS) {
            flush_rotation(&rot);
        }

        /* Batteria: quando e' dovuto (vedi battery_report_due) e poi ogni 4 ore di veglia */
        if (zb_knob_joined() &&
            ((!s_batt_reported && battery_report_due()) ||
             (s_batt_reported && now - s_batt_reported_ms >= BATTERY_PERIOD_MS))) {
            report_battery();
        }

#if CONFIG_KNOB_DEEP_SLEEP_ENABLE
        if (deep_sleep_due(&rot)) {
            enter_deep_sleep();
        }
#endif
    }
}

void app_main(void)
{
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        err = nvs_flash_init();
    }
    ESP_ERROR_CHECK(err);

    ESP_ERROR_CHECK(power_init());
    ESP_ERROR_CHECK(led_init());

    if (battery_init() != ESP_OK) {
        ESP_LOGW(TAG, "misura batteria non disponibile");
    }

#if CONFIG_KNOB_LIS3DH_ENABLE
    if (lis3dh_init() == ESP_OK) {
        s_motion = MOTION_LIS3DH;
    }
#if CONFIG_KNOB_VIBRATION_SWITCH_FALLBACK
    else {
        ESP_LOGI(TAG, "uso il sensore a vibrazione su GPIO%d", PIN_LIS_INT);
        /* contatto verso GND: ingresso con pull-up (anche per riportare il pad al GPIO digitale) */
        gpio_config_t io = {
            .pin_bit_mask = 1ULL << PIN_LIS_INT,
            .mode = GPIO_MODE_INPUT,
            .pull_up_en = GPIO_PULLUP_ENABLE,
        };
        ESP_ERROR_CHECK(gpio_config(&io));
        s_motion = MOTION_SWITCH;
    }
#endif
#endif

    s_queue = xQueueCreate(32, sizeof(app_event_t));
    ESP_ERROR_CHECK(s_queue ? ESP_OK : ESP_ERR_NO_MEM);
    const uint32_t woke_btn = (power_wake_reason() == WAKE_BUTTON)
                                  ? input_gpio_mask_to_btn_mask(power_wake_gpio_mask())
                                  : 0;
    ESP_ERROR_CHECK(input_init(s_queue, woke_btn));
    ESP_ERROR_CHECK(zb_knob_start());

    xTaskCreate(app_task, "app", 4096, NULL, 5, NULL);
}
