---
name: pcb-verifica
description: Verifica completa di schema e PCB KiCad di questa cartella (ERC, coerenza netlist/PCB, DRC, serigrafia, 3D) senza toccare lo sbroglio. Usare dopo ogni modifica allo schema o al PCB.
---

# Skill: Verifica PCB

Da questa cartella, con `R="C:/Program Files/KiCad/10.0/bin/python.exe"` e
`K="C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"`:

1. Schema: `python genera_schema.py` (se e' cambiato il generatore), poi
   `kicad-cli sch erc --severity-all --format json -o erc.json SmartZigbeeKnob.kicad_sch` (0 violazioni);
   `kicad-cli sch export netlist --format kicadsexpr -o SmartZigbeeKnob.net SmartZigbeeKnob.kicad_sch`.
2. Coerenza: `"$R" scripts/verifica_schema.py` deve dare "ERRORI schema: 0" e "ERRORI PCB: 0".
3. DRC: `"$K" pcb drc --severity-all --format json -o drc.json SmartZigbeeKnob.kicad_pcb` poi
   `python drc_sum.py drc.json`: 0 errori, unconnected 0, nessun `track_dangling`/`via_dangling`.
   Avvisi attesi: 2 `silk_edge_clearance` (U1), 1 `lib_footprint_mismatch` (LED1).
4. Serigrafia: `"$R" scripts/sistema_serigrafia.py` se il DRC segnala `silk_overlap`/`silk_over_copper`.
5. 3D: `"$R" genera_pcb.py models` (mancante solo JP1); render con
   `kicad-cli pcb render --side top|bottom -w 1800 -h 1100 --quality high --zoom 1.1 -o render/pcb_sopra.png ...`.

Mai `genera_pcb.py place` o `route_net`. Prima del DRC controllare che `.kicad_pro` abbia
`min_hole_clearance` 0,19.
