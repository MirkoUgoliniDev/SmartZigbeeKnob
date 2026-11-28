"""Verifica di coerenza dello schema (dalla netlist) rispetto al progetto voluto.
Uso: "C:/Program Files/KiCad/10.0/bin/python.exe" scripts/verifica_schema.py  (dalla cartella PCB)"""
import sys, importlib.util, pathlib
HERE = pathlib.Path(__file__).resolve().parent.parent
sys.argv = ['genera_pcb.py', 'none']
spec = importlib.util.spec_from_file_location('g', HERE / 'genera_pcb.py')
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
c, n = g.read_netlist()
print(f"{len(c)} componenti, {len([k for k in n if not k.startswith('unconnected')])} reti")

def P(net): return set(n.get(net, []))
chk = []
def ok(cond, msg): chk.append(("OK  " if cond else "ERR ") + msg)
def has(net, *pins): return all(p in P(net) for p in pins)

ok(has('+3V3', ('U1', '3')) and has('GND', ('U1', '1')), "ESP32: 3V3 e GND")
ok(has('/EN', ('U1', '8'), ('R8', '2'), ('C8', '1'), ('SW7', '1')) and has('+3V3', ('R8', '1')), "EN: pull-up 10k, 1uF, pulsante RESET")
ok(has('/BOOT', ('U1', '23'), ('R9', '2'), ('SW6', '1')) and has('+3V3', ('R9', '1')), "BOOT (IO9): pull-up + pulsante")
ok(has('/USB_DN', ('U1', '17'), ('J1', 'A7'), ('J1', 'B7'), ('U5', '3'), ('U5', '4')), "USB D-: IO12, J1 A7/B7, USBLC6 3/4")
ok(has('/USB_DP', ('U1', '18'), ('J1', 'A6'), ('J1', 'B6'), ('U5', '1'), ('U5', '6')), "USB D+: IO13, J1 A6/B6, USBLC6 1/6")
ok(has('VBUS', ('U5', '5'), ('J1', 'A4'), ('J1', 'B4')) and has('GND', ('U5', '2'), ('J1', 'A1'), ('J1', 'SH')), "USB-C VBUS/GND, USBLC6 VBUS/GND")
ok(has('/CC1', ('J1', 'A5'), ('R1', '1')) and has('/CC2', ('J1', 'B5'), ('R2', '1')) and has('GND', ('R1', '2'), ('R2', '2')), "CC1/CC2 5,1k a GND")
ok(has('VBUS', ('U2', '4')) and has('+BATT', ('U2', '3')) and has('GND', ('U2', '2'), ('R3', '2')) and has('/PROG', ('U2', '5'), ('R3', '1')), "MCP73831: VDD=VBUS, VBAT=+BATT, PROG 2k")
ok(has('/CHG_STAT', ('U2', '1'), ('R20', '1')) and has('/CHG_DET', ('R20', '2'), ('R21', '1'), ('U1', '19')) and has('GND', ('R21', '2')), "STAT -> partitore -> IO14")
ok(has('VBUS', ('R18', '1')) and has('/VBUS_DET', ('R18', '2'), ('R19', '1'), ('U1', '16')) and has('GND', ('R19', '2')), "VBUS -> partitore -> IO7")
ok(has('VBUS', ('Q1', '1'), ('R5', '1')) and has('+BATT', ('Q1', '3')) and has('/VSYS', ('Q1', '2')) and has('GND', ('R5', '2')), "Q1 load sharing: G=VBUS (100k a GND), D=+BATT, S=VSYS")
ok(has('VBUS', ('D1', '2')) and has('/VSYS', ('D1', '1')), "D1 Schottky VBUS -> VSYS")
ok(has('/VSYS', ('U3', '1'), ('U3', '3'), ('C3', '1')) and has('+3V3', ('U3', '5'), ('C4', '1')) and has('GND', ('U3', '2')), "LDO: VIN/CE=VSYS, VOUT=3V3, C in/out")
ok(has('/BATT_RAW', ('J2', '1'), ('Q3', '3')) and has('/BATT_PROT', ('Q3', '2'), ('J4', '1'), ('JP1', '1')) and has('GND', ('Q3', '1')), "Q3 protezione polarita': D=J2+, S=BATT_PROT, G=GND")
ok(has('+BATT', ('J4', '2'), ('JP1', '2'), ('C2', '1')) and has('GND', ('J2', '2'), ('J4', '3')), "BATT_PROT -> J4/JP1 -> +BATT, GND")
ok(has('+BATT', ('R6', '1')) and has('/VBAT_SENSE', ('R6', '2'), ('R7', '1'), ('C5', '1'), ('U1', '15')) and has('GND', ('R7', '2'), ('C5', '2')), "Partitore batteria 1M/1M -> IO6 (ADC)")
ok(has('/ENC_A_RAW', ('SW1', 'A'), ('R11', '1')) and has('/ENC_A', ('R11', '2'), ('C9', '1'), ('U1', '24')), "Encoder A -> 1k/10nF -> IO18")
ok(has('/ENC_B_RAW', ('SW1', 'B'), ('R12', '1')) and has('/ENC_B', ('R12', '2'), ('C10', '1'), ('U1', '25')), "Encoder B -> 1k/10nF -> IO19")
ok(has('GND', ('SW1', 'C'), ('SW1', 'S2')) and has('/ENC_SW', ('SW1', 'S1'), ('U1', '9')), "Encoder C/S2 a GND, push -> IO4")
ok(has('+3V3', ('U4', '1'), ('U4', '14'), ('C11', '1'), ('C12', '1')) and has('GND', ('U4', '5'), ('U4', '10'), ('U4', '12')), "LIS3DH alimentazione + decoupling")
ok(has('/I2C_SCL', ('U4', '4'), ('U1', '27'), ('R14', '2')) and has('/I2C_SDA', ('U4', '6'), ('U1', '26'), ('R13', '2')) and has('+3V3', ('R13', '1'), ('R14', '1')), "I2C: SCL=IO21, SDA=IO20, pull-up 4k7")
ok(has('/LIS_CS_SA0', ('U4', '7'), ('U4', '8'), ('R15', '2')) and has('+3V3', ('R15', '1')), "LIS3DH: SDO+CS a 3V3 via 10k (indirizzo 0x19)")
ok(has('/MOTION_INT', ('U4', '11'), ('U1', '10')), "INT1 -> IO5")
ok(has('+3V3', ('Q2', '2'), ('R22', '1')) and has('/LED_PWR', ('Q2', '1'), ('R22', '2'), ('U1', '29')) and has('/LED_VDD', ('Q2', '3'), ('LED1', '3'), ('C13', '1')), "Q2 P-MOS LED: S=3V3, G=IO23 (pull-up 100k), D=LED_VDD")
ok(has('GND', ('LED1', '1'), ('C13', '2')) and has('/LED_DIN', ('LED1', '2'), ('R24', '2')) and has('/LED_DATA', ('R24', '1'), ('U1', '28')), "SK6812: VSS, DIN <- 33R <- IO22")
ok(has('GND', ('J3', '1')) and has('/UART_TX', ('J3', '2'), ('U1', '31')) and has('/UART_RX', ('J3', '3'), ('U1', '30')), "J3 JST-SH = GND, UART TX, UART RX")
ok(has('+3V3', ('C6', '1'), ('C7', '1')) and has('GND', ('C6', '2'), ('C7', '2')), "Decoupling 3V3 modulo (10uF + 100nF)")
ok(has('VBUS', ('C1', '1')) and has('GND', ('C1', '2'), ('C2', '2')), "C1 su VBUS, C2 su +BATT")

