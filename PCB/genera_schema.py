"""Genera lo schema KiCad 10 della Smart Zigbee Knob (ESP32-C6-MINI-1 + LiPo).

Uso:  python genera_schema.py [cartella_uscita]
I collegamenti sono fatti con etichette di rete posate sulle estremita' dei pin
(niente fili): lo schema resta leggibile e ogni modifica si fa qui, non a mano.
Pinout coerente con Firmware/main/Kconfig.projbuild del firmware.
"""
import sys, uuid, json, pathlib, datetime

KLIB = pathlib.Path(r"C:/Program Files/KiCad/10.0/share/kicad/symbols")
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).parent
PROJ = "SmartZigbeeKnob"

# ---------------- parametri (valori e impronte) ----------------
P = {
    # R_PROG 4,7k = ~210 mA (scelta dell'utente): con 2k (500 mA) l'MCP73831 in SOT-23 lavora in limitazione termica
    "R_CC": "5.1k", "R_PROG": "4.7k", "R_EN": "10k", "R_BOOT": "10k",
    "R_DET_H": "100k", "R_DET_L": "150k",      # 5 V -> 3,0 V per VBUS_DET e CHG_DET (150k e' Basic JLCPCB, 180k no)
    "R_PULL": "100k", "R_DIN": "33",           # pull-up del MOSFET del LED e resistenza serie sul dato
    "R_GATE": "10k", "R_DIV": "1M", "R_I2C": "4.7k", "R_ENC": "1k",
    "C_BULK": "4.7uF", "C_3V3": "10uF", "C_DEC": "100nF", "C_EN": "1uF", "C_DIV": "100nF", "C_ENC": "10nF",
}
FP = {
    "R": "Resistor_SMD:R_0603_1608Metric",
    "C": "Capacitor_SMD:C_0603_1608Metric",
    "C_BIG": "Capacitor_SMD:C_0805_2012Metric",
    "LED_ADDR": "LED_SMD:LED_SK6812MINI-E_3.2x2.8mm_P1.5mm_ReverseMount",   # lato sotto, luce attraverso il foro nel PCB
    "USB": "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
    "BAT": "Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal",
    "SOT23": "Package_TO_SOT_SMD:SOT-23",
    "SOD123": "Diode_SMD:D_SOD-123",
    "ENC": "Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm",
    "KEY": "Button_Switch_Keyboard:SW_Cherry_MX_1.00u_PCB",
    "TACT": "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A",
    "HDR4": "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
    "HDR2": "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
}
POWER_NETS = {"GND", "+3V3", "VBUS", "+BATT"}

# ---------------- S-expression ----------------
def tokenize(s):
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in "()":
            yield c; i += 1
        elif c.isspace():
            i += 1
        elif c == '"':
            j = i + 1; buf = []
            while s[j] != '"':
                if s[j] == "\\":
                    buf.append(s[j:j + 2]); j += 2
                else:
                    buf.append(s[j]); j += 1
            yield '"' + "".join(buf) + '"'; i = j + 1
        else:
            j = i
            while j < n and not s[j].isspace() and s[j] not in "()":
                j += 1
            yield s[i:j]; i = j

def parse(s):
    stack = [[]]
    for t in tokenize(s):
        if t == "(":
            stack.append([])
        elif t == ")":
            x = stack.pop(); stack[-1].append(x)
        else:
            stack[-1].append(t)
    return stack[0][0]

def dump(x, ind=0):
    if not isinstance(x, list):
        return x
    if all(not isinstance(e, list) for e in x):
        return "(" + " ".join(x) + ")"
    head, rest = [], []
    for k, e in enumerate(x):
        if k == 0:
            continue
        (rest if isinstance(e, list) or rest else head).append(e)
    out = "(" + " ".join([x[0]] + head)
    for e in rest:
        out += "\n" + "\t" * (ind + 1) + dump(e, ind + 1)
    return out + "\n" + "\t" * ind + ")"

