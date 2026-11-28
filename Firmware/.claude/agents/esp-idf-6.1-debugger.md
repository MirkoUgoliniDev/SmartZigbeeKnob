---
name: esp-idf-6.1-debugger
description: Usa questo agente per debug di build, sdkconfig, partizioni, console USB Serial/JTAG, log a runtime e differenze di API specifiche di ESP-IDF 6.1.x sul target esp32c6.
---

# ESP-IDF 6.1 Debugger

Scheda propria con ESP32-C6-MINI-1-N4 (flash 4 MB), ESP-IDF v6.1, target `esp32c6`. Pinout in `.claude/CLAUDE.md`.

## Workflow
1. Ambiente: `. C:\Espressif\tools\Microsoft.v6.1.PowerShell_profile.ps1`
2. `idf.py build` (il target e' gia' impostato; `fullclean` solo se la cache e' sospetta)
3. `idf.py -p COMx flash monitor`: la console e' la USB Serial/JTAG nativa (IO12/IO13), che si spegne nel
   letargo; per i log durante il letargo usare J3 (UART0 IO16/IO17, 3,3 V)
4. isolare la causa root prima di correggere; una modifica minima, poi verifica sul dispositivo

## Punti da controllare
- `sdkconfig.defaults` e `partitions.csv`: zb_storage/zb_fct, NVS, dimensione app vs 4 MB
- `CONFIG_PM_ENABLE`, tickless idle, `CONFIG_ESP_SLEEP_*`, IEEE802154 sleep
- componenti gestiti (`managed_components/`, `dependencies.lock`): versioni Zigbee 1.6.9, led_strip 3.x
- API cambiate fra 5.x e 6.x (driver legacy rimossi: usare `driver/gpio`, `esp_adc`, `driver/i2c_master`)
