/*
 * Smart Zigbee Knob - stack Zigbee
 */
#include <string.h>
#include "esp_log.h"
#include "esp_check.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/event_groups.h"
#include "esp_zigbee_core.h"
#include "ha/esp_zigbee_ha_standard.h"
#include "zcl/esp_zigbee_zcl_power_config.h"

#include "board.h"
#include "led.h"
#include "input.h"
#include "zb_knob.h"

static const char *TAG = "zigbee";

#define EVT_JOINED BIT0

static EventGroupHandle_t s_events;

/* Valori correnti degli attributi batteria (unita' ZCL) */
static uint8_t s_batt_voltage_100mv = 0;
static uint8_t s_batt_pct_x2 = 0;

/* ------------------------------------------------------------------ stato */

bool zb_knob_joined(void)
{
    return s_events && (xEventGroupGetBits(s_events) & EVT_JOINED);
}

bool zb_knob_wait_joined(uint32_t timeout_ms)
{
    return xEventGroupWaitBits(s_events, EVT_JOINED, pdFALSE, pdTRUE, pdMS_TO_TICKS(timeout_ms)) & EVT_JOINED;
}

static void set_joined(bool joined)
{
    if (joined) {
        xEventGroupSetBits(s_events, EVT_JOINED);
    } else {
        xEventGroupClearBits(s_events, EVT_JOINED);
    }
}

/* ------------------------------------------------------------------ commissioning */

static void bdb_start_cb(uint8_t mode_mask)
{
    if (esp_zb_bdb_start_top_level_commissioning(mode_mask) != ESP_OK) {
        ESP_LOGW(TAG, "avvio commissioning fallito");
    }
}

