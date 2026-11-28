"""Modelli 3D semplificati (STEP) per la vista 3D del PCB e per progettare il contenitore.

Uso:  "C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" genera_modelli_3d.py
Genera nella stessa cartella:
  encoder_pec11r_pomello.step  encoder Bourns PEC11R (corpo + albero) con pomello
  tasto_mx_copritasto.step     tasto MX (corpo) con copritasto 1u

Le coordinate sono quelle dell'impronta KiCad (origine sul pad A / pad 1, Y verso l'alto
come vuole KiCad per i modelli: y_modello = -y_impronta), z = 0 sulla faccia superiore del PCB.
Tutte le misure sono nel dizionario P: cambiare li' e rilanciare.
"""
import os
import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))

P = {
    # --- encoder PEC11R (impronta ALPS EC11E: asse a (7,5 ; 2,5) dal pad A)
    "enc_cx": 7.5, "enc_cy": -2.5,
    "enc_body_w": 12.4, "enc_body_d": 13.3, "enc_body_h": 6.5,   # corpo
    "enc_bush_d": 7.0, "enc_bush_h": 5.0,                         # boccola filettata M7
    "enc_shaft_d": 6.0, "enc_shaft_top": 15.0,                    # PEC11R-4215F: albero D 15 mm dal PCB
    "knob_d": 30.0, "knob_h": 12.0, "knob_gap": 1.0,              # pomello (albero 15 mm: pomello 12 mm sopra la boccola)
    "knob_fillet": 2.0,                                           # raccordo del bordo superiore
    # --- tasto MX (impronta Cherry MX: centro a (-2,54 ; 5,08) dal pad 1)
    "mx_cx": -2.54, "mx_cy": -5.08,
    "mx_base_w": 15.6, "mx_base_h": 5.0,     # parte sotto la piastra
    "mx_top_w": 14.0, "mx_top_h": 6.6,       # parte sopra (totale ~11,6 mm dal PCB)
    "cap_bot_w": 18.0, "cap_top_w": 12.5, "cap_h": 7.5, "cap_gap": 0.6,
    # --- ESP32-C6-MINI-1 (pad centrati sull'origine; antenna verso y_impronta negativa)
    "esp_w": 13.2, "esp_y_ant": 11.05, "esp_y_back": 5.65, "esp_pcb_h": 0.8,
    "esp_shield_w": 12.2, "esp_shield_d": 10.8, "esp_h": 2.4,
    # --- USB-C HRO TYPE-C-31-M-12 (non piu' usato: ora GCT USB4105 con modello ufficiale KiCad)
    "usb_w": 8.94, "usb_d": 7.3, "usb_h": 3.26, "usb_front": 4.2,
    # --- LED SK6812MINI e pulsanti TS-1187A
    "led_w": 3.5, "led_h": 1.6,
    "tact_w": 5.1, "tact_h": 1.5, "tact_btn_d": 2.5, "tact_btn_h": 0.6,
    # --- JST-PH S2B-PH-SM4-TB (2 poli, SMD, side entry): pad segnale a y_impronta -2,85, bocca verso +y_impronta
    "jst_w": 7.5, "jst_y0": -3.6, "jst_y1": 4.4, "jst_h": 6.0, "jst_wall": 0.6,
}


def box_centered(w, d, h, cx, cy, z0):
    return Part.makeBox(w, d, h, App.Vector(cx - w / 2, cy - d / 2, z0))


def encoder():
    p = P
    cx, cy = p["enc_cx"], p["enc_cy"]
    body = box_centered(p["enc_body_w"], p["enc_body_d"], p["enc_body_h"], cx, cy, 0)
    bush = Part.makeCylinder(p["enc_bush_d"] / 2, p["enc_bush_h"], App.Vector(cx, cy, p["enc_body_h"]))
    z_bush = p["enc_body_h"] + p["enc_bush_h"]
    shaft = Part.makeCylinder(p["enc_shaft_d"] / 2, p["enc_shaft_top"] - z_bush, App.Vector(cx, cy, z_bush))
    z_knob = z_bush + p["knob_gap"]
    knob = Part.makeCylinder(p["knob_d"] / 2, p["knob_h"], App.Vector(cx, cy, z_knob))
    top_edges = [e for e in knob.Edges if abs(e.BoundBox.ZMin - (z_knob + p["knob_h"])) < 1e-6]
    if top_edges and p["knob_fillet"] > 0:
        knob = knob.makeFillet(p["knob_fillet"], top_edges)
    return body.fuse([bush, shaft, knob]).removeSplitter()


