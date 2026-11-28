"""Genera il PCB della Smart Zigbee Knob a partire dalla netlist dello schema.

Si esegue con il Python di KiCad 10:
  "C:/Program Files/KiCad/10.0/bin/python.exe" genera_pcb.py place   -> piazzamento, contorno, piani GND
  "C:/Program Files/KiCad/10.0/bin/python.exe" genera_pcb.py route   -> sbroglio con Freerouting + riempimento piani

Prima: python genera_schema.py e kicad-cli sch export netlist (vedi README_PCB.md).
Coordinate in mm, origine nell'angolo in alto a sinistra della scheda, y verso il basso.
"""
import sys, json, pathlib, subprocess
import pcbnew

HERE = pathlib.Path(__file__).parent
PROJ = "SmartZigbeeKnob"
PCB = HERE / f"{PROJ}.kicad_pcb"
NET = HERE / f"{PROJ}.net"
FPDIR = pathlib.Path(r"C:/Program Files/KiCad/10.0/share/kicad/footprints")
FREEROUTING = HERE.parent / "tools" / "freerouting-2.1.0.jar"  # ultima versione per Java 21

# ---------------- parametri scheda ----------------
D_BOARD = 60.0             # scheda rotonda (mm)
W = H = D_BOARD
RB = D_BOARD / 2           # raggio
CX, CY = RB, RB            # centro (asse della manopola)
OX, OY = 100.0, 80.0       # posizione della scheda nel foglio
HOLE_FP = "MountingHole:MountingHole_2.7mm_M2.5"
R_HOLES = 25.5            # 4 fori M2,5 sulle diagonali
HOLES = [(CX + dx * R_HOLES / 2 ** 0.5, CY + dy * R_HOLES / 2 ** 0.5) for dx, dy in ((1, -1), (-1, -1), (-1, 1), (1, 1))]
# H5/H6: fori non metallizzati 2,5 mm simmetrici al LED per il supporto stampato della guida ottica
# (posizione libera trovata da scripts/aggiungi_fori_led.py: interasse 11 mm)
LED_FIX_FP = "MountingHole:MountingHole_2.5mm"
LED_FIX_HOLES = [(CX - 5.5, 4.45), (CX + 5.5, 4.45)]

# Classi di rete (larghezze piste in mm)
NETCLASSES = {
    "Default": {"track": 0.2, "clearance": 0.15, "via": 0.6, "drill": 0.3},
    "Power":   {"track": 0.3, "clearance": 0.15, "via": 0.6, "drill": 0.3,
                "nets": ["VBUS", "/VSYS", "+BATT", "+3V3", "GND"]},
}

# ---------------- piazzamento ----------------
# ref: (x, y, rotazione, lato)   lato "F" = sopra (manopola, tasti), "B" = sotto (elettronica)
ENC_OFF = (-7.5, -2.5)   # pad A dell'encoder rispetto all'asse

