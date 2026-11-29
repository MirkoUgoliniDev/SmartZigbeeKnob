---
name: pcb-export-jlcpcb
description: Rigenera i file per l'ordine JLCPCB (BOM con codici LCSC, CPL, Gerber zip con drill PTH/NPTH separati, STEP completo) dopo una modifica al PCB verificato.
---

# Skill: Export per JLCPCB

Prerequisito: `/pcb-verifica` passata. Da questa cartella:

1. BOM: `kicad-cli sch export bom --fields "Value,Reference,Footprint,LCSC,MPN" --labels "Comment,Designator,Footprint,LCSC Part #,MPN" --group-by "Value,Footprint,LCSC" --exclude-dnp -o bom/SmartZigbeeKnob_BOM_JLCPCB.csv SmartZigbeeKnob.kicad_sch`,
   poi `python scripts/bom_jlcpcb.py`: toglie JP1 ed **espande gli intervalli** (`C1-C3` → `C1,C2,C3`): senza,
   il traduttore della CPL scarta quei designatori e JLCPCB non monterebbe C1-C3 e Q1-Q3. 29 righe, 49 componenti.
2. CPL: `kicad-cli pcb export pos --format csv --units mm --side both --use-drill-file-origin -o bom/pos_kicad.csv SmartZigbeeKnob.kicad_pcb`,
   poi `python scripts/cpl_jlcpcb.py` (Python di KiCad): scrive `bom/SmartZigbeeKnob_CPL_JLCPCB.csv` con le correzioni per
   JLCPCB (lato B: 180 - rotazione; SOT-23 +180, SOT-23-5/6 +270; J1 spostato di 1,30 mm verso i pad). **Mai** caricare
   le rotazioni di KiCad cosi' come sono: U2, U3, U5, U4, LED1, Q3, J1, J2 verrebbero montati girati. Dopo il caricamento
   controllare nel visore "Component Placements" il pin 1 di ogni componente polarizzato; le correzioni fatte a mano
   nel visore si perdono al ricaricamento. Tutto su lato B tranne SW1 (T). **Controllare che la CPL abbia tante righe
   quanti sono i componenti della BOM** (49): ogni designatore mancante è un pezzo non montato.
3. Gerber: cancellare i vecchi file, poi
   `kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --no-x2 --no-netlist --subtract-soldermask -o gerber/ SmartZigbeeKnob.kicad_pcb`
   e `kicad-cli pcb export drill --format excellon --excellon-units mm --excellon-separate-th -o gerber/ SmartZigbeeKnob.kicad_pcb`;
   zip di 12 file in `gerber/SmartZigbeeKnob_gerber.zip`. Il foro luce del LED deve essere in Edge.Cuts (4 archi).
4. STEP: `kicad-cli pcb export step --subst-models -f -o 3d/SmartZigbeeKnob_PCB.step SmartZigbeeKnob.kicad_pcb`.
5. Prezzi: `scripts/jlc_api.py <codice>`; 10 codici Extended (3 $ una tantum ciascuno).
   Procedura d'ordine nel README (assemblaggio Bottom, Economic; JP1 da chiudere a stagno).
