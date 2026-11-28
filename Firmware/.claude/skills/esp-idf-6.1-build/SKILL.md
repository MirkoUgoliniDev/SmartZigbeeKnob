---
name: esp-idf-6.1-build
description: Build e flash del firmware Smart Zigbee Knob con ESP-IDF v6.1 (target esp32c6): attivazione ambiente, idf.py build, controllo dimensione, flash e monitor dalla USB-C. Usare dopo ogni modifica al codice e prima di ogni commit.
---

# Skill: ESP-IDF 6.1 Build

## Ambiente (PowerShell)
```powershell
. C:\Espressif\tools\Microsoft.v6.1.PowerShell_profile.ps1
cd C:\Lavori\ESP-IDF\SmartZigbeeKnob\Firmware
idf.py build
```
Da Bash: `pwsh -NoProfile -Command ". C:\Espressif\tools\Microsoft.v6.1.PowerShell_profile.ps1; idf.py build"`.
Il target `esp32c6` e' gia' impostato: `set-target` solo su progetto vergine. `fullclean` solo se la
cache e' sospetta (componenti non trovati, Kconfig incoerente).

## Flash e monitor
```powershell
idf.py -p COMx flash monitor
```
Prima volta: BOOT premuto, RESET premuto e rilasciato, BOOT rilasciato. Console = USB Serial/JTAG nativa.
`idf.py -p COMx erase-flash flash` cancella anche l'associazione Zigbee.

## Controlli
- la build chiude con "Project build complete" e zero warning nuovi
- dimensione app entro la partizione in `partitions.csv` (flash 4 MB, zb_storage/zb_fct presenti)
- `dependencies.lock`: esp-zigbee-lib / esp-zboss-lib 1.6.9, led_strip 3.x
- se il README descrive gesti, colori o tempi cambiati, aggiornarlo nello stesso commit
