# Claude Code: firmware Smart Zigbee Knob (ESP-IDF)

Manopola Zigbee a batteria su ESP32-C6-MINI-1: encoder PEC11R, LIS3DH per il risveglio, LED SK6812MINI-E,
LiPo con MCP73831, USB-C. Sleepy End Device: light sleep dopo 1,5 s, letargo (deep sleep) dopo 10 min.
**ESP-IDF v6.1** (target `esp32c6`), esp-zigbee-lib / esp-zboss-lib **1.6.9**, led_strip 3.x.

Il progetto completo sta un livello sopra: `../README.md` (gesti, LED, energia, flash, Z2M), `../docs/HARDWARE.md`
(pinout, schema, PCB), `../PCB/` (KiCad), `../Case/` (contenitore). Questa cartella e' il solo progetto IDF.

## Pinout (deve restare uguale a schema, HARDWARE.md e Kconfig)
ENC_SW IO4, LIS3DH_INT IO5, VBAT_ADC IO6, VBUS_DET IO7, BOOT IO9, USB D-/D+ IO12/IO13,
CHG_DET IO14, UART TX/RX IO16/IO17 (J3), ENC_A IO18, ENC_B IO19, I2C SDA IO20 SCL IO21,
LED_DATA IO22, LED_PWR IO23 (P-MOS attivo basso). Liberi: IO0-3, IO8, IO15.

## Comandi
```powershell
. C:\Espressif	ools\Microsoft.v6.1.PowerShell_profile.ps1
cd C:\Lavori\ESP-IDF\SmartZigbeeKnob\Firmware
idf.py build
idf.py -p COMx flash monitor
```
Da Bash: `pwsh -NoProfile -Command ". C:\Espressif\tools\Microsoft.v6.1.PowerShell_profile.ps1; idf.py build"`.

## Sorgenti (`main/`)
`main.c` logica eventi -> comandi Zigbee, batteria, letargo; `input.c` encoder PCNT, pulsante, risveglio;
`buttons.c` debounce e gesti; `zb_knob.c` stack Zigbee; `power.c` sleep; `lis3dh.c`; `battery.c`; `led.c`;
`Kconfig.projbuild` tutti i parametri (pin, tempi, soglie). Convertitore Z2M in `zigbee2mqtt/`.

## .claude
- agents: esp-idf-zigbee-reviewer, esp-idf-embedded-reviewer, esp-idf-raii-debugger, esp-idf-6.1-debugger,
  zigbee-integration-expert. skills: esp-idf-6.1-build, firmware-review, zigbee-collaudo.
  rules: firmware, zigbee, stile.

## Stato al 2026-11-28
Compila con IDF 6.1 (circa 579 KB con -Os); revisioni con gli agenti e race condition sistemate; non ancora provato
su hardware. Prossimi passi: flash dalla USB-C, consumi con PPK2 (skill zigbee-collaudo), convertitore Z2M.