PLACE = {
    # --- lato sopra: manopola al centro, LED in alto
    "SW1": (CX + ENC_OFF[0], CY + ENC_OFF[1], 0, "F"),
    "LED1": (CX, 4.2, 0, "B"),   # lato sotto, montaggio inverso: la luce esce dal foro nel PCB verso la guida ottica
    # --- modulo sul bordo destro, antenna oltre il bordo (orientamento automatico)
    "U1": (59.0 - 5.6, CY, None, "B"),
    # --- USB-C sul bordo inferiore + protezione
    "J1": (CX, 60.0 - 4.2, 180, "B"),   # sul lato B l'impronta risulta specchiata in Y
    "U5": (CX, 47.5, 0, "B"),
    "R1": (25.0, 46.0, 90, "B"),
    "R2": (35.0, 46.0, 90, "B"),
    # --- batteria, misura consumo (J4/JP1), caricatore e power path (quadrante in basso a sinistra)
    "J2": (8.5, 31.5, 180, "B"),   # JST-PH SMD, imbocco verso il basso, lontano da J4
    "J4": (7.0, 23.0, 90, "B"),   # JST-SH: imbocco verso il bordo
    "JP1": (13.0, 19.0, 0, "B"),
    "U2": (18.0, 41.0, 0, "B"),
    "C1": (14.0, 41.0, 90, "B"),
    "C2": (22.0, 41.0, 90, "B"),
    "R3": (14.0, 37.0, 90, "B"),
    "Q1": (18.0, 37.0, 0, "B"),
    "D1": (22.0, 36.5, 90, "B"),
    "R5": (18.0, 45.0, 0, "B"),
    # --- regolatore (in alto a sinistra)
    "U3": (22.0, 13.0, 0, "B"),
    "C3": (18.0, 13.0, 90, "B"),
    "C4": (26.0, 13.0, 90, "B"),
    # --- LED: interruttore e resistenza sul dato (sotto, accanto al LED)
    "Q2": (36.0, 9.0, 0, "B"),
    "R22": (40.0, 9.0, 90, "B"),
    "C13": (31.5, 9.0, 270, "B"),   # spostato vicino a LED1 pin 3 (revisione layout)
    "R24": (38.0, 13.0, 0, "B"),
    # --- rilevamento USB/carica e misura batteria (in basso a destra)
    "R18": (38.0, 40.0, 90, "B"),
    "R19": (38.0, 43.5, 90, "B"),
    "R20": (41.0, 40.0, 90, "B"),
    "R21": (41.0, 43.5, 90, "B"),
    "R6": (45.0, 40.0, 90, "B"),
    "R7": (47.5, 40.0, 90, "B"),
    "C5": (50.0, 40.0, 90, "B"),
    # --- contorno del modulo
    "C6": (45.0, 24.0, 90, "B"),
    "C7": (55.8, 38.6, 270, "B"),   # spostato a 1,9 mm dal pin 3V3 di U1 (revisione layout)
    "R8": (45.0, 32.0, 90, "B"),
    "C8": (45.0, 35.5, 90, "B"),
    "J3": (44.0, 18.5, 90, "B"),   # JST-SH UART di analisi (GND, TX, RX): imbocco verso il centro, lontano dalla torretta di H1 (posto trovato da scripts/aggiungi_j3.py)
    # --- BOOT e RESET vicino al bordo inferiore, R9 pull-up di BOOT
    "SW6": (20.0, 52.0, 0, "B"),
    "SW7": (40.0, 52.0, 0, "B"),
    "R9": (21.5, 47.5, 0, "B"),
    # --- sensore di movimento sotto la manopola (zona libera tra i pin dell'encoder)
    "U4": (CX, CY, 0, "B"),
    "C11": (26.5, CY, 90, "B"),
    "C12": (33.5, CY, 90, "B"),
    "R13": (27.5, 27.0, 0, "B"),
    "R14": (32.5, 27.0, 0, "B"),
    "R15": (CX, 33.0, 0, "B"),
    # --- RC encoder (a sinistra dei pin A/B)
    "R11": (17.0, 26.0, 90, "B"),
    "C9": (19.5, 26.0, 90, "B"),
    "R12": (17.0, 33.0, 90, "B"),
    "C10": (19.5, 33.0, 90, "B"),
}

mm = pcbnew.FromMM
def V(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))

# ---------------- netlist ----------------
def parse(s):
    out, stack, i, n = None, [[]], 0, len(s)
    while i < n:
        c = s[i]
        if c == "(":
            stack.append([]); i += 1
        elif c == ")":
            x = stack.pop(); stack[-1].append(x); i += 1
        elif c.isspace():
            i += 1
        elif c == '"':
            j = i + 1; buf = []
            while s[j] != '"':
                if s[j] == "\\":
                    buf.append(s[j + 1]); j += 2
                else:
                    buf.append(s[j]); j += 1
            stack[-1].append("".join(buf)); i = j + 1
        else:
            j = i
            while j < n and not s[j].isspace() and s[j] not in "()":
                j += 1
            stack[-1].append(s[i:j]); i = j
    return stack[0][0]

def field(x, key):
    for c in x:
        if isinstance(c, list) and c and c[0] == key:
            return c[1] if len(c) > 1 else None
    return None