void esp_zb_app_signal_handler(esp_zb_app_signal_t *signal_struct)
{
    uint32_t *p_sg_p = signal_struct->p_app_signal;
    esp_err_t err = signal_struct->esp_err_status;
    esp_zb_app_signal_type_t sig = *p_sg_p;

    switch (sig) {
    case ESP_ZB_ZDO_SIGNAL_SKIP_STARTUP:
        ESP_LOGI(TAG, "inizializzazione stack");
        esp_zb_bdb_start_top_level_commissioning(ESP_ZB_BDB_MODE_INITIALIZATION);
        break;

    case ESP_ZB_BDB_SIGNAL_DEVICE_FIRST_START:
    case ESP_ZB_BDB_SIGNAL_DEVICE_REBOOT:
        if (err == ESP_OK) {
            if (esp_zb_bdb_is_factory_new()) {
                ESP_LOGI(TAG, "nessuna rete salvata: avvio pairing (permit join su Z2M/ZHA)");
                led_set_pattern(LED_PAIRING);
                esp_zb_bdb_start_top_level_commissioning(ESP_ZB_BDB_MODE_NETWORK_STEERING);
            } else {
                ESP_LOGI(TAG, "rientrato in rete (short 0x%04hx, canale %d)",
                         esp_zb_get_short_address(), esp_zb_get_current_channel());
                set_joined(true);
            }
        } else {
            ESP_LOGW(TAG, "%s fallito (%s), riprovo", esp_zb_zdo_signal_to_string(sig), esp_err_to_name(err));
            esp_zb_scheduler_alarm((esp_zb_callback_t)bdb_start_cb, ESP_ZB_BDB_MODE_INITIALIZATION, 1000);
        }
        break;

    case ESP_ZB_BDB_SIGNAL_STEERING:
        if (err == ESP_OK) {
            ESP_LOGI(TAG, "associato! PAN 0x%04hx, canale %d, short 0x%04hx",
                     esp_zb_get_pan_id(), esp_zb_get_current_channel(), esp_zb_get_short_address());
            led_set_pattern(LED_JOINED);
            set_joined(true);
        } else {
            ESP_LOGI(TAG, "rete non trovata (%s), riprovo", esp_err_to_name(err));
            esp_zb_scheduler_alarm((esp_zb_callback_t)bdb_start_cb, ESP_ZB_BDB_MODE_NETWORK_STEERING, 2000);
        }
        break;

    case ESP_ZB_ZDO_SIGNAL_LEAVE: {
        esp_zb_zdo_signal_leave_params_t *lp = esp_zb_app_signal_get_params(p_sg_p);
        set_joined(false);
        if (lp && lp->leave_type == ESP_ZB_NWK_LEAVE_TYPE_REJOIN) {
            /* "leave & rejoin" (manutenzione, cambio canale/parent): lo stack rientra da solo */
            ESP_LOGW(TAG, "leave con rejoin: attendo il rientro in rete");
        } else {
            ESP_LOGW(TAG, "rimosso dalla rete: reset e nuovo pairing");
            esp_zb_factory_reset();
        }
        break;
    }

    case ESP_ZB_BDB_SIGNAL_TC_REJOIN_DONE:
        if (err == ESP_OK) {
            ESP_LOGI(TAG, "rejoin completato");
            set_joined(true);
        } else {
            ESP_LOGW(TAG, "rejoin fallito (%s): cerco la rete", esp_err_to_name(err));
            esp_zb_scheduler_alarm((esp_zb_callback_t)bdb_start_cb, ESP_ZB_BDB_MODE_NETWORK_STEERING, 2000);
        }
        break;

    case ESP_ZB_NLME_STATUS_INDICATION: {
        /* Parent sparito (router spento, coordinatore riavviato): i comandi andrebbero persi in
         * silenzio; l'app aspetta il rientro in rete (rejoin automatico dello stack). */
        esp_zb_zdo_signal_nwk_status_indication_params_t *ns = esp_zb_app_signal_get_params(p_sg_p);
        if (ns && ns->status == ESP_ZB_NWK_COMMAND_STATUS_PARENT_LINK_FAILURE) {
            ESP_LOGW(TAG, "parent non raggiungibile: rejoin in corso");
            set_joined(false);
        }
        break;
    }

    case ESP_ZB_NWK_SIGNAL_NO_ACTIVE_LINKS_LEFT:
    case ESP_ZB_ZDO_DEVICE_UNAVAILABLE:
        ESP_LOGW(TAG, "rete persa (%s): cerco la rete", esp_zb_zdo_signal_to_string(sig));
        set_joined(false);
        esp_zb_scheduler_alarm((esp_zb_callback_t)bdb_start_cb, ESP_ZB_BDB_MODE_NETWORK_STEERING, 1000);
        break;

    case ESP_ZB_COMMON_SIGNAL_CAN_SLEEP:
        /* Mentre l'utente gira la manopola (comando ogni 80 ms) non vale la pena addormentare lo
         * stack: lo stack ripropone il segnale al giro successivo. */
        if (!input_is_active()) {
            esp_zb_sleep_now();
        }
        break;

    default:
        ESP_LOGD(TAG, "segnale %s (0x%x), stato %s", esp_zb_zdo_signal_to_string(sig), sig, esp_err_to_name(err));
        break;
    }
}

static esp_err_t zb_action_handler(esp_zb_core_action_callback_id_t callback_id, const void *message)
{
    switch (callback_id) {
    case ESP_ZB_CORE_CMD_DEFAULT_RESP_CB_ID:
        break;  /* risposte ai nostri comandi: niente da fare */
    default:
        ESP_LOGD(TAG, "azione 0x%x", callback_id);
        break;
    }
    return ESP_OK;
}

/* ------------------------------------------------------------------ data model */

