"""BOM per JLCPCB dalla BOM esportata da kicad-cli: toglie le righe senza codice LCSC (JP1) ed ESPANDE gli
intervalli di designatori ("C1-C3" -> "C1,C2,C3"): lo script translate_bom_pnp.py che genera la CPL
scarta i designatori che non trova nella BOM, e con gli intervalli perdeva C1-C3 e Q1-Q3.
Uso: python scripts/bom_jlcpcb.py  (dalla cartella PCB, dopo kicad-cli sch export bom)"""
import csv, re
P = 'bom/SmartZigbeeKnob_BOM_JLCPCB.csv'
rows = list(csv.DictReader(open(P, encoding='utf-8-sig')))
keep = [r for r in rows if r['LCSC Part #']]
def espandi(d):
    out = []
    for tok in d.replace('"', '').split(','):
        tok = tok.strip()
        m = re.fullmatch(r'([A-Za-z]+)(\d+)-([A-Za-z]+)(\d+)', tok)
        if m and m.group(1) == m.group(3):
            out += [f"{m.group(1)}{i}" for i in range(int(m.group(2)), int(m.group(4)) + 1)]
        else:
            out.append(tok)
    return ','.join(out)
for r in keep:
    r['Designator'] = espandi(r['Designator'])
with open(P, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['Comment', 'Designator', 'Footprint', 'LCSC Part #', 'MPN']); w.writeheader()
    for r in keep: w.writerow({k: r[k] for k in w.fieldnames})
n = sum(len(r['Designator'].split(',')) for r in keep)
print(f"{len(keep)} righe BOM, {n} componenti da montare")
