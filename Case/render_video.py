# -*- coding: utf-8 -*-
# Fotogrammi per il video del contenitore (richiede FreeCAD con interfaccia, si chiude da solo).
# Uso: "C:\Program Files\FreeCAD 1.1\bin\freecad.exe" "C:\Lavori\ESP-IDF\SmartZigbeeKnob\Case\render_video.py"
# Produce in ../docs/linkedin/video/frames_case/:
#   asm_###.png  montaggio: pomello e coperchio scendono sul fondo con il PCB (48 fotogrammi)
#   turn_###.png camera fissa, il POMELLO ruota (120 gradi in senso orario, poi torna indietro), 72 fotogrammi
import os, re, time, math
import FreeCAD as App
import FreeCADGui as Gui
import Part
from FreeCAD import Vector, Rotation, Placement
from PySide import QtCore

CARTELLA = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(CARTELLA, "Contenitore_con_PCB.FCStd")
OUT = os.path.join(CARTELLA, "..", "docs", "linkedin", "video", "frames_case")
LOG = os.path.join(CARTELLA, "render_video.log")
W, H = 1280, 720
N_ASM, N_TURN = 48, 72

PEZZI = {
    "Fondo_raccordato":     ((0.22, 0.23, 0.25), 0),
    "Coperchio_raccordato": ((0.88, 0.88, 0.86), 0),
    "Pomello_raccordato":   ((0.12, 0.12, 0.13), 0),
    "GuidaOttica":          ((0.95, 0.97, 1.00), 40),
}


def attendi(s):
    fine = time.time() + s
    while time.time() < fine:
        QtCore.QCoreApplication.processEvents()
        time.sleep(0.02)


def mostra(nomi):
    for o in doc.Objects:
        vo = getattr(o, "ViewObject", None)
        if vo is not None:
            vo.Visibility = o.Name in nomi


def vista(az, el):
    return Rotation(Vector(0, 0, 1), az).multiply(Rotation(Vector(1, 0, 0), 90 - el))


def inquadra(rot, zoom=0.62):
    v = Gui.ActiveDocument.ActiveView
    v.setCameraType("Perspective")
    v.setCameraOrientation(rot)
    attendi(0.2)
    v.fitAll()
    attendi(0.2)
    cam = re.sub(r"(heightAngle\s+)([-0-9.eE]+)", lambda m: m.group(1) + str(float(m.group(2)) * zoom), v.getCamera())
    v.setCamera(cam)
    attendi(0.2)


def salva(nome):
    Gui.ActiveDocument.ActiveView.saveImage(os.path.join(OUT, nome), W, H, "White")
    attendi(0.05)


def lisci(t):
    """ease in-out"""
    return 0.5 - 0.5 * math.cos(math.pi * t)