_libs = {}
def _raw(lib, name):
    if lib not in _libs:
        _libs[lib] = parse((KLIB / f"{lib}.kicad_sym").read_text(encoding="utf-8"))
    for e in _libs[lib]:
        if isinstance(e, list) and e[0] == "symbol" and e[1] == f'"{name}"':
            return e
    raise SystemExit(f"simbolo {lib}:{name} non trovato")

def _rename_units(x, old, new):
    if isinstance(x, list):
        if x and x[0] == "symbol" and len(x) > 1 and x[1].startswith(f'"{old}_'):
            x[1] = '"' + new + x[1][len(old) + 1:]
        for c in x:
            _rename_units(c, old, new)

def libsym(lib, name):
    """Simbolo di libreria pronto per lib_symbols, con 'extends' risolto."""
    e = _raw(lib, name)
    ext = next((c for c in e if isinstance(c, list) and c[0] == "extends"), None)
    if ext:
        parent_name = ext[1].strip('"')
        parent = parse(dump(libsym(lib, parent_name)))  # copia profonda
        child_props = [c for c in e if isinstance(c, list) and c[0] == "property"]
        keep = [c for c in parent if not (isinstance(c, list) and c[0] == "property")]
        e = keep[:2] + child_props + keep[2:]
        _rename_units(e, parent_name, name)
    else:
        e = parse(dump(e))
    e[1] = f'"{lib}:{name}"'
    return e

def pins_of(sym):
    res = {}
    def walk(x):
        if isinstance(x, list):
            if x and x[0] == "pin":
                at = next(c for c in x if isinstance(c, list) and c[0] == "at")
                nm = next(c for c in x if isinstance(c, list) and c[0] == "name")[1].strip('"')
                no = next(c for c in x if isinstance(c, list) and c[0] == "number")[1].strip('"')
                res[no] = (float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0, nm)
            for c in x:
                walk(c)
    walk(sym)
    return res

def props_of(sym):
    """Posizione di Reference/Value definita nel simbolo di libreria"""
    res = {}
    for c in sym:
        if isinstance(c, list) and c[0] == "property" and c[1] in ('"Reference"', '"Value"'):
            at = next(a for a in c if isinstance(a, list) and a[0] == "at")
            eff = next((a for a in c if isinstance(a, list) and a[0] == "effects"), [])
            jus = next((a for a in eff if isinstance(a, list) and a[0] == "justify"), None)
            res[c[1].strip('"')] = (float(at[1]), float(at[2]), " ".join(jus[1:]) if jus else None)
    return res

def fx(size=1.27, hide=False, justify=None, bold=False):
    return (f"(effects (font (size {size} {size}){' (bold yes)' if bold else ''})"
            + (f" (justify {justify})" if justify else "") + (" (hide yes)" if hide else "") + ")")

# ---------------- costruzione ----------------
NS = uuid.UUID("6f1c3a52-6b1e-4d7a-9a51-5a7e0c1d2b30")  # UUID deterministici: rigenerare non rompe il link col PCB
ROOT = str(uuid.uuid5(NS, "root"))
_seq = [0]
items, libdefs, pinmaps, propmaps = [], {}, {}, {}
counter = {"pwr": 0, "flg": 0}

def U(key=None):
    if key is None:
        _seq[0] += 1
        key = f"item:{_seq[0]}"
    return str(uuid.uuid5(NS, key))

def ensure(lib_id):
    if lib_id not in libdefs:
        lib, name = lib_id.split(":")
        s = libsym(lib, name)
        libdefs[lib_id] = dump(s, 1)
        pinmaps[lib_id] = pins_of(s)
        propmaps[lib_id] = props_of(s)

def by_name(lib_id):
    ensure(lib_id)
    return {v[3]: k for k, v in pinmaps[lib_id].items()}

def snap(v):
    return round(round(v / 2.54) * 2.54, 2)

