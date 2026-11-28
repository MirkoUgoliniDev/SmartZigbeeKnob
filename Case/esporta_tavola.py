# -*- coding: utf-8 -*-
# Esporta le tavole del contenitore in PDF e SVG (richiede FreeCAD con interfaccia, si chiude da solo).
# Uso: "C:\Program Files\FreeCAD 1.1\bin\freecad.exe" "C:\Lavori\ESP-IDF\SmartZigbeeKnob\Case\esporta_tavola.py"
import os, time
import FreeCAD as App
import FreeCADGui as Gui
import TechDrawGui
from PySide import QtCore

CARTELLA = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(CARTELLA, "Contenitore.FCStd")
LOG = os.path.join(CARTELLA, "esporta_tavola.log")
PAGINE = [("TavolaFondo", "Contenitore_Tavola1_Fondo"), ("TavolaCoperchio", "Contenitore_Tavola2_Coperchio"),
          ("TavolaPomello", "Contenitore_Tavola3_Pomello")]


def attendi(secondi):
    fine = time.time() + secondi
    while time.time() < fine:
        QtCore.QCoreApplication.processEvents()
        time.sleep(0.1)


righe = []
try:
    doc = App.openDocument(FILE)
    doc.recompute()
    attendi(8)
    for nome, base in PAGINE:
        page = doc.getObject(nome)
        if page is None:
            righe.append("pagina mancante: " + nome)
            continue
        Gui.ActiveDocument.setEdit(page.Name) if hasattr(Gui.ActiveDocument, "setEdit") else None
        attendi(3)
        pdf = os.path.join(CARTELLA, base + ".pdf")
        svg = os.path.join(CARTELLA, base + ".svg")
        TechDrawGui.exportPageAsPdf(page, pdf)
        TechDrawGui.exportPageAsSvg(page, svg)
        righe.append("esportato %s (%d byte) e %s" % (os.path.basename(pdf), os.path.getsize(pdf), os.path.basename(svg)))
except Exception as e:  # noqa
    righe.append("ERRORE: %r" % (e,))
open(LOG, "w", encoding="utf-8").write("\n".join(righe) + "\n")
QtCore.QTimer.singleShot(500, lambda: Gui.getMainWindow().close())