static esp_zb_cluster_list_t *create_clusters(void)
{
    esp_zb_cluster_list_t *cl = esp_zb_zcl_cluster_list_create();

    /* Basic */
    esp_zb_basic_cluster_cfg_t basic_cfg = {
        .zcl_version = ESP_ZB_ZCL_BASIC_ZCL_VERSION_DEFAULT_VALUE,
        .power_source = ESP_ZB_ZCL_BASIC_POWER_SOURCE_BATTERY,
    };
    esp_zb_attribute_list_t *basic = esp_zb_basic_cluster_create(&basic_cfg);
    esp_zb_basic_cluster_add_attr(basic, ESP_ZB_ZCL_ATTR_BASIC_MANUFACTURER_NAME_ID, (void *)KNOB_MANUFACTURER);
    esp_zb_basic_cluster_add_attr(basic, ESP_ZB_ZCL_ATTR_BASIC_MODEL_IDENTIFIER_ID, (void *)KNOB_MODEL);
    esp_zb_basic_cluster_add_attr(basic, ESP_ZB_ZCL_ATTR_BASIC_SW_BUILD_ID, (void *)KNOB_SW_BUILD);
    esp_zb_cluster_list_add_basic_cluster(cl, basic, ESP_ZB_ZCL_CLUSTER_SERVER_ROLE);

    /* Identify (server + client) */
    esp_zb_identify_cluster_cfg_t id_cfg = {.identify_time = 0};
    esp_zb_cluster_list_add_identify_cluster(cl, esp_zb_identify_cluster_create(&id_cfg), ESP_ZB_ZCL_CLUSTER_SERVER_ROLE);
    esp_zb_cluster_list_add_identify_cluster(cl, esp_zb_zcl_attr_list_create(ESP_ZB_ZCL_CLUSTER_ID_IDENTIFY),
                                             ESP_ZB_ZCL_CLUSTER_CLIENT_ROLE);

    /* Power Configuration: batteria */
    esp_zb_attribute_list_t *pwr = esp_zb_zcl_attr_list_create(ESP_ZB_ZCL_CLUSTER_ID_POWER_CONFIG);
    esp_zb_power_config_cluster_add_attr(pwr, ESP_ZB_ZCL_ATTR_POWER_CONFIG_BATTERY_VOLTAGE_ID, &s_batt_voltage_100mv);
    esp_zb_power_config_cluster_add_attr(pwr, ESP_ZB_ZCL_ATTR_POWER_CONFIG_BATTERY_PERCENTAGE_REMAINING_ID, &s_batt_pct_x2);
    esp_zb_cluster_list_add_power_config_cluster(cl, pwr, ESP_ZB_ZCL_CLUSTER_SERVER_ROLE);

    /* Client: comandi verso le luci */
    esp_zb_cluster_list_add_on_off_cluster(cl, esp_zb_zcl_attr_list_create(ESP_ZB_ZCL_CLUSTER_ID_ON_OFF),
                                           ESP_ZB_ZCL_CLUSTER_CLIENT_ROLE);
    esp_zb_cluster_list_add_level_cluster(cl, esp_zb_zcl_attr_list_create(ESP_ZB_ZCL_CLUSTER_ID_LEVEL_CONTROL),
                                          ESP_ZB_ZCL_CLUSTER_CLIENT_ROLE);
    esp_zb_cluster_list_add_color_control_cluster(cl, esp_zb_zcl_attr_list_create(ESP_ZB_ZCL_CLUSTER_ID_COLOR_CONTROL),
                                                  ESP_ZB_ZCL_CLUSTER_CLIENT_ROLE);
    esp_zb_cluster_list_add_scenes_cluster(cl, esp_zb_zcl_attr_list_create(ESP_ZB_ZCL_CLUSTER_ID_SCENES),
                                           ESP_ZB_ZCL_CLUSTER_CLIENT_ROLE);
    esp_zb_cluster_list_add_groups_cluster(cl, esp_zb_zcl_attr_list_create(ESP_ZB_ZCL_CLUSTER_ID_GROUPS),
                                           ESP_ZB_ZCL_CLUSTER_CLIENT_ROLE);
    return cl;
}

static void zb_task(void *arg)
{
    (void)arg;
    esp_zb_cfg_t cfg = {
        .esp_zb_role = ESP_ZB_DEVICE_TYPE_ED,
        .install_code_policy = false,
        .nwk_cfg.zed_cfg = {
            .ed_timeout = ESP_ZB_ED_AGING_TIMEOUT_16384MIN,  /* ~11 giorni: sopravvive al letargo */
            .keep_alive = CONFIG_KNOB_ZB_KEEP_ALIVE_MS,
        },
    };
    esp_zb_sleep_enable(true);
    esp_zb_init(&cfg);
    esp_zb_set_rx_on_when_idle(false);  /* Sleepy End Device */

    esp_zb_ep_list_t *eps = esp_zb_ep_list_create();
    esp_zb_endpoint_config_t ep_cfg = {
        .endpoint = KNOB_ENDPOINT,
        .app_profile_id = ESP_ZB_AF_HA_PROFILE_ID,
        .app_device_id = ESP_ZB_HA_COLOR_DIMMER_SWITCH_DEVICE_ID,
        .app_device_version = 0,
    };
    esp_zb_ep_list_add_ep(eps, create_clusters(), ep_cfg);
    esp_zb_device_register(eps);
    esp_zb_core_action_handler_register(zb_action_handler);
    esp_zb_set_primary_network_channel_set(ESP_ZB_TRANSCEIVER_ALL_CHANNELS_MASK);

    ESP_ERROR_CHECK(esp_zb_start(false));
    esp_zb_stack_main_loop();
}

