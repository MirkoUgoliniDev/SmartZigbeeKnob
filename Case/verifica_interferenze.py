# Verifica interferenze fra il contenitore e il PCB montato (STEP esportato da KiCad).
# Importa PCB/3d/SmartZigbeeKnob_PCB.step, lo allinea al riferimento del contenitore
# (centro PCB, z=0 faccia superiore) e calcola il volume in comune con Fondo e Coperchio.
# Uso: "C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" verifica_interferenze.py
import os, math
import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
PCB_STEP = os.path.join(HERE, "..", "PCB", "3d", "SmartZigbeeKnob_PCB.step")
D_PCB, SP_PCB = 60.0, 1.6

doc = App.openDocument(os.path.join(HERE, "Contenitore.FCStd"))
asm = Part.read(PCB_STEP)
solids = asm.Solids
print(f"PCB STEP: {len(solids)} solidi, bbox {asm.BoundBox}")

# la scheda e' il solido con ingombro ~60 x 60 x 1,6
board = max(solids, key=lambda s: s.BoundBox.XLength * s.BoundBox.YLength if abs(s.BoundBox.ZLength - SP_PCB) < 0.3 else 0)
bb = board.BoundBox
print(f"scheda: {bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.2f}, centro ({bb.Center.x:.2f}, {bb.Center.y:.2f}), z {bb.ZMin:.2f}..{bb.ZMax:.2f}")
# allineamento: centro scheda -> origine, faccia superiore -> z = 0 (KiCad esporta Z verso il lato sopra)
off = App.Vector(-bb.Center.x, -bb.Center.y, -bb.ZMax)
asm.translate(off)
# controllo orientamento: l'antenna (modulo) deve sporgere verso +X
print(f"dopo allineamento: x {asm.BoundBox.XMin:.1f}..{asm.BoundBox.XMax:.1f}  y {asm.BoundBox.YMin:.1f}..{asm.BoundBox.YMax:.1f}  z {asm.BoundBox.ZMin:.1f}..{asm.BoundBox.ZMax:.1f}")

pezzi = {n: doc.getObject(n) for n in ("Fondo_raccordato", "Coperchio_raccordato", "GuidaOttica", "Pomello_raccordato")}
tot = 0
for nome, obj in pezzi.items():
    if obj is None:
        continue
    sh = obj.Shape
    print(f"\n== {nome}")
    for i, s in enumerate(asm.Solids):
        if s.BoundBox.ZMin > 12 and s.BoundBox.XLength > 25:
            continue   # pomello segnaposto (3d/pomello.step) dello STEP KiCad: non e' hardware
        c = s.common(sh)
        if c.Volume > 0.01:
            b = s.BoundBox
            b2 = c.BoundBox
            tot += 1
            print(f"  solido {i}: interferenza {c.Volume:.1f} mm3 in x {b2.XMin:.1f}..{b2.XMax:.1f} y {b2.YMin:.1f}..{b2.YMax:.1f} "
                  f"z {b2.ZMin:.1f}..{b2.ZMax:.1f}   (pezzo: {b.XLength:.1f}x{b.YLength:.1f}x{b.ZLength:.1f} a ({b.Center.x:.1f},{b.Center.y:.1f},{b.Center.z:.1f}))")
print("\ninterferenze totali:", tot)

# salva una copia con il PCB importato, per il controllo visivo in FreeCAD
imp = doc.addObject("Part::Feature", "Rif_PCB_montato")
imp.Shape = asm
doc.recompute()
doc.saveAs(os.path.join(HERE, "Contenitore_con_PCB.FCStd"))
print("salvato Contenitore_con_PCB.FCStd")
