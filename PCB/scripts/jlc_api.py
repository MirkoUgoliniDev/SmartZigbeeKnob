"""Ricerca nel catalogo parti JLCPCB (API usata dalla pagina jlcpcb.com/parts). Uso: jlc_api.py <keyword> [n]"""
import sys, json, urllib.request
kw = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 8
lib = sys.argv[3] if len(sys.argv) > 3 else ""   # "base" = solo Basic
body = json.dumps({"currentPage": 1, "pageSize": n, "keyword": kw, "firstSortName": "", "secondSortName": "",
                   "searchSource": "search", "componentLibraryType": lib}).encode()
req = urllib.request.Request("https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList",
    data=body, headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json", "Accept": "application/json",
                        "Origin": "https://jlcpcb.com", "Referer": "https://jlcpcb.com/parts"})
with urllib.request.urlopen(req, timeout=40) as r:
    d = json.load(r)
L = (d.get("data") or {}).get("componentPageInfo", {}).get("list", [])
for x in L:
    pr = x.get("componentPrices") or []
    p = pr[0].get("productPrice") if pr else None
    print(f"{x.get('componentCode'):10s} {str(x.get('componentLibraryType')):9s} stock {str(x.get('stockCount')):>8} ${p!s:<8} {str(x.get('componentSpecificationEn'))[:14]:14s} {x.get('componentModelEn')} [{x.get('componentBrandEn')}] | {str(x.get('describe'))[:70]}")
if not L: print("(nessun risultato)", json.dumps(d)[:300])
