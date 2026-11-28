---
name: case-rigenera
description: Rigenera il contenitore FreeCAD dopo una modifica ai parametri o un nuovo STEP del PCB: modelli STEP/STL, verifica interferenze, tavole quotate PDF/SVG.
---

# Skill: rigenerare il contenitore

Da questa cartella (`Case/`), con `FC="C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe"`:

1. `"$FC" genera_contenitore.py`: ogni pezzo deve stampare `valido=True`; altezza totale attesa 25,3 mm, r_est 38.
   Se un pezzo risulta con piu' solidi, la geometria aggiunta non tocca il resto (es. labbro senza collare).
2. `"$FC" verifica_interferenze.py`: deve chiudere con `interferenze totali: 0`. Usa `../PCB/3d/SmartZigbeeKnob_PCB.step`:
   dopo una modifica al PCB rigenerare prima lo STEP (skill `pcb-export-jlcpcb` in `../PCB`).
3. `"$FC" crea_tavola.py`: stampa `tavole create: 24 quote` (o il numero aggiornato se si aggiungono quote).
4. `"C:/Program Files/FreeCAD 1.1/bin/freecad.exe" "C:/Lavori/ESP-IDF/SmartZigbeeKnob/Case/esporta_tavola.py"`:
   serve l'interfaccia grafica, si chiude da solo; controlla che i 3 PDF abbiano l'ora corrente.
5. Render per il README: `freecad.exe render_viste.py` (5 viste in `render/case_*.png`: montato, sotto, lato USB,
   aperto con PCB, esploso; il PCB viene dallo STEP KiCad senza il pomello segnaposto) poi
   `"C:/Program Files/KiCad/10.0/bin/python.exe" ritaglia_render.py` (ritaglio e 1200x900).
6. Aggiornare `../docs/HARDWARE.md` (sezione contenitore) se cambiano parametri o quote.

Output tracciati: `Contenitore.FCStd`, `Contenitore_con_PCB.FCStd`, `Fondo/Coperchio/GuidaOttica/Pomello.step|.stl`,
`Contenitore_Tavola1_Fondo|2_Coperchio|3_Pomello.pdf|.svg`, `anteprima.png`. Backup `.FCBak` e log vanno cancellati.