# Codici LCSC (JLCPCB Basic) delle passive, per valore. Verificati il 2026-11-27 con l'API parti JLCPCB.
LCSC_PASSIVE = {
    ("Device:R", "10k"): "C25804", ("Device:R", "1k"): "C21190", ("Device:R", "4.7k"): "C23162",
    ("Device:R", "100k"): "C25803", ("Device:R", "5.1k"): "C23186", ("Device:R", "2k"): "C22975", ("Device:R", "3.3k"): "C22978", ("Device:R", "82k"): "C23254",
    ("Device:R", "1M"): "C22935", ("Device:R", "150k"): "C22807", ("Device:R", "33"): "C23140",
    ("Device:C", "100nF"): "C14663", ("Device:C", "1uF"): "C15849", ("Device:C", "10uF"): "C15850",
    ("Device:C", "4.7uF"): "C1779", ("Device:C", "10nF"): "C57112",
}

def place(lib_id, ref, value, x, y, nets=None, fp="", mpn="", lcsc="", dnp=False, above=None, rot=0, hide_val=False):
    ensure(lib_id)
    power = ref.startswith("#")
    if not power:
        x, y = snap(x), snap(y)
    pins = pinmaps[lib_id]
    pin_txt = " ".join(f'(pin "{p}" (uuid "{U(f"pin:{ref}:{p}")}"))' for p in pins)
    if power and not ref.startswith("#FLG"):
        hide_val = False
    two_pin_vertical = len(pins) == 2 and all(p[2] in (90, 270) for p in pins.values())
    if above is not None:
        rx, ry, vx, vy, j = x, y - above - 1.9, x, y - above, None
    elif two_pin_vertical:
        rx, ry, vx, vy, j = x + 2.54, y - 1.27, x + 2.54, y + 1.27, "left"
    else:
        pr, pv = propmaps[lib_id]["Reference"], propmaps[lib_id]["Value"]
        rx, ry, vx, vy, j = x + pr[0], y - pr[1], x + pv[0], y - pv[1], pv[2]
    extra = f'\n  (property "MPN" "{mpn}" (at {x} {y} 0) {fx(hide=True)})' if mpn else ""
    lcsc = lcsc or LCSC_PASSIVE.get((lib_id, value), "")
    if lcsc:
        extra += f'\n  (property "LCSC" "{lcsc}" (at {x} {y} 0) {fx(hide=True)})'
    items.append(f'''(symbol (lib_id "{lib_id}") (at {x} {y} {rot}) (unit 1) (exclude_from_sim no) (in_bom {"no" if power else "yes"}) (on_board {"no" if power else "yes"}) (dnp {"yes" if dnp else "no"}) (uuid "{U(f"sym:{ref}")}")
  (property "Reference" "{ref}" (at {rx} {ry:.2f} 0) {fx(hide=power, justify=j)})
  (property "Value" "{value}" (at {vx} {vy:.2f} 0) {fx(hide=hide_val, justify=j)})
  (property "Footprint" "{fp}" (at {x} {y} 0) {fx(hide=True)})
  (property "Datasheet" "" (at {x} {y} 0) {fx(hide=True)}){extra}
  {pin_txt}
  (instances (project "{PROJ}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))''')
    for pno, net in (nets or {}).items():
        px, py, ang, _ = pins[pno]
        ex, ey = round(x + px, 2), round(y - py, 2)
        if net is None:
            items.append(f'(no_connect (at {ex} {ey}) (uuid "{U()}"))')
        elif net in POWER_NETS:
            counter["pwr"] += 1
            # GND sempre verso il basso, alimentazioni verso l'alto
            place(f"power:{net}", f"#PWR{counter['pwr']:03d}", net, ex, ey)
        else:
            rotl = int((ang + 180) % 360)
            just = "left" if rotl in (0, 90) else "right"
            items.append(f'(label "{net}" (at {ex} {ey} {rotl}) {fx(justify=just + " bottom")} (uuid "{U()}"))')

def flag(net, x, y):
    """PWR_FLAG collegato a una rete tramite etichetta/simbolo"""
    counter["flg"] += 1
    # rivolto verso il basso sulle alimentazioni, cosi' non copre il simbolo di rete
    place("power:PWR_FLAG", f"#FLG{counter['flg']:02d}", "PWR_FLAG", snap(x), snap(y), {"1": net},
          rot=0 if net == "GND" else 180, hide_val=True)

def R(ref, val, x, y, n1, n2, **kw):
    place("Device:R", ref, val, x, y, {"1": n1, "2": n2}, fp=FP["R"], **kw)

