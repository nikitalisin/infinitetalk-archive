#!/usr/bin/env python3
"""Сабмит уже готового UI-воркфлоу в ComfyUI (без патча, ассеты уже в input).
Конвертер UI->API взят из run_gen.py (маппит widgets_values по порядку из /object_info).
  python submit_wf.py WF_black_mouth.json
"""
import json, sys, uuid, urllib.request, urllib.error, urllib.parse

H = "http://127.0.0.1:8188"
SEED_NAMES = {"seed", "noise_seed", "rand_seed"}
WF = sys.argv[1] if len(sys.argv) > 1 else "WF_black_mouth.json"

g = json.load(open(WF, encoding="utf-8"))

types = {n["type"] for n in g["nodes"] if n.get("mode", 0) not in (2, 4) and n["type"] != "Reroute"}
OI = {}
for t in types:
    try:
        with urllib.request.urlopen(f"{H}/object_info/{urllib.parse.quote(t)}", timeout=10) as r:
            OI[t] = json.loads(r.read())[t]
    except Exception as e:
        print("no object_info:", t, e)

def is_widget(tdef):
    base = tdef[0]
    if isinstance(base, list): return True
    if base == "COMBO": return True
    if base in ("INT", "FLOAT", "STRING", "BOOLEAN"):
        opts = tdef[1] if len(tdef) > 1 and isinstance(tdef[1], dict) else {}
        return not opts.get("forceInput")
    return False

def ordered_widget_names(cls):
    spec = OI[cls]["input"]; out = []
    for grp in ("required", "optional"):
        for name, tdef in spec.get(grp, {}).items():
            if isinstance(tdef, list) and tdef and is_widget(tdef): out.append(name)
    return out

links_by_id = {l[0]: l for l in g["links"]}
reroute = {n["id"] for n in g["nodes"] if n["type"] == "Reroute"}
nbid = {n["id"]: n for n in g["nodes"]}

def resolve(nid, sl):
    while nid in reroute:
        ins = nbid[nid].get("inputs") or []
        if not ins or ins[0].get("link") is None: return None
        ln = links_by_id[ins[0]["link"]]; nid, sl = ln[1], ln[2]
    return (nid, sl)

def build(n):
    out = {}; cls = n["type"]; connected = {}
    for inp in n.get("inputs", []) or []:
        if inp.get("link") is not None and inp["link"] in links_by_id:
            ln = links_by_id[inp["link"]]; src = resolve(ln[1], ln[2])
            if src: connected[inp["name"]] = [str(src[0]), src[1]]
    wv = n.get("widgets_values")
    if isinstance(wv, dict):
        for k, v in wv.items():
            if not str(k).endswith("preview") and isinstance(v, (str, int, float, bool)): out[k] = v
        out.update(connected); return out
    wv = wv or []
    if cls in OI:
        wnames = ordered_widget_names(cls); wi = 0
        for name in wnames:
            if name in connected:
                wi += 1
                if name in SEED_NAMES: wi += 1
                continue
            if wi < len(wv):
                out[name] = wv[wi]; wi += 1
                if name in SEED_NAMES and wi < len(wv) and isinstance(wv[wi], str): wi += 1
    out.update(connected)
    return out

prompt = {str(n["id"]): {"class_type": n["type"], "inputs": build(n)}
          for n in g["nodes"] if n.get("mode", 0) not in (2, 4) and n["type"] != "Reroute"}

req = urllib.request.Request(f"{H}/prompt",
    data=json.dumps({"prompt": prompt, "client_id": str(uuid.uuid4())}).encode(),
    headers={"Content-Type": "application/json"}, method="POST")
try:
    with urllib.request.urlopen(req, timeout=60) as r: resp = json.loads(r.read())
    print("SUBMIT OK prompt_id:", resp.get("prompt_id"))
    if resp.get("node_errors"): print("node_errors:", resp["node_errors"])
except urllib.error.HTTPError as e:
    body = e.read().decode("utf-8", "replace")
    print("HTTP", e.code)
    try:
        j = json.loads(body)
        for nid, err in j.get("node_errors", {}).items():
            print(f"  node {nid} {err.get('class_type')}: " +
                  "; ".join(x["details"] for x in err.get("errors", [])))
        if not j.get("node_errors"): print(json.dumps(j, ensure_ascii=False)[:1500])
    except Exception:
        print(body[:1500])
    sys.exit(1)
