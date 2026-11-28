"""Cerca le righe della BOM su LCSC/JLCPCB (API jlcsearch, senza chiave) e stampa i candidati.
Uso: python scripts/cerca_lcsc.py [--json out.json]
Per ogni riga: query, filtro package, e opzionali vincoli sugli attributi."""
import json, sys, time, urllib.parse, urllib.request

BASE = "https://jlcsearch.tscircuit.com/api/search"

# riga BOM -> (query, package, filtro descrizione obbligatorio, note)
RIGHE = [
    ("C1,C2,C3",      "4.7uF 0805 X5R 25V",   "0805", ["4.7uF", "25V"], "4,7uF VBUS/VSYS/+BATT"),
    ("C4,C6,C12",     "10uF 0805 X5R 10V",    "0805", ["10uF"], "10uF 3V3"),
    ("C5,C7,C11",     "100nF 0603 X7R 50V",   "0603", ["100nF", "50V"], ""),
    ("C8,C13",        "1uF 0603 X7R 16V",     "0603", ["1uF"], ""),
    ("C9,C10",        "10nF 0603 X7R 50V",    "0603", ["10nF"], ""),
    ("R1,R2",         "5.1k 0603 1%",         "0603", ["5.1k"], ""),
    ("R3",            "2k 0603 1%",           "0603", ["2k"], ""),
    ("R6,R7",         "1M 0603 1%",           "0603", ["1M"], ""),
    ("R8,R9,R15",     "10k 0603 1%",          "0603", ["10k"], ""),
    ("R11,R12",       "1k 0603 1%",           "0603", ["1k"], ""),
    ("R13,R14",       "4.7k 0603 1%",         "0603", ["4.7k"], ""),
    ("R5,R18,R20,R22","100k 0603 1%",         "0603", ["100k"], ""),
    ("R19,R21",       "180k 0603 1%",         "0603", ["180k"], ""),
    ("R24",           "33 ohm 0603 1%",       "0603", ["33"], ""),
    ("D1",            "B5819W",               "",     ["B5819W"], "Schottky SOD-123"),
    ("J1",            "USB4105",              "",     ["USB4105"], "USB-C GCT"),
    ("J2",            "S2B-PH-SM4-TB",        "",     ["S2B-PH-SM4"], "JST-PH SMD"),
    ("J4",            "SM03B-SRSS-TB",        "",     ["SM03B-SRSS"], "JST-SH 3p"),
    ("LED1",          "SK6812MINI",           "",     ["SK6812"], "LED RGB 3,5x3,5"),
    ("Q1,Q2",         "AO3401A",              "",     ["AO3401"], "P-MOS SOT-23"),
    ("SW1",           "PEC11R-4220K-S0024",   "",     ["PEC11R"], "encoder Bourns"),
    ("SW6,SW7",       "TS-1187A",             "",     ["TS-1187A"], "tattile XKB"),
    ("U1",            "ESP32-C6-MINI-1-N4",   "",     ["ESP32-C6-MINI-1"], "modulo"),
    ("U2",            "MCP73831T-2ACI/OT",    "",     ["MCP73831"], "caricatore LiPo"),
    ("U3",            "RT9080-33GJ5",         "",     ["RT9080"], "LDO 3,3V"),
    ("U4",            "LIS3DHTR",             "",     ["LIS3DH"], "accelerometro"),
    ("U5",            "USBLC6-2SC6",          "",     ["USBLC6-2SC6"], "ESD USB"),
]

def cerca(q, package):
    url = f"{BASE}?q={urllib.parse.quote(q)}&limit=25&full=true" + (f"&package={package}" if package else "")
    req = urllib.request.Request(url, headers={"User-Agent": "kicad-bom-check"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r).get("components", [])

def fmt(c):
    e = c.get("extra", {}) or {}
    p = c.get("price")
    if isinstance(p, list):
        pr = min((x.get("price", 9e9) for x in p if isinstance(x, dict)), default=None)
    else:
        pr = p
    return {"lcsc": e.get("number") or f"C{c.get('lcsc')}", "mpn": e.get("mpn") or c.get("mfr"),
            "mfr": (e.get("manufacturer") or {}).get("name", ""), "pkg": c.get("package"),
            "stock": c.get("stock"), "basic": c.get("basic"), "price": pr,
            "desc": (e.get("description") or c.get("description") or "")[:70]}

out = {}
for refs, q, pkg, must, note in RIGHE:
    try:
        res = cerca(q, pkg)
    except Exception as ex:
        print(f"{refs}: ERRORE {ex}"); out[refs] = []; continue
    cand = [fmt(c) for c in res]
    cand = [c for c in cand if all(m.lower() in ((c["mpn"] or "") + " " + c["desc"]).lower() for m in must)]
    cand = [c for c in cand if (c["stock"] or 0) > 0]
    cand.sort(key=lambda c: (-(c["basic"] or 0), -(c["stock"] or 0)))
    out[refs] = cand[:4]
    print(f"\n== {refs}  [{q}] {note}")
    for c in cand[:4]:
        print(f"   {'BASIC' if c['basic'] else 'ext  '} {c['lcsc']:8s} stock {c['stock']:>8} ${c['price'] if c['price'] is not None else '?':<8} {c['pkg']:10s} {c['mpn']} | {c['desc']}")
    if not cand:
        print("   (nessun risultato)")
    time.sleep(0.4)
if "--json" in sys.argv:
    json.dump(out, open(sys.argv[sys.argv.index("--json") + 1], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