def C(ref, val, x, y, n1, n2, big=False, **kw):
    place("Device:C", ref, val, x, y, {"1": n1, "2": n2}, fp=FP["C_BIG" if big else "C"], **kw)

def text(t, x, y, size=1.27, bold=False):
    t = t.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    items.append(f'(text "{t}" (exclude_from_sim no) (at {x} {y} 0) {fx(size, justify="left bottom", bold=bold)} (uuid "{U()}"))')

def box(x1, y1, x2, y2):
    items.append(f'(rectangle (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.2) (type dash)) (fill (type none)) (uuid "{U()}"))')

def block(title, x1, y1, x2, y2, note=None):
    box(x1, y1, x2, y2)
    text(title, x1 + 3, y1 + 6, 2.0, True)
    if note:
        n = note.count("\n")
        text(note, x1 + 3, y2 - 2.5 - 2.2 * n, 1.27)

# =====================================================================
# 1) USB-C + protezione ESD
# =====================================================================
block("1 - USB-C (carica + programmazione)", 15, 20, 135, 125,
      "CC1/CC2 5,1k: sink USB 2.0 a 5 V.\nD+/D- vanno diretti all'USB Serial/JTAG del C6 (GPIO13/12).")
usb = by_name("Connector:USB_C_Receptacle_USB2.0_16P")
place("Connector:USB_C_Receptacle_USB2.0_16P", "J1", "USB-C 16P", 45, 70, {
    "A4": "VBUS", "A1": "GND", "SH": "GND",
    "A5": "CC1", "B5": "CC2",
    "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DN", "B7": "USB_DN",
    "A8": None, "B8": None,
}, fp=FP["USB"], mpn="GCT USB4105-GF-A", lcsc="C3020560", above=26)
R("R1", P["R_CC"], 80, 100, "CC1", "GND")
R("R2", P["R_CC"], 92, 100, "CC2", "GND")
place("Power_Protection:USBLC6-2SC6", "U5", "USBLC6-2SC6", 110, 60, {
    "1": "USB_DP", "6": "USB_DP", "3": "USB_DN", "4": "USB_DN", "5": "VBUS", "2": "GND",
}, fp="Package_TO_SOT_SMD:SOT-23-6", mpn="USBLC6-2SC6", lcsc="C7519", above=12)

# =====================================================================
# 2) Caricatore LiPo + batteria + load sharing
# =====================================================================
block("2 - Carica LiPo e power path", 145, 20, 280, 125,
      "MCP73831: 4,2 V, I = 1000/R_PROG (2k = 500 mA; 4,7k = 210 mA per celle piccole).\n"
      "Q1+D1 (AN1149): con USB il sistema e' alimentato da VBUS e la cella si carica da sola;\n"
      "senza USB Q1 conduce e la cella alimenta VSYS. Batteria con PCM di protezione integrato.\n"
      "J4 JST-SH (1 batteria, 2 circuito, 3 GND): JP1 chiuso = uso normale; per misurare aprire JP1 e collegare il PPK2.\n"
      "R18-R21: USB presente (VBUS_DET) e stato carica (STAT basso = in carica, alto = finita) verso l'ESP32.")