righe = []
os.makedirs(OUT, exist_ok=True)
try:
    App.ParamGet("User parameter:BaseApp/Preferences/View").SetInt("AntiAliasing", 4)   # MSAA 8x
    doc = App.openDocument(FILE)
    doc.recompute()
    attendi(5)
    Gui.activateWorkbench("PartWorkbench")
    for nome, (col, tr) in PEZZI.items():
        o = doc.getObject(nome)
        o.ViewObject.ShapeColor = col; o.ViewObject.Transparency = tr
        o.ViewObject.Deviation = 0.05; o.ViewObject.AngularDeflection = 5.0
    src = doc.getObject("Rif_PCB_montato").Shape
    sol = [x for x in src.Solids if not (x.BoundBox.ZMin > 12 and x.BoundBox.XLength > 25)]
    verdi = [x for x in sol if x.BoundBox.ZLength < 2 and x.BoundBox.XLength > 50]
    grigi = [x for x in sol if x not in verdi]
    for nome, parti, col in (("PCB_scheda", verdi, (0.10, 0.40, 0.22)), ("PCB_parti", grigi, (0.80, 0.80, 0.78))):
        o = doc.addObject("Part::Feature", nome); o.Shape = Part.makeCompound(parti)
        o.ViewObject.ShapeColor = col; o.ViewObject.Deviation = 0.1
    doc.recompute()
    doc.getObject("Rif_PCB_montato").ViewObject.Visibility = False
    guscio = ["Fondo_raccordato", "Coperchio_raccordato", "Pomello_raccordato", "GuidaOttica"]
    tutti = guscio + ["PCB_scheda", "PCB_parti"]
    posiz = {n: doc.getObject(n).Placement for n in guscio}
    # segno di indice sul pomello (solo per il video): barretta chiara sulla faccia superiore, lato +Y,
    # sporge 0,8 mm (a 1280 px una sporgenza di 0,1 mm e' un solo pixel e non si vede)
    zt = doc.getObject("Pomello_raccordato").Shape.BoundBox.ZMax
    ind = doc.addObject("Part::Feature", "K_indice")
    ind.Shape = Part.makeBox(1.6, 6.0, 1.0, Vector(-0.8, 5.5, zt - 0.2))
    ind.ViewObject.ShapeColor = (0.92, 0.92, 0.90)
    guscio.append("K_indice"); tutti.append("K_indice"); posiz["K_indice"] = ind.Placement
    cop, gui, pom = (doc.getObject(n) for n in ("Coperchio_raccordato", "GuidaOttica", "Pomello_raccordato"))

    # 1) montaggio: inquadratura fissa, calcolata sulla posa esplosa (cosi' non cambia durante la discesa)
    def esplodi(k):     # k = 1 tutto esploso, 0 montato
        cop.Placement = Placement(Vector(0, 0, 22 * k), Rotation()).multiply(posiz["Coperchio_raccordato"])
        gui.Placement = Placement(Vector(0, 0, 22 * k), Rotation()).multiply(posiz["GuidaOttica"])
        pom.Placement = Placement(Vector(0, 0, 48 * k), Rotation()).multiply(posiz["Pomello_raccordato"])
        ind.Placement = Placement(Vector(0, 0, 48 * k), Rotation()).multiply(posiz["K_indice"])
    mostra(tutti); esplodi(1.0); doc.recompute(); attendi(0.3)
    inquadra(vista(-30, 25), 0.52)
    for i in range(N_ASM):
        t = i / (N_ASM - 1)
        # prima scende il coperchio (0..0.55), poi il pomello (0.45..1)
        kc = 1 - lisci(min(1.0, t / 0.55))
        kp = 1 - lisci(max(0.0, (t - 0.45) / 0.55))
        cop.Placement = Placement(Vector(0, 0, 22 * kc), Rotation()).multiply(posiz["Coperchio_raccordato"])
        gui.Placement = Placement(Vector(0, 0, 22 * kc), Rotation()).multiply(posiz["GuidaOttica"])
        pom.Placement = Placement(Vector(0, 0, 48 * kp), Rotation()).multiply(posiz["Pomello_raccordato"])
        ind.Placement = Placement(Vector(0, 0, 48 * kp), Rotation()).multiply(posiz["K_indice"])
        doc.recompute(); attendi(0.05)
        salva("asm_%03d.png" % i)
    righe.append("montaggio: %d fotogrammi" % N_ASM)

    # 2) camera fissa sul dispositivo montato: ruota solo il pomello (e' una manopola, non un giradischi)
    esplodi(0.0); doc.recompute(); mostra(guscio); attendi(0.3)
    inquadra(vista(-30, 30), 0.45)
    for i in range(N_TURN):
        t = i / (N_TURN - 1)
        if t < 0.45:      ang = 120 * lisci(t / 0.45)                 # avanti di 120 gradi
        elif t < 0.55:    ang = 120                                   # pausa
        else:             ang = 120 - 180 * lisci((t - 0.55) / 0.45)  # indietro di 180 (finisce a -60)
        pom.Placement = Placement(Vector(0, 0, 0), Rotation(Vector(0, 0, 1), -ang)).multiply(posiz["Pomello_raccordato"])
        ind.Placement = Placement(Vector(0, 0, 0), Rotation(Vector(0, 0, 1), -ang)).multiply(posiz["K_indice"])
        doc.recompute(); attendi(0.05)
        salva("turn_%03d.png" % i)
    righe.append("rotazione pomello: %d fotogrammi" % N_TURN)
    for n, p in posiz.items():
        doc.getObject(n).Placement = p
    doc.removeObject("PCB_scheda"); doc.removeObject("PCB_parti"); doc.removeObject("K_indice")
except Exception as e:  # noqa
    righe.append("ERRORE: %r" % (e,))
open(LOG, "w", encoding="utf-8").write("\n".join(righe) + "\n")
QtCore.QTimer.singleShot(500, lambda: Gui.getMainWindow().close())