esp_err_t zb_knob_start(void)
{
    s_events = xEventGroupCreate();
    ESP_RETURN_ON_FALSE(s_events, ESP_ERR_NO_MEM, TAG, "event group");

    esp_zb_platform_config_t pcfg = {
        .radio_config = {.radio_mode = ZB_RADIO_MODE_NATIVE},
        .host_config = {.host_connection_mode = ZB_HOST_CONNECTION_MODE_NONE},
    };
    ESP_RETURN_ON_ERROR(esp_zb_platform_config(&pcfg), TAG, "platform config");

    BaseType_t ok = xTaskCreate(zb_task, "zigbee", 8192, NULL, 5, NULL);
    ESP_RETURN_ON_FALSE(ok == pdPASS, ESP_ERR_NO_MEM, TAG, "task");
    return ESP_OK;
}

/* ------------------------------------------------------------------ comandi */

/* Indirizzamento tramite tabella di binding (coordinatore e/o lampade/gruppi) */
#define BOUND_CMD_INIT                                              \
    .zcl_basic_cmd = {.src_endpoint = KNOB_ENDPOINT},              \
    .address_mode = ESP_ZB_APS_ADDR_MODE_DST_ADDR_ENDP_NOT_PRESENT

void zb_knob_send_toggle(void)
{
    esp_zb_zcl_on_off_cmd_t c = {
        BOUND_CMD_INIT,
        .on_off_cmd_id = ESP_ZB_ZCL_CMD_ON_OFF_TOGGLE_ID,
    };
    esp_zb_lock_acquire(portMAX_DELAY);
    esp_zb_zcl_on_off_cmd_req(&c);
    esp_zb_lock_release();
    ESP_LOGI(TAG, "-> toggle");
}

void zb_knob_send_level_step(bool up, uint8_t step, uint16_t transition_ds)
{
    esp_zb_zcl_level_step_cmd_t c = {
        BOUND_CMD_INIT,
        .step_mode = up ? 0x00 : 0x01,  /* ZCL: 0 = su, 1 = giu' */
        .step_size = step,
        .transition_time = transition_ds,
    };
    esp_zb_lock_acquire(portMAX_DELAY);
    /* "with on/off": girando verso l'alto una luce spenta si accende */
    esp_zb_zcl_level_step_with_onoff_cmd_req(&c);
    esp_zb_lock_release();
    ESP_LOGI(TAG, "-> luminosita' %s %u", up ? "+" : "-", step);
}

void zb_knob_send_move_to_level(uint8_t level, uint16_t transition_ds)
{
    esp_zb_zcl_move_to_level_cmd_t c = {
        BOUND_CMD_INIT,
        .level = level,
        .transition_time = transition_ds,
    };
    esp_zb_lock_acquire(portMAX_DELAY);
    esp_zb_zcl_level_move_to_level_with_onoff_cmd_req(&c);
    esp_zb_lock_release();
    ESP_LOGI(TAG, "-> livello %u", level);
}

void zb_knob_send_ct_step(bool warmer, uint16_t step_mired, uint16_t transition_ds)
{
    esp_zb_zcl_color_step_color_temperature_cmd_t c = {
        BOUND_CMD_INIT,
        /* piu' mired = luce piu' calda */
        .move_mode = warmer ? ESP_ZB_ZCL_CMD_COLOR_CONTROL_STEP_UP : ESP_ZB_ZCL_CMD_COLOR_CONTROL_STEP_DOWN,
        .step_size = step_mired,
        .transition_time = transition_ds,
        .color_temperature_minimum = CONFIG_KNOB_CT_MIN,
        .color_temperature_maximum = CONFIG_KNOB_CT_MAX,
    };
    esp_zb_lock_acquire(portMAX_DELAY);
    esp_zb_zcl_color_step_color_temperature_cmd_req(&c);
    esp_zb_lock_release();
    ESP_LOGI(TAG, "-> temperatura colore %s %u", warmer ? "calda" : "fredda", step_mired);
}