def read_netlist():
    t = parse(NET.read_text(encoding="utf-8"))
    comps, nets = {}, {}
    for sec in t:
        if not isinstance(sec, list):
            continue
        if sec[0] == "components":
            for c in sec[1:]:
                comps[field(c, "ref")] = {"value": field(c, "value"), "fp": field(c, "footprint"),
                                          "uuid": field(c, "tstamps")}
        if sec[0] == "nets":
            for n in sec[1:]:
                name = field(n, "name")
                for nd in n:
                    if isinstance(nd, list) and nd[0] == "node":
                        nets.setdefault(name, []).append((field(nd, "ref"), field(nd, "pin")))
    return comps, nets

# ---------------- progetto: classi di rete e regole ----------------
def write_project_rules():
    pro = HERE / f"{PROJ}.kicad_pro"
    cfg = json.loads(pro.read_text(encoding="utf-8")) if pro.exists() else {}
    classes, patterns = [], []
    for name, nc in NETCLASSES.items():
        classes.append({
            "name": name, "clearance": nc["clearance"], "track_width": nc["track"],
            "via_diameter": nc["via"], "via_drill": nc["drill"],
            "microvia_diameter": 0.3, "microvia_drill": 0.1,
            "diff_pair_width": 0.2, "diff_pair_gap": 0.15, "diff_pair_via_gap": 0.25,
            "wire_width": 6, "bus_width": 12, "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)",
            "schematic_color": "rgba(0, 0, 0, 0.000)", "priority": 2147483647 if name == "Default" else 0,
        })
        for net in nc.get("nets", []):
            patterns.append({"netclass": name, "pattern": net})
    cfg["net_settings"] = {"classes": classes, "meta": {"version": 4}, "netclass_patterns": patterns}
    # i pad meccanici dello schermo USB-C vicino al bordo non raggiungono le 2 razze termiche: avviso, non errore
    cfg.setdefault("board", {}).setdefault("design_settings", {}).setdefault("rule_severities", {})["starved_thermal"] = "warning"
    ds = cfg.setdefault("board", {}).setdefault("design_settings", {})
    ds["rules"] = {
        "min_clearance": 0.15, "min_track_width": 0.15, "min_via_diameter": 0.5,
        "min_via_annular_width": 0.1, "min_through_hole_diameter": 0.3, "min_hole_to_hole": 0.25,
        "min_copper_edge_clearance": 0.3, "min_hole_clearance": 0.19, "min_silk_clearance": 0.0,
        "min_text_height": 0.8, "min_text_thickness": 0.08, "solder_mask_to_copper_clearance": 0.0,
    }
    pro.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

# ---------------- costruzione ----------------
def load_fp(fpid):
    lib, name = fpid.split(":")
    fp = pcbnew.FootprintLoad(str(FPDIR / f"{lib}.pretty"), name)
    if fp is None:
        raise SystemExit(f"impronta {fpid} non trovata")
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp

LED_HOLE = (3.0, 2.6, 0.3)   # foro luce del LED a montaggio inverso: L x H x raggio angoli (mm)

def fix_led_cutout(fp):
    """Toglie il foro dell'impronta SK6812MINI-E (3,5x3,1: troppo vicino ai pad per la regola
    rame-bordo 0,3 mm). Il foro ridotto (LED_HOLE) viene disegnato sulla scheda da add_led_hole."""
    gi = fp.GraphicalItems()          # DRAWINGS (deque SWIG): non iterabile direttamente in KiCad 10
    items = list(gi.iterator())
    for x in items:
        if x.GetLayer() == pcbnew.Edge_Cuts:
            fp.Remove(x)

def add_led_hole(board, cx, cy):
    """Foro luce rettangolare con angoli raccordati, centrato in (cx, cy) mm scheda, su Edge.Cuts."""
    w, h, r = LED_HOLE
    def seg(a, b):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(a); s.SetEnd(b); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)
    def arc(center, start, angle):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
        s.SetCenter(center); s.SetStart(start); s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    seg(V(x0 + r, y0), V(x1 - r, y0)); seg(V(x1, y0 + r), V(x1, y1 - r))
    seg(V(x1 - r, y1), V(x0 + r, y1)); seg(V(x0, y1 - r), V(x0, y0 + r))
    arc(V(x1 - r, y0 + r), V(x1 - r, y0), 90)
    arc(V(x1 - r, y1 - r), V(x1, y1 - r), 90)
    arc(V(x0 + r, y1 - r), V(x0 + r, y1), 90)
    arc(V(x0 + r, y0 + r), V(x0, y0 + r), 90)

