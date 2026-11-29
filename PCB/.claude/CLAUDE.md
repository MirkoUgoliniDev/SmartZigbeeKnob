# Claude Code: PCB Smart Zigbee Knob (KiCad 10)

Scheda rotonda Ø60 mm, 2 strati, per la manopola Zigbee a batteria: ESP32-C6-MINI-1-N4 (antenna che sporge
5,5 mm a destra), LiPo 1S con MCP73831 (210 mA) e Q3 di protezione inversione, encoder PEC11R al centro,
LIS3DH, LED SK6812MINI-E a montaggio inverso con foro luce a ore 12, USB-C a ore 6, J3 UART e J4/JP1 per il PPK2.
Tutto montato dal lato B (assemblaggio JLCPCB a un solo lato), encoder THT a mano.

Il progetto completo sta un livello sopra: `../README.md`, `../docs/HARDWARE.md` (pinout, schema a blocchi,
BOM, revisioni elettrica e layout), `../Firmware/` (pin in `main/Kconfig.projbuild`), `../Case/` (contenitore
che importa `3d/SmartZigbeeKnob_PCB.step`).

## File
- `genera_schema.py` -> `SmartZigbeeKnob.kicad_sch` (UUID deterministici, il PCB resta collegato), ERC 0.
- `SmartZigbeeKnob.kicad_pcb`: sbrogliato a mano e con `scripts/route_one.py`; **mai** `genera_pcb.py place`
  o `route_net` (cancellano lo sbroglio). `genera_pcb.py models` assegna i modelli 3D.
- `scripts/`: `verifica_schema.py` (ERC + coerenza netlist/firmware/PCB), `aggiungi_*.py`, `sposta_comp.py` e `sposta_via_pad.py`
  (modifiche mirate alla scheda sbrogliata), `aggiungi_via_gnd.py`, `sistema_serigrafia.py`, `bom_jlcpcb.py`, `cpl_jlcpcb.py` (CPL con rotazioni e posizione di J1 corrette per JLCPCB),
  `jlc_api.py` (prezzi LCSC).
- `bom/` (BOM 29 righe, CPL 49 righe), `gerber/` (zip 12 file), `3d/` (STEP completo, modelli Espressif e LCSC),
  `render/`, `tools/` (Freerouting 2.1.0, non piu' usato).

## Comandi (da questa cartella)
```powershell
$R = "C:/Program Files/KiCad/10.0/bin/python.exe"
$K = "C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"
& $R scripts/verifica_schema.py
& $K pcb drc --severity-all --format json -o drc.json SmartZigbeeKnob.kicad_pcb; python drc_sum.py drc.json
```
In Git Bash i nomi rete iniziano con `/`: `MSYS_NO_PATHCONV=1` prima di `route_one.py`.

## .claude
- agent `kicad-hardware-checker`; skill `pcb-verifica` (dopo ogni modifica) e `pcb-export-jlcpcb` (file d'ordine);
  rules `hardware` (vincoli pcbnew, fornitore unico, modelli 3D reali, min_hole_clearance 0,19) e `stile`.

## Stato al 2026-11-29
DRC 0 errori (3 avvisi attesi), 0 non connessi, verifica 0/0, revisione elettrica e del layout applicate,
riverifica del 29/11 (via tolte dai pad di C2, C12, SW6, SW7, R14, R24 con `scripts/sposta_via_pad.py`;
pinout LED1 confermato su datasheet e impronta LCSC; CPL corretta con `scripts/cpl_jlcpcb.py` e verificata nel visore JLCPCB), file JLCPCB rigenerati. Se KiCad era aperto: chiuderlo senza salvare e riaprirlo (`min_hole_clearance` 0,19).
Prossimo passo: ordine a JLCPCB (procedura nel README).
