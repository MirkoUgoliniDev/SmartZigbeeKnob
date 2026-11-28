# Claude Code: contenitore Smart Zigbee Knob (FreeCAD 1.1)

Contenitore a disco Ø76 mm per il PCB rotondo Ø60 (parete 2 mm, interno Ø72 per l'antenna che sporge),
altezza 25,3 mm senza pomello. Quattro pezzi stampati in 3D, tutti parametrici dal foglio "Parametri":
*Fondo* (torrette Ø5,5 per le 4 viti M2,5 dal basso, sede batteria 603450, feritoia USB-C 13x7,5),
*Coperchio* (piastra con foro per la boccola dell'encoder, bussole, boss della guida ottica con 2 perni nei fori
H5/H6, labbro di centraggio), *GuidaOttica* Ø3 x 9 e *Pomello* Ø30 x 14 (foro D sull'albero, grano M3).
Nessuna vite visibile sopra: l'utente le vuole solo sul fondo.

Riferimento: origine al centro del PCB, z = 0 faccia superiore del PCB, +X antenna, +Y LED.
Il PCB sta in `../PCB/3d/SmartZigbeeKnob_PCB.step`; il progetto completo in `../README.md` e `../docs/HARDWARE.md`.

## Script (con `"C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe"`, da questa cartella)
1. `genera_contenitore.py` -> `Contenitore.FCStd`, Fondo/Coperchio/GuidaOttica/Pomello `.step` e `.stl`, `anteprima.png`.
   Controlla sempre `valido=True` e un solo solido per pezzo.
2. `verifica_interferenze.py` -> importa lo STEP del PCB, lo allinea, stampa "interferenze totali: 0" e salva
   `Contenitore_con_PCB.FCStd` (controllo visivo). Ignora il pomello segnaposto dello STEP KiCad.
3. `crea_tavola.py` -> 3 pagine TechDraw ISO E 2x2 (frontale, da sinistra, dall'alto, isometria in basso a destra),
   scala 1:1, quote con riferimento `[alias]` al foglio Parametri (24 quote).
4. `esporta_tavola.py` con `freecad.exe` (serve l'interfaccia, si chiude da solo) -> `Contenitore_Tavola1_Fondo`,
   `2_Coperchio`, `3_Pomello` in PDF e SVG.
5. `render_viste.py` (freecad.exe) + `ritaglia_render.py` (Python di KiCad, ha Pillow) -> `render/case_*.png` per il README.
Skill `/case-rigenera` esegue i passi in ordine.

## Regole
- CAD sempre parametrico: ogni dimensione e' un alias del foglio Parametri e le primitive usano espressioni;
  "raccordato" = arrotondato (Part::Fillet parametrico, selezione dei bordi per z e lunghezza).
- Prima di cambiare un parametro geometrico rilanciare la verifica delle interferenze e, se cambia una quota,
  le tavole.
- Dopo un cambio al PCB (nuovo STEP) rilanciare `verifica_interferenze.py`.

## Stato al 2026-11-28
0 interferenze con il PCB aggiornato, 4 pezzi validi, tavole esportate. Non ancora stampato: alla prova con il
cavo USB-C verificare che il guscio del connettore passi nella feritoia (la presa sta 6 mm dentro la parete).