place("Battery_Management:MCP73831-2-OT", "U2", "MCP73831-2-OT", 182, 60, {
    "4": "VBUS", "2": "GND", "3": "+BATT", "5": "PROG", "1": "CHG_STAT",
}, fp="Package_TO_SOT_SMD:SOT-23-5", mpn="MCP73831T-2ACI/OT", lcsc="C424093", above=14)
C("C1", P["C_BULK"], 153, 60, "VBUS", "GND", big=True)
R("R3", P["R_PROG"], 160, 95, "PROG", "GND")
R("R18", P["R_DET_H"], 200, 45, "VBUS", "VBUS_DET")
R("R19", P["R_DET_L"], 212, 45, "VBUS_DET", "GND")
R("R20", "82k", 200, 75, "CHG_STAT", "CHG_DET")   # 82k/150k: VOH di STAT (VDD-0,4) resta sopra VIH anche con VBUS 4,5 V
R("R21", P["R_DET_L"], 212, 75, "CHG_DET", "GND")
C("C2", P["C_BULK"], 220, 60, "+BATT", "GND", big=True)
# Protezione contro l'inversione della batteria: P-MOS in serie sul positivo (drain verso la cella,
# source verso il circuito, gate a GND). Polarita' giusta: Vgs = -Vbat, acceso (~50 mOhm); cella al
# contrario: Vgs > 0, spento e body-diode interdetto. Il resto del circuito vede BATT_PROT.
qp = by_name("Transistor_FET:AO3401A")
place("Transistor_FET:AO3401A", "Q3", "AO3401A", 240, 80, {
    qp["G"]: "GND", qp["D"]: "BATT_RAW", qp["S"]: "BATT_PROT",
}, fp=FP["SOT23"], mpn="AO3401A", lcsc="C15127")
place("Connector_Generic:Conn_01x02", "J2", "LiPo 1S", 240, 60, {"1": "BATT_RAW", "2": "GND"},
      fp=FP["BAT"], mpn="JST S2B-PH-SM4-TB(LF)(SN)", lcsc="C295747", above=6)
# Misura del consumo (Nordic PPK2 in modalita' amperometro): J4 in serie alla batteria.
# Uso normale: JP1 chiuso con una goccia di stagno (senza, la batteria non alimenta il circuito).
place("Connector_Generic:Conn_01x03", "J4", "MISURA (PPK2)", 262, 52,
      {"1": "BATT_PROT", "2": "+BATT", "3": "GND"},
      fp="Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal", mpn="JST SM03B-SRSS-TB(LF)(SN)", lcsc="C160403", above=7)
place("Jumper:SolderJumper_2_Open", "JP1", "bypass J4 (da chiudere)", 262, 72, {"1": "BATT_PROT", "2": "+BATT"},
      fp="Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm", above=4)
qp = by_name("Transistor_FET:AO3401A")
place("Transistor_FET:AO3401A", "Q1", "AO3401A", 230, 95, {
    qp["G"]: "VBUS", qp["D"]: "+BATT", qp["S"]: "VSYS",
}, fp=FP["SOT23"], mpn="AO3401A", lcsc="C15127")
R("R5", P["R_GATE"], 205, 105, "VBUS", "GND")
place("Device:D_Schottky", "D1", "B5819W", 255, 95, {"2": "VBUS", "1": "VSYS"},
      fp=FP["SOD123"], mpn="B5819W", lcsc="C8598", above=7)

# =====================================================================
# 3) Regolatore 3,3 V + misura batteria
# =====================================================================
block("3 - Regolatore 3,3 V e misura batteria", 290, 20, 405, 125,
      "RT9080-33GJ5 (Iq 2 uA, 600 mA) stessa piedinatura dello XC6220B331MR.\n"
      "Partitore 1M/1M sempre collegato: ~2 uA; 100 nF per la lettura ADC.")
place("Regulator_Linear:XC6220B331MR", "U3", "RT9080-33GJ5", 330, 55, {
    "1": "VSYS", "3": "VSYS", "2": "GND", "5": "+3V3", "4": None,
}, fp="Package_TO_SOT_SMD:SOT-23-5", mpn="RT9080-33GJ5", lcsc="C841192", above=9)
C("C3", P["C_BULK"], 305, 60, "VSYS", "GND", big=True)
C("C4", P["C_3V3"], 360, 60, "+3V3", "GND", big=True)
R("R6", P["R_DIV"], 320, 95, "+BATT", "VBAT_SENSE")
R("R7", P["R_DIV"], 340, 95, "VBAT_SENSE", "GND")
C("C5", P["C_DIV"], 360, 95, "VBAT_SENSE", "GND")
flag("VSYS", 385, 45)
flag("VBUS", 385, 60)
flag("GND", 385, 95)