def pomello():
    """Solo il pomello, da affiancare al modello reale dell'encoder (catalogo LCSC)."""
    p = P
    cx, cy = p["enc_cx"], p["enc_cy"]
    z_knob = p["enc_body_h"] + p["enc_bush_h"] + p["knob_gap"]
    knob = Part.makeCylinder(p["knob_d"] / 2, p["knob_h"], App.Vector(cx, cy, z_knob))
    top_edges = [e for e in knob.Edges if abs(e.BoundBox.ZMin - (z_knob + p["knob_h"])) < 1e-6]
    if top_edges and p["knob_fillet"] > 0:
        knob = knob.makeFillet(p["knob_fillet"], top_edges)
    return knob


def tasto_mx():
    p = P
    cx, cy = p["mx_cx"], p["mx_cy"]
    base = box_centered(p["mx_base_w"], p["mx_base_w"], p["mx_base_h"], cx, cy, 0)
    top = box_centered(p["mx_top_w"], p["mx_top_w"], p["mx_top_h"], cx, cy, p["mx_base_h"])
    z_cap = p["mx_base_h"] + p["mx_top_h"] + p["cap_gap"]
    w0, w1 = p["cap_bot_w"] / 2, p["cap_top_w"] / 2
    sq = lambda w, z: Part.makePolygon([App.Vector(cx - w, cy - w, z), App.Vector(cx + w, cy - w, z),
                                        App.Vector(cx + w, cy + w, z), App.Vector(cx - w, cy + w, z),
                                        App.Vector(cx - w, cy - w, z)])
    cap = Part.makeLoft([sq(w0, z_cap), sq(w1, z_cap + p["cap_h"])], True)
    return base.fuse([top, cap]).removeSplitter()


def esp32_mini():
    p = P
    # y modello = -y impronta: antenna (y_impronta negativa) -> y modello positiva
    y0, y1 = -p["esp_y_back"], p["esp_y_ant"]
    pcb = Part.makeBox(p["esp_w"], y1 - y0, p["esp_pcb_h"], App.Vector(-p["esp_w"] / 2, y0, 0))
    shield = box_centered(p["esp_shield_w"], p["esp_shield_d"], p["esp_h"] - p["esp_pcb_h"], 0, 0, p["esp_pcb_h"])
    return pcb.fuse(shield).removeSplitter()


def usb_c():
    p = P
    y_front = -p["usb_front"]          # bocca: y_impronta = +4,2 -> y modello = -4,2
    shell = Part.makeBox(p["usb_w"], p["usb_d"], p["usb_h"], App.Vector(-p["usb_w"] / 2, y_front, 0))
    hole = Part.makeBox(p["usb_w"] - 1.2, 4.0, p["usb_h"] - 1.0, App.Vector(-(p["usb_w"] - 1.2) / 2, y_front - 0.1, 0.5))
    return shell.cut(hole)


def led():
    return box_centered(P["led_w"], P["led_w"], P["led_h"], 0, 0, 0)


def led2020():
    """WS2812C-2020: corpo 2x2x0,9 mm con lente tonda"""
    body = box_centered(2.0, 2.0, 0.9, 0, 0, 0)
    lens = Part.makeCylinder(0.75, 0.25, App.Vector(0, 0, 0.9))
    return body.fuse(lens).removeSplitter()


def tact():
    p = P
    body = box_centered(p["tact_w"], p["tact_w"], p["tact_h"], 0, 0, 0)
    btn = Part.makeCylinder(p["tact_btn_d"] / 2, p["tact_btn_h"], App.Vector(0, 0, p["tact_h"]))
    return body.fuse(btn).removeSplitter()


def jst_ph_smd():
    p = P
    # y modello = -y impronta: bocca (y_impronta +4,4) -> y modello -4,4
    y0, y1 = -p["jst_y1"], -p["jst_y0"]
    body = Part.makeBox(p["jst_w"], y1 - y0, p["jst_h"], App.Vector(-p["jst_w"] / 2, y0, 0))
    w = p["jst_wall"]
    cav = Part.makeBox(p["jst_w"] - 2 * w, (y1 - y0) - 2 * w, p["jst_h"] - w,
                       App.Vector(-p["jst_w"] / 2 + w, y0 - 0.1, w))  # aperta verso la bocca (y0)
    return body.cut(cav)


for name, shape in (("encoder_pec11r_pomello", encoder()), ("pomello", pomello()), ("tasto_mx_copritasto", tasto_mx()),
                    
                     ("tasto_ts1187a", tact())):
    path = os.path.join(HERE, name + ".step")
    shape.exportStep(path)
    bb = shape.BoundBox
    print(f"{name}: {bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f} mm -> {path}")