def keepout_dx(fp):
    """quanto la zona di rispetto dell'antenna sta a destra del centro del modulo"""
    zs = list(fp.Zones())
    if not zs:
        return 0
    c = zs[0].GetBoundingBox().GetCenter()
    return c.x - fp.GetPosition().x

def add_outline(board):
    c = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_CIRCLE)
    c.SetCenter(V(CX, CY)); c.SetEnd(V(CX + RB, CY))
    c.SetLayer(pcbnew.Edge_Cuts); c.SetWidth(mm(0.1))
    board.Add(c)

def add_gnd_zone(board, layer, net):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(net)
    z.SetLocalClearance(mm(0.25)); z.SetMinThickness(mm(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
    z.SetThermalReliefGap(mm(0.3)); z.SetThermalReliefSpokeWidth(mm(0.4))
    poly = z.Outline(); poly.NewOutline()
    for x, y in [(0, 0), (W, 0), (W, H), (0, H)]:
        p = V(x, y); poly.Append(p.x, p.y)
    z.SetZoneName(f"GND_{pcbnew.LayerName(layer)}")
    board.Add(z)

def text(board, t, x, y, layer, size=1.0, mirror=False):
    s = pcbnew.PCB_TEXT(board)
    s.SetText(t); s.SetPosition(V(x, y)); s.SetLayer(layer)
    s.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); s.SetTextThickness(mm(size * 0.15))
    s.SetMirrored(mirror)
    board.Add(s)

def place():
    comps, nets = read_netlist()
    write_project_rules()
    board = pcbnew.NewBoard(str(PCB))
    board.SetCopperLayerCount(2)
    # regole anche nella scheda (KiCad le risincronizza nel .kicad_pro quando apre il progetto)
    ds = board.GetDesignSettings()
    ds.m_HoleClearance = mm(0.19)       # land pattern GCT USB4105: 0,194 mm tra pad e fori
    ds.m_CopperEdgeClearance = mm(0.3)
    ds.m_MinClearance = mm(0.15)

    netitems = {}
    for name in nets:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netitems[name] = ni
    pad_net = {(r, p): n for n, nodes in nets.items() for r, p in nodes}

    missing = [r for r in comps if r not in PLACE]
    if missing:
        raise SystemExit(f"manca il piazzamento di: {missing}")

    for ref, c in comps.items():
        fp = load_fp(c["fp"])
        if "ReverseMount" in c["fp"]:
            fix_led_cutout(fp)
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        fp.SetPath(pcbnew.KIID_PATH("/" + c["uuid"]))
        x, y, rot, side = PLACE[ref]
        board.Add(fp)
        fp.SetPosition(V(x, y))
        if side == "B":
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        if rot is None:  # orienta l'antenna verso +x
            best = max((0, 90, 180, 270), key=lambda a: (fp.SetOrientationDegrees(a), keepout_dx(fp))[1])
            fp.SetOrientationDegrees(best)
        else:
            fp.SetOrientationDegrees(rot)
        for pad in fp.Pads():
            n = pad_net.get((ref, pad.GetNumber()))
            if n:
                pad.SetNet(netitems[n])

    for i, (x, y) in enumerate(HOLES):
        h = load_fp(HOLE_FP)
        h.SetReference(f"H{i + 1}"); h.SetValue("M2.5")
        h.Reference().SetVisible(False)
        board.Add(h); h.SetPosition(V(x, y))
    for i, (x, y) in enumerate(LED_FIX_HOLES):
        h = load_fp(LED_FIX_FP)
        h.SetReference(f"H{len(HOLES) + i + 1}"); h.SetValue("guida ottica")
        h.Reference().SetVisible(False)
        board.Add(h); h.SetPosition(V(x, y))

    set_models(board)
    add_outline(board)
    add_led_hole(board, *PLACE["LED1"][:2])
    gnd = netitems["GND"]
    add_gnd_zone(board, pcbnew.F_Cu, gnd)
    add_gnd_zone(board, pcbnew.B_Cu, gnd)

    text(board, "Smart Zigbee Knob v0.2", CX, 51.5, pcbnew.F_SilkS, 1.0)   # lato sopra, a ore 6 (sotto non c'e' spazio)
    # riferimento per la guida ottica (strato commenti: non va in produzione, si vede in KiCad)
    lp = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_CIRCLE)
    lp.SetCenter(V(*PLACE["LED1"][:2])); lp.SetEnd(V(PLACE["LED1"][0] + 1.5, PLACE["LED1"][1]))
    lp.SetLayer(pcbnew.Cmts_User); lp.SetWidth(mm(0.1)); board.Add(lp)
    text(board, "guida ottica Ø3", CX + 8.5, PLACE["LED1"][1], pcbnew.Cmts_User, 0.8)
    text(board, "LiPo", 13.5, 31.0, pcbnew.B_SilkS, 1.0, mirror=True)
    text(board, "PPK2", 7.0, 18.4, pcbnew.B_SilkS, 0.8, mirror=True)

    board.Save(str(PCB))
    print(f"piazzati {len(comps)} componenti + {len(HOLES)} fori -> {PCB.name}")

