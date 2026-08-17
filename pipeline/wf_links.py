"""Что куда подключено в UI-воркфлоу.
  python wf_links.py "<json>" 19 27 69 70 71 46
"""
import json, sys

p = sys.argv[1]
ids = [int(a) for a in sys.argv[2:]]
g = json.load(open(p, encoding="utf-8"))
nodes = {n["id"]: n for n in g["nodes"]}
links = {l[0]: l for l in g["links"]}

for nid in ids:
    n = nodes.get(nid)
    if not n:
        print(f"{nid}: нет такой ноды")
        continue
    print(f"=== {nid} {n['type']}  mode={n.get('mode')}")
    for inp in n.get("inputs", []) or []:
        lk = inp.get("link")
        if lk in links:
            l = links[lk]
            print(f"   вход  {inp['name']:26s} <- {l[1]} {nodes[l[1]]['type']} (slot {l[2]})")
        else:
            print(f"   вход  {inp['name']:26s} <- (не подключён, берётся виджет)")
    for out in n.get("outputs", []) or []:
        tgt = []
        for lk in (out.get("links") or []):
            if lk in links:
                l = links[lk]
                tgt.append(f"{l[3]} {nodes[l[3]]['type']}")
        print(f"   ВЫХОД {out['name']:26s} -> {tgt if tgt else 'НИКУДА'}")