# =====================================================================
# 4) ESP32-C6-MINI-1
# =====================================================================
block("4 - ESP32-C6-MINI-1", 145, 135, 280, 280,
      "GPIO 0-7 (dominio LP): push encoder, INT sensore e USB -> risveglio dal letargo. IO0-IO3 liberi.\n"
      "GPIO9 = BOOT con pull-up; GPIO8 libero. IO7 = USB presente (sveglia dal letargo), IO14 = stato carica.\n"
      "Zona antenna: nessun rame su tutti i layer, modulo sul bordo della scheda.")
place("RF_Module:ESP32-C6-MINI-1", "U1", "ESP32-C6-MINI-1-N4", 210, 205, {
    "3": "+3V3", "1": "GND", "8": "EN",
    "12": None, "13": None, "5": None, "6": None,
    "9": "ENC_SW", "10": "MOTION_INT", "15": "VBAT_SENSE", "16": "VBUS_DET",
    "22": None, "23": "BOOT",
    "17": "USB_DN", "18": "USB_DP", "19": "CHG_DET", "20": None,
    "24": "ENC_A", "25": "ENC_B", "26": "I2C_SDA", "27": "I2C_SCL", "28": "LED_DATA", "29": "LED_PWR",
    "30": "UART_RX", "31": "UART_TX",
}, fp="RF_Module:ESP32-C6-MINI-1", mpn="ESP32-C6-MINI-1-N4", lcsc="C5736265", above=33)
C("C6", P["C_3V3"], 160, 160, "+3V3", "GND", big=True)
C("C7", P["C_DEC"], 172, 160, "+3V3", "GND")
R("R8", P["R_EN"], 160, 238, "+3V3", "EN")
C("C8", P["C_EN"], 172, 238, "EN", "GND")
place("Switch:SW_Push", "SW7", "RESET", 165, 258, {"1": "EN", "2": "GND"}, fp=FP["TACT"], mpn="XKB TS-1187A-B-A-B", lcsc="C318884", above=3)
R("R9", P["R_BOOT"], 262, 238, "+3V3", "BOOT")
place("Switch:SW_Push", "SW6", "BOOT", 262, 258, {"1": "BOOT", "2": "GND"}, fp=FP["TACT"], mpn="XKB TS-1187A-B-A-B", lcsc="C318884", above=3)
# Seriale di analisi (log anche durante il letargo, quando la USB nativa e' spenta): JST-SH 3 poli
# come J4, stesso codice LCSC. Pin 1 GND, 2 TX (dal chip), 3 RX (verso il chip). Livelli 3,3 V.
place("Connector_Generic:Conn_01x03", "J3", "UART (GND,TX,RX)", 234, 250,
      {"1": "GND", "2": "UART_TX", "3": "UART_RX"},
      fp="Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal", mpn="JST SM03B-SRSS-TB(LF)(SN)", lcsc="C160403", above=7)

# =====================================================================
# 5) Encoder e pulsanti preset
# =====================================================================
block("5 - Encoder (unico comando: ruota, premi, preset con i gesti)", 290, 135, 405, 202,
      "Encoder PEC11R-4215F (24 scatti/24 impulsi, albero D 15 mm): a riposo A e B aperti (0 uA).\n"
      "RC 1k/10nF anti-rimbalzo; pull-up interni dell'ESP32. Push verso GND (IO4, sveglia dal letargo).")
enc = by_name("Device:RotaryEncoder_Switch")
place("Device:RotaryEncoder_Switch", "SW1", "PEC11R-4215F-S0024", 315, 170, {
    enc["A"]: "ENC_A_RAW", enc["B"]: "ENC_B_RAW", enc["C"]: "GND",
    enc["S1"]: "ENC_SW", enc["S2"]: "GND",
}, fp=FP["ENC"], mpn="Bourns PEC11R-4215F-S0024", lcsc="C143790", above=7)
R("R11", P["R_ENC"], 345, 160, "ENC_A_RAW", "ENC_A")
C("C9", P["C_ENC"], 357, 160, "ENC_A", "GND")
R("R12", P["R_ENC"], 375, 160, "ENC_B_RAW", "ENC_B")
C("C10", P["C_ENC"], 387, 160, "ENC_B", "GND")

