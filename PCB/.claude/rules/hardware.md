# Regole hardware (KiCad 10, cartella PCB/)

- **Mai** rilanciare `genera_pcb.py place` o `genera_pcb.py route_net`: cancellano lo sbroglio.
  Lo schema si rigenera con `python genera_schema.py` (UUID deterministici, il PCB resta collegato).
- Modifiche al PCB sbrogliato: script mirati (`scripts/aggiungi_j3.py` per aggiungere, `scripts/sposta_comp.py REF x y rot [prova]`
  per spostare: toglie solo il ramo di pista delle piazzole; `scripts/aggiungi_via_gnd.py` per le via GND), poi
  `scripts/route_one.py <net> x0 y0 L0 x1 y1 [F/B/-] [larghezza]` per le piste (in Git Bash serve `MSYS_NO_PATHCONV=1`
  perche' i nomi rete iniziano con `/`), riempimento zone, DRC con `kicad-cli pcb drc --severity-all`.
- Via GND: `stitch()` salta il rettangolo di U1; il pad termico e la fascia lato antenna vanno cuciti a parte
  (fatto il 2026-11-28, non rifare). Mai via sotto il LIS3DH (U4).
  Obiettivo: 0 errori, 0 non connessi, nessun moncherino. Avvisi attesi: contorno U1 vicino al bordo,
  impronta LED1 diversa dalla libreria (foro luce ridotto: non aggiornare LED1 dalla libreria).
- pcbnew via Python: `fp.GraphicalItems()` si itera con `.iterator()`; `Add()` prima di `Flip`/`SetNetCode`;
  dopo `Remove()` ricaricare la scheda prima di altre letture (proxy SWIG non affidabili).
- `.kicad_pro`: `min_hole_clearance` deve restare **0,19** (KiCad lo riporta a 0,25 quando salva);
  `starved_thermal` = warning.
- Modelli 3D: sempre quelli **reali** (KiCad, Espressif, catalogo LCSC via `easyeda2kicad --3d --lcsc_id Cxxxx`);
  FreeCAD solo per il pomello e i segnaposto. Mai blocchi semplificati per parti a catalogo.
- Tutti i componenti da **un solo fornitore** (LCSC/JLCPCB), codice nella proprietà `LCSC` del simbolo;
  assemblaggio a un solo lato (Bottom), encoder THT a mano. Dopo ogni modifica rigenerare BOM, CPL,
  Gerber zip (drill con `--excellon-separate-th`), STEP e render (`render/`).
- Connettori: J2 con l'imbocco verso il basso (non verso il bordo), J3 con l'imbocco verso il centro.
- CPL JLCPCB: generarla sempre con `scripts/cpl_jlcpcb.py` (rotazioni lato B, librerie SOT-23, origine di J1), mai con le rotazioni di KiCad.
- BOM JLCPCB: passare sempre da `scripts/bom_jlcpcb.py` (espande `C1-C3` in `C1,C2,C3`) e verificare che la CPL
  abbia una riga per ogni componente della BOM: il traduttore scarta i designatori che non trova.