def strip_outlines(path):
    """Toglie i contorni grafici dei componenti dal DSN: allo sbroglio non servono
    (e mandavano in crash la build nativa di Freerouting 2.5.0)."""
    t = path.read_text(encoding="utf-8")
    out, i, n, removed = [], 0, len(t), 0
    while i < n:
        if t.startswith("(outline", i):
            depth = 0
            while True:
                if t[i] == "(":
                    depth += 1
                elif t[i] == ")":
                    depth -= 1
                    if depth == 0:
                        i += 1
                        break
                i += 1
            removed += 1
            continue
        out.append(t[i]); i += 1
    path.write_text("".join(out), encoding="utf-8")
    print(f"DSN: tolti {removed} contorni grafici")

TIMEOUT = sys.argv[3] if len(sys.argv) > 3 and ":" in sys.argv[3] else "00:06:00"

def route(passes=int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 40):
    board = pcbnew.LoadBoard(str(PCB))
    dsn, ses = HERE / f"{PROJ}.dsn", HERE / f"{PROJ}.ses"
    # i piani GND vengono tolti solo per l'export: cosi' Freerouting traccia anche la massa
    for z in list(board.Zones()):
        if not z.GetIsRuleArea():
            board.Remove(z)
    if not pcbnew.ExportSpecctraDSN(board, str(dsn)):
        raise SystemExit("export DSN fallito")
    strip_outlines(dsn)
    # In 2.1.0 "-mp" viene ignorato: si usano le impostazioni lunghe
    cmd = ["java", "-jar", str(FREEROUTING), "-de", str(dsn), "-do", str(ses),
           "--gui.enabled=false", f"--router.max_passes={passes}", f"--router.job_timeout={TIMEOUT}",
           "--router.optimizer.enabled=false"]
    print(" ".join(cmd))
    subprocess.run(cmd, check=True, timeout=1800, cwd=HERE.parent / "tools")
    # l'import va fatto in un processo nuovo: dopo export+Remove il binding SWIG di pcbnew si corrompe
    subprocess.run([sys.executable, __file__, "import"], check=True)

def fix_other_nets(dsn, net):
    """Nel DSN blocca (type fix) piste e via di tutte le reti tranne `net`, che viene tolta
    per essere risbrogliata da zero: Freerouting cosi' non puo' toccare il resto."""
    import re
    lines = dsn.read_text(encoding="utf-8").splitlines()
    out, removed, fixed = [], 0, 0
    for ln in lines:
        st = ln.strip()
        if st.startswith("(wire ") or st.startswith("(via "):
            m = re.search(r'\(net ("?)([^")]+)\)', ln)
            n = m.group(2) if m else ""
            if n == net:
                removed += 1
                continue
            if "(type route)" in ln:
                ln = ln.replace("(type route)", "(type fix)"); fixed += 1
        out.append(ln)
    dsn.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"DSN: rete {net} rimossa ({removed} elementi), {fixed} elementi bloccati")