void zb_knob_send_recall_scene(uint8_t scene_id)
{
    esp_zb_zcl_scenes_recall_scene_cmd_t c = {
        BOUND_CMD_INIT,
        .group_id = CONFIG_KNOB_SCENE_GROUP_ID,
        .scene_id = scene_id,
    };
    esp_zb_lock_acquire(portMAX_DELAY);
    esp_zb_zcl_scenes_recall_scene_cmd_req(&c);
    esp_zb_lock_release();
    ESP_LOGI(TAG, "-> richiama preset %u", scene_id);
}

void zb_knob_send_store_scene(uint8_t scene_id)
{
    esp_zb_zcl_scenes_store_scene_cmd_t c = {
        BOUND_CMD_INIT,
        .group_id = CONFIG_KNOB_SCENE_GROUP_ID,
        .scene_id = scene_id,
    };
    esp_zb_lock_acquire(portMAX_DELAY);
    esp_zb_zcl_scenes_store_scene_cmd_req(&c);
    esp_zb_lock_release();
    ESP_LOGI(TAG, "-> salva preset %u", scene_id);
}

static void report_attr(uint16_t attr_id)
{
    esp_zb_zcl_report_attr_cmd_t r = {
        .zcl_basic_cmd = {
            .dst_addr_u.addr_short = 0x0000,  /* coordinatore */
            .dst_endpoint = 1,
            .src_endpoint = KNOB_ENDPOINT,
        },
        .address_mode = ESP_ZB_APS_ADDR_MODE_16_ENDP_PRESENT,
        .clusterID = ESP_ZB_ZCL_CLUSTER_ID_POWER_CONFIG,
        .direction = ESP_ZB_ZCL_CMD_DIRECTION_TO_CLI,
        .attributeID = attr_id,
    };
    esp_zb_zcl_report_attr_cmd_req(&r);
}

void zb_knob_report_battery(uint32_t mv, uint8_t percent)
{
    uint8_t v = (uint8_t)((mv + 50) / 100);
    uint8_t p = (uint8_t)(percent * 2);
    esp_zb_lock_acquire(portMAX_DELAY);
    esp_zb_zcl_set_attribute_val(KNOB_ENDPOINT, ESP_ZB_ZCL_CLUSTER_ID_POWER_CONFIG, ESP_ZB_ZCL_CLUSTER_SERVER_ROLE,
                                 ESP_ZB_ZCL_ATTR_POWER_CONFIG_BATTERY_VOLTAGE_ID, &v, false);
    esp_zb_zcl_set_attribute_val(KNOB_ENDPOINT, ESP_ZB_ZCL_CLUSTER_ID_POWER_CONFIG, ESP_ZB_ZCL_CLUSTER_SERVER_ROLE,
                                 ESP_ZB_ZCL_ATTR_POWER_CONFIG_BATTERY_PERCENTAGE_REMAINING_ID, &p, false);
    report_attr(ESP_ZB_ZCL_ATTR_POWER_CONFIG_BATTERY_VOLTAGE_ID);
    report_attr(ESP_ZB_ZCL_ATTR_POWER_CONFIG_BATTERY_PERCENTAGE_REMAINING_ID);
    esp_zb_lock_release();
    ESP_LOGI(TAG, "-> batteria %lu mV, %u%%", (unsigned long)mv, percent);
}

void zb_knob_factory_reset(void)
{
    ESP_LOGW(TAG, "reset di fabbrica");
    led_set_pattern(LED_RESET);
    vTaskDelay(pdMS_TO_TICKS(1000));
    esp_zb_lock_acquire(portMAX_DELAY);
    esp_zb_factory_reset();  /* cancella la rete e riavvia */
    esp_zb_lock_release();
}
