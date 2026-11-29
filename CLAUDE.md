# Claude Code: Smart Zigbee Knob (panoramica del progetto)

Manopola Zigbee a batteria ricaricabile: **ESP32-C6-MINI-1-N4** su scheda propria rotonda Ø60 mm,
LiPo 1S con caricatore MCP73831, encoder Bourns PEC11R, LIS3DH per il risveglio dal letargo,
LED RGB SK6812MINI-E (montaggio inverso, foro luce a ore 12), USB-C per flash e ricarica.
Firmware **ESP-IDF v6.1** (target `esp32c6`), esp-zigbee-lib / esp-zboss-lib **1.6.9**, led_strip 3.x.
Sleepy End Device: light sleep dopo 1,5 s, letargo (deep sleep) dopo 10 min. Un solo comando: ruota e premi,
4 preset con i gesti. Si integra con Zigbee2MQTT e ZHA, comanda le luci via binding.

## Tre deliverable, tre cartelle, ciascuna con la propria `.claude/`
| Cartella | Contenuto | Sessione Claude Code |
|---|---|---|
| `Firmware/` | progetto ESP-IDF (`main/`, `sdkconfig`, convertitore `zigbee2mqtt/`) | aprire qui per il firmware: agenti esp-idf-*, zigbee-integration-expert; skill esp-idf-6.1-build, firmware-review, zigbee-collaudo; regole firmware, zigbee |
| `PCB/` | progetto KiCad 10: schema, PCB, bom, gerber, 3d, render, scripts, tools | aprire qui per la scheda: agente kicad-hardware-checker; skill pcb-verifica, pcb-export-jlcpcb; regole hardware |
| `Case/` | contenitore, guida ottica e pomello in FreeCAD (STEP/STL, tavole) | aprire qui per il contenitore: skill case-rigenera; regole CAD parametrico |

Trasversali, in inglese (repo pubblica; `README.it.md` e' la copia italiana da tenere allineata): `README.md`
(gesti, LED, energia, ordine JLCPCB, flash, Z2M), `docs/ARCHITECTURE.md` (diagrammi Mermaid), `docs/HARDWARE.md` (schema a blocchi,
pinout, BOM, PCB, contenitore, revisioni), `.claude/rules/stile.md` (italiano, parametrico, documenti sempre
aggiornati, permesso prima di azioni esterne).

## Pinout (deve restare uguale a schema, HARDWARE.md e Kconfig)
ENC_SW IO4, LIS3DH_INT IO5, VBAT_ADC IO6, VBUS_DET IO7, BOOT IO9, USB D-/D+ IO12/IO13,
CHG_DET IO14, UART TX/RX IO16/IO17 (J3), ENC_A IO18, ENC_B IO19, I2C SDA IO20 SCL IO21,
LED_DATA IO22, LED_PWR IO23 (P-MOS attivo basso). Liberi: IO0-3, IO8, IO15.
Se cambia un pin cambiano insieme `Firmware/main/Kconfig.projbuild`, `PCB/genera_schema.py` e `docs/HARDWARE.md`.

## Vincoli fissi (decisi dall'utente)
- Tutti i componenti da un solo fornitore (LCSC/JLCPCB), assemblaggio a un solo lato (Bottom), encoder THT a mano.
- Modelli 3D sempre reali (KiCad, Espressif, LCSC via easyeda2kicad), mai blocchi semplificati.
- Nessuna vite visibile sul lato superiore del contenitore; CAD sempre parametrico con tavole ISO E 2x2.
- Mai `genera_pcb.py place` o `route_net`: cancellano lo sbroglio fatto a mano.
- ESP-IDF resta alla 6.1 e Zigbee alla 1.6.9 senza chiederlo.

## Stato al 2026-11-29 e prossimi passi
- Fatto e verificato: schema + PCB (ERC 0, DRC 0, verifica 0/0) con revisione elettrica (Q3, carica 210 mA, rame
  sotto U2) e revisione del layout (via nel pad termico di U1, cucitura lato antenna, C7/C13 avvicinati);
  riverifica del 29/11: via tolte dai pad SMD di C2, C12, SW6, SW7, R14, R24 (`PCB/scripts/sposta_via_pad.py`), CPL con rotazioni e posizione di J1 corrette per JLCPCB (`PCB/scripts/cpl_jlcpcb.py`, verificata nel visore);
  BOM 29 righe, CPL 49, Gerber zip, STEP; firmware compilato con IDF 6.1 dopo le revisioni; contenitore con
  0 interferenze (torrette 5,5, feritoia USB-C 13x7,5) e 3 tavole PDF/SVG.
- Prossimi passi: ordine a JLCPCB (README, sezione "Ordinare"), stampa di prova dei 4 STL con prova del cavo
  USB-C nella feritoia, test su hardware (flash dalla USB-C, consumi con PPK2 su J4/JP1, sleep, LED a 3,3 V).
- Attenzione: se KiCad era aperto, chiuderlo senza salvare e riaprirlo (regola `min_hole_clearance` 0,19).
- Repo GitHub: MirkoUgoliniDev/SmartZigbeeKnob (una sola repo per le tre parti). `scripts/configure-github-repo.ps1`
  controlla (e con `-Apply` impone) le protezioni del repository: branch main, tag di rilascio, secret scanning,
  Dependabot, CodeQL, Actions. Tag previsti: `fw-v*`, `pcb-v*` (ordine JLCPCB), `case-v*` (stampa).
- Licenze (open source + open hardware, scelte il 28/11): MIT per firmware e script (`LICENSE`), CERN-OHL-P v2 per
  PCB e Case (`LICENSE-HARDWARE`), CC BY 4.0 per docs e render (`LICENSE-DOCS`); terzi in `THIRD_PARTY_NOTICES.md`.
  Ogni nuovo file di terzi (modelli 3D, librerie) va aggiunto alle notices.
- La memoria di Claude di questo progetto sta in `C:\Users\mirko\.claude\projects\C--Lavori-ESP-IDF-SmartZigbeeKnob\memory\`.