def route_net():
    """Sbroglia solo una rete (argv[2]) lasciando fisse tutte le altre."""
    net = sys.argv[2]
    if not net.startswith("/") and net not in ("GND", "+3V3", "+BATT", "VBUS"):
        net = "/" + net   # le reti locali di KiCad iniziano con "/" (Git Bash lo mangia)
    board = pcbnew.LoadBoard(str(PCB))
    dsn, ses = HERE / f"{PROJ}.dsn", HERE / f"{PROJ}.ses"
    for z in list(board.Zones()):
        if not z.GetIsRuleArea():
            board.Remove(z)
    if not pcbnew.ExportSpecctraDSN(board, str(dsn)):
        raise SystemExit("export DSN fallito")
    strip_outlines(dsn)
    fix_other_nets(dsn, net)
    cmd = ["java", "-jar", str(FREEROUTING), "-de", str(dsn), "-do", str(ses),
           "--gui.enabled=false", "--router.max_passes=200", "--router.job_timeout=00:03:00",
           "--router.optimizer.enabled=false"]
    subprocess.run(cmd, check=True, timeout=600, cwd=HERE.parent / "tools")
    subprocess.run([sys.executable, __file__, "import"], check=True)

def import_ses():
    """Importa le piste di Freerouting, aggiunge le via di cucitura e riempie i piani"""
    ses = HERE / f"{PROJ}.ses"
    board = pcbnew.LoadBoard(str(PCB))
    if not pcbnew.ImportSpecctraSES(board, str(ses)):
        raise SystemExit("import SES fallito")
    board.Save(str(PCB))
    board = pcbnew.LoadBoard(str(PCB))  # ricarica: dopo l'import il proxy SWIG non e' affidabile
    stitch(board)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(str(PCB))
    print("sbroglio importato e piani riempiti")

def stitch(board, pitch=4.0, via_d=0.6, drill=0.3, clear=0.3):
    """Via di cucitura GND tra i due piani, dove c'e' spazio libero su entrambi i lati"""
    gnd = board.GetNetsByName()["GND"]
    r = mm(via_d / 2 + clear)
    shapes = []
    for t in board.GetTracks():
        # piste di altre reti e tutte le via (anche GND: evita via doppie se si rilancia)
        if t.GetNetCode() != gnd.GetNetCode() or t.Type() == pcbnew.PCB_VIA_T:
            shapes.append(t.GetEffectiveShape(pcbnew.F_Cu) if t.Type() == pcbnew.PCB_VIA_T else t.GetEffectiveShape())
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetCode() != gnd.GetNetCode() or pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
                    if pad.IsOnLayer(layer) or pad.HasHole():
                        shapes.append(pad.GetEffectiveShape(layer))
            elif pad.HasHole():
                shapes.append(pad.GetEffectiveHoleShape())
        # niente via sotto modulo e sensore (pad di massa centrali / LGA)
        if fp.GetReference() in ("U1", "U4"):
            shapes.append(None)  # segnaposto
    keep = [z for z in board.Zones() if z.GetIsRuleArea()]
    bodies = [fp.GetBoundingBox(False) for fp in board.GetFootprints() if fp.GetReference() in ("U1", "U4")]
    added = 0
    y = 2.5
    while y <= H - 2.5:
        x = 2.5
        while x <= W - 2.5:
            p = V(x, y)
            ok = all(b is None or not b.Collide(p, r) for b in shapes)
            ok = ok and not any(bb.Contains(p) for bb in bodies)
            ok = ok and not any(z.Outline().Contains(p) for z in keep)
            ok = ok and all((x - hx) ** 2 + (y - hy) ** 2 > 3.5 ** 2 for hx, hy in HOLES)
            ok = ok and (x - CX) ** 2 + (y - CY) ** 2 < (RB - 1.5) ** 2
            if ok:
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(p); v.SetWidth(mm(via_d)); v.SetDrill(mm(drill)); v.SetNet(gnd)
                board.Add(v)
                shapes.append(v.GetEffectiveShape(pcbnew.F_Cu))
                added += 1
            x += pitch
        y += pitch
    print(f"aggiunte {added} via di cucitura GND")

