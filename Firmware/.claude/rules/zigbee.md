# Regole Zigbee (esp-zigbee-lib / esp-zboss-lib 1.6.9, ESP32-C6)

- Il dispositivo è uno **Sleepy End Device**: `esp_zb_sleep_enable(true)` prima di `esp_zb_init`,
  `esp_zb_set_rx_on_when_idle(false)`, keep-alive `CONFIG_KNOB_ZB_KEEP_ALIVE_MS` (7500 ms, sotto i 7,68 s di
  persistenza del parent), `ed_timeout` 16384 min. Non cambiare questi valori senza misurare con il PPK2.
- Ogni chiamata allo stack fuori dal task Zigbee (comandi, attributi, report, factory reset) sta fra
  `esp_zb_lock_acquire(portMAX_DELAY)` e `esp_zb_lock_release()`, su ogni percorso. Dentro
  `esp_zb_app_signal_handler` il lock è già preso: non riprenderlo e non bloccare (niente delay, niente attese).
- Il letargo profondo si entra **con il lock dello stack preso** (`enter_deep_sleep` in main.c), dopo i margini
  `LAST_CMD_MARGIN_MS` / `BATT_REPORT_MARGIN_MS`: niente scritture NVRAM o ritrasmissioni APS a metà.
- Stato "in rete" (`set_joined`) solo da: STEERING ok, DEVICE_REBOOT ok, TC_REJOIN_DONE ok; va tolto su
  LEAVE, PARENT_LINK_FAILURE, NO_ACTIVE_LINKS_LEFT, DEVICE_UNAVAILABLE. Un LEAVE con `leave_type` REJOIN
  **non** fa il factory reset.
- Comandi verso le luci via **binding** (`ESP_ZB_APS_ADDR_MODE_DST_ADDR_ENDP_NOT_PRESENT`), mai indirizzi
  fissi; report batteria al coordinatore (0x0000, endpoint 1) con `direction = TO_CLI`.
- Endpoint 1 = Color Dimmer Switch: cluster server Basic, Identify, Power Config; client On/Off, Level,
  Color Control, Scenes, Groups. Aggiungere cluster o attributi vuol dire aggiornare anche
  `zigbee2mqtt/smart_zigbee_knob.mjs` e la tabella gesti del README.
- Dopo una modifica al modello dati o al nome modello/costruttore (`KNOB_MODEL`, `KNOB_MANUFACTURER` in
  board.h) il dispositivo va rimesso in pairing (factory reset) e il convertitore Z2M ricaricato.
- `ESP_ZB_COMMON_SIGNAL_CAN_SLEEP` → `esp_zb_sleep_now()` solo se `!input_is_active()`.
- Versioni: la serie 2.x di esp-zigbee-lib cambia le API; restare su `~1.6.9` (manifest in
  `main/idf_component.yml`, lock in `dependencies.lock`).