# nessuna rete con un solo nodo (eccetto le 'unconnected')
single = [k for k, v in n.items() if len(v) < 2 and not k.startswith('unconnected')]
ok(not single, f"nessuna rete con un solo nodo {single}")
# pin del modulo non collegati: devono essere solo quelli previsti
u1_unused = sorted(int(k.split('Pad')[1].rstrip(')')) for k in n if k.startswith('unconnected-(U1-'))
ok(u1_unused == [4, 5, 6, 7, 12, 13, 20, 21, 22, 32, 33, 34, 35], f"pin U1 non usati: {u1_unused} (attesi IO0-3, IO8, IO15, IO22, NC)")
nofp = [r for r, v in c.items() if not v['fp']]
ok(not nofp, f"tutti i componenti hanno un'impronta {nofp}")
print("\n".join(chk))
print("ERRORI schema:", sum(1 for x in chk if x.startswith('ERR')))

# ---- PCB contro schema: impronte, valori e rete di ogni pad
import pcbnew
want = {(r, p): net for net, nodes in n.items() for r, p in nodes}
b = pcbnew.LoadBoard(str(HERE / 'SmartZigbeeKnob.kicad_pcb')); err = 0; seen = set()
for fp in b.GetFootprints():
    ref = fp.GetReference()
    if ref.startswith('H'):
        continue
    if ref not in c:
        print("ERR impronta extra sul PCB:", ref); err += 1; continue
    seen.add(ref)
    fpid = f"{fp.GetFPID().GetLibNickname()}:{fp.GetFPID().GetLibItemName()}"
    if fpid != c[ref]['fp']:
        print("ERR impronta diversa", ref, fpid, "vs", c[ref]['fp']); err += 1
    if fp.GetValue() != c[ref]['value']:
        print("ERR valore diverso", ref, fp.GetValue(), "vs", c[ref]['value']); err += 1
    for p in fp.Pads():
        w = want.get((ref, p.GetNumber())) or ''
        got = p.GetNetname()
        if w != got and not (w == '' and got.startswith('unconnected')):
            print("ERR rete pad", ref, p.GetNumber(), "pcb:", got, "schema:", w); err += 1
miss = set(c) - seen
if miss:
    print("ERR componenti dello schema assenti dal PCB:", miss); err += 1
print(f"PCB: {len(seen)} impronte confrontate con lo schema, ERRORI PCB: {err}")