# Modelli 3D di progetto (generati da 3d/genera_modelli_3d.py con FreeCAD)
MODELS = {
    # encoder: modello reale del catalogo LCSC (easyeda2kicad C143790, albero sull'origine) spostato sul
    # centro dell'impronta ALPS EC11E (7,5 ; -2,5) + il pomello generato da 3d/genera_modelli_3d.py
    # Il modello LCSC ha l'albero sull'origine, le file di pin lungo X (A/B/C a y=-7,5; S1/S2 a y=+7) e
    # il fondo del corpo a z=-5,5: ruotato di -90 gradi e spostato sull'asse dell'impronta (7,5 ; 2,5).
    "SW1": [("${KIPRJMOD}/3d/lcsc/lcsc.3dshapes/SW-TH_5P-L12.5-W13.4-P2.50-LS14.5.step", (7.5, -2.5, 5.5), (0, 0, -90)),
            "${KIPRJMOD}/3d/pomello.step"],
    # modello ufficiale Espressif (github.com/espressif/kicad-libraries); la loro impronta ha l'origine
    # 2,7 mm piu' in basso di quella KiCad, da cui l'offset (-6,55 ; -8,3 + 2,7 ; 0,5)
    "U1": ("${KIPRJMOD}/3d/espressif/ESP32-C6-MINI-1.STEP", (-6.55, -5.6, 0.5)),
    "LED1": "${KIPRJMOD}/3d/lcsc/lcsc.3dshapes/LED-SMD_4P-L3.2-W2.8-LS5.9_SK6812MINI-E.step",   # catalogo LCSC (montaggio inverso)
    # S2B-PH-SM4-TB non ha modello in KiCad: stessa plastica della versione THT S2B-PH-K, riusata
    # con offset (centro x: -1,0; fronte da y_fp 6,25 a 4,4 -> +1,85 in coordinate modello)
    # modello ufficiale del catalogo LCSC (easyeda2kicad), allineato all'impronta KiCad con offset
    "J2": ("${KIPRJMOD}/3d/lcsc/lcsc.3dshapes/CONN-SMD_P2.00_S2B-PH-SM4-TB-LF-SN.step", (1.0, -2.45, 0.0)),
    "SW6": "${KIPRJMOD}/3d/tasto_ts1187a.step",
    "SW7": "${KIPRJMOD}/3d/tasto_ts1187a.step",
}

def set_models(board):
    """Sostituisce i modelli 3D mancanti nella libreria KiCad (encoder, tasti MX) con i nostri"""
    for fp in board.GetFootprints():
        path = MODELS.get(fp.GetReference())
        if not path:
            continue
        fp.Models().clear()
        for item in (path if isinstance(path, list) else [path]):
            offset, rot = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
            if isinstance(item, tuple):
                item, offset, *rest = item
                if rest:
                    rot = rest[0]
            m = pcbnew.FP_3DMODEL()
            m.m_Filename = item
            m.m_Offset = pcbnew.VECTOR3D(*offset)
            m.m_Rotation = pcbnew.VECTOR3D(*rot)
            fp.Models().append(m)

def models():
    board = pcbnew.LoadBoard(str(PCB))
    set_models(board)
    board.Save(str(PCB))
    missing = []
    import os
    k3d = r"C:/Program Files/KiCad/10.0/share/kicad/3dmodels"
    for fp in board.GetFootprints():
        for m in fp.Models():
            f = m.m_Filename.replace("${KICAD10_3DMODEL_DIR}", k3d).replace("${KIPRJMOD}", str(HERE))
            alt = os.path.splitext(f)[0] + ".step"
            if not os.path.exists(f) and not os.path.exists(alt):
                missing.append(f"{fp.GetReference()}: {m.m_Filename}")
        if not len(fp.Models()) and fp.GetReference()[0] not in "H":
            missing.append(f"{fp.GetReference()}: (nessun modello)")
    print("modelli 3D assegnati; mancanti:", missing or "nessuno")

def fill():
    board = pcbnew.LoadBoard(str(PCB))
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(str(PCB))
    print("piani riempiti")

if __name__ == "__main__":
    {"place": place, "route": route, "import": import_ses, "fill": fill, "models": models, "route_net": route_net}[sys.argv[1] if len(sys.argv) > 1 else "place"]()