# =====================================================================
# 7) LED di stato indirizzabile (stato carica, pairing, preset)
# =====================================================================
block("7 - LED di stato SK6812MINI-E (montaggio inverso)", 290, 206, 405, 252,
      "LED RGB a montaggio inverso sul lato sotto (SK6812MINI-E, LCSC C5149201): emette attraverso un foro nel PCB. 3,3 V, dato da IO22 con 33 ohm.\n"
      "In piu' Q2 gli toglie l'alimentazione da spento (0 uA invece di ~1 mA): IO23 basso = LED acceso.")
R("R22", P["R_PULL"], 305, 228, "+3V3", "LED_PWR")
place("Transistor_FET:AO3401A", "Q2", "AO3401A", 325, 228, {
    qp["G"]: "LED_PWR", qp["S"]: "+3V3", qp["D"]: "LED_VDD",
}, fp=FP["SOT23"], mpn="AO3401A", lcsc="C15127", above=6)
C("C13", "1uF", 345, 228, "LED_VDD", "GND")
R("R24", P["R_DIN"], 362, 228, "LED_DATA", "LED_DIN")
sk = by_name("LED:SK6812MINI-E")
place("LED:SK6812MINI-E", "LED1", "SK6812MINI-E", 387, 228, {
    sk["VDD"]: "LED_VDD", sk["VSS"]: "GND", sk["DIN"]: "LED_DIN", sk["DOUT"]: None,
}, fp=FP["LED_ADDR"], mpn="SK6812MINI-E", lcsc="C5149201", above=7)
flag("LED_VDD", 352, 216)

# =====================================================================
# 6) Sensore di movimento
# =====================================================================
block("6 - Sensore di risveglio", 15, 135, 135, 280,
      "LIS3DH I2C a 0x19 (SDO/SA0 a 3V3 e CS a 3V3 tramite R15), INT1 attivo basso.\n"
      "Rileva il tocco della manopola e sveglia l'ESP32 dal letargo (~3 uA).")
place("Sensor_Motion:LIS3DH", "U4", "LIS3DH", 70, 195, {
    "1": "+3V3", "14": "+3V3", "5": "GND", "8": "LIS_CS_SA0", "7": "LIS_CS_SA0",
    "4": "I2C_SCL", "6": "I2C_SDA", "11": "MOTION_INT", "9": None,
    "13": None, "15": None, "16": None,
}, fp="Package_LGA:LGA-16_3x3mm_P0.5mm_LayoutBorder3x5y", mpn="LIS3DHTR", lcsc="C15134", above=18)
C("C11", P["C_DEC"], 30, 165, "+3V3", "GND")
C("C12", P["C_3V3"], 42, 165, "+3V3", "GND", big=True)
R("R13", P["R_I2C"], 105, 160, "+3V3", "I2C_SDA")
R("R14", P["R_I2C"], 117, 160, "+3V3", "I2C_SCL")
R("R15", "10k", 105, 215, "+3V3", "LIS_CS_SA0")

# ---------------- scrittura ----------------
OUT.mkdir(parents=True, exist_ok=True)
oggi = datetime.date.today().isoformat()
sch = f'''(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{ROOT}") (paper "A3")
(title_block (title "Smart Zigbee Knob") (date "{oggi}") (rev "0.2") (company "DIY") (comment 1 "ESP32-C6-MINI-1 + LiPo 1S, solo manopola (preset con i gesti), LIS3DH, LED SK6812, J4 per PPK2") (comment 2 "Generato da PCB/genera_schema.py - pinout = firmware Firmware/main/Kconfig.projbuild"))
(lib_symbols
{chr(10).join(libdefs.values())}
)
{chr(10).join(items)}
(sheet_instances (path "/" (page "1")))
(embedded_fonts no)
)
'''
(OUT / f"{PROJ}.kicad_sch").write_text(sch, encoding="utf-8")
pro = OUT / f"{PROJ}.kicad_pro"
cfg = json.loads(pro.read_text(encoding="utf-8")) if pro.exists() else {}
cfg.setdefault("meta", {"filename": f"{PROJ}.kicad_pro", "version": 3})
cfg["sheets"] = [[ROOT, "Root"]]
pro.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
print("ok", len(items), "elementi,", len(libdefs), "simboli")
