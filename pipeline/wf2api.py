#!/usr/bin/env python3
"""UI-воркфлоу (.json из ComfyUI) -> API-prompt.

Логика взята из submit_wf.py (маппит widgets_values по порядку из /object_info),
вынесена в модуль, чтобы run.py мог править параметры ПО ИМЕНАМ, а не по индексу.
"""
import json, urllib.request, urllib.parse

HOST = "http://127.0.0.1:8188"
SEED_NAMES = {"seed", "noise_seed", "rand_seed"}


def _object_info(types, host=HOST):
    oi = {}
    for t in types:
        try:
            url = f"{host}/object_info/{urllib.parse.quote(t)}"
            with urllib.request.urlopen(url, timeout=10) as r:
                oi[t] = json.loads(r.read())[t]
        except Exception as e:
            print("no object_info:", t, e)
    return oi


def _is_widget(tdef):
    base = tdef[0]
    if isinstance(base, list):
        return True
    if base == "COMBO":
        return True
    if base in ("INT", "FLOAT", "STRING", "BOOLEAN"):
        opts = tdef[1] if len(tdef) > 1 and isinstance(tdef[1], dict) else {}
        return not opts.get("forceInput")
    return False


def to_api(graph, host=HOST):
    """graph = dict из UI-json. Возвращает prompt {node_id: {class_type, inputs}}."""
    live = [n for n in graph["nodes"]
            if n.get("mode", 0) not in (2, 4) and n["type"] != "Reroute"]
    oi = _object_info({n["type"] for n in live}, host)

    def ordered_widget_names(cls):
        spec = oi[cls]["input"]
        out = []
        for grp in ("required", "optional"):
            for name, tdef in spec.get(grp, {}).items():
                if isinstance(tdef, list) and tdef and _is_widget(tdef):
                    out.append(name)
        return out

    links_by_id = {l[0]: l for l in graph["links"]}
    reroute = {n["id"] for n in graph["nodes"] if n["type"] == "Reroute"}
    nbid = {n["id"]: n for n in graph["nodes"]}

    def resolve(nid, sl):
        while nid in reroute:
            ins = nbid[nid].get("inputs") or []
            if not ins or ins[0].get("link") is None:
                return None
            ln = links_by_id[ins[0]["link"]]
            nid, sl = ln[1], ln[2]
        return (nid, sl)

    def build(n):
        out, cls, connected = {}, n["type"], {}
        for inp in n.get("inputs", []) or []:
            if inp.get("link") is not None and inp["link"] in links_by_id:
                ln = links_by_id[inp["link"]]
                src = resolve(ln[1], ln[2])
                if src:
                    connected[inp["name"]] = [str(src[0]), src[1]]
        wv = n.get("widgets_values")
        if isinstance(wv, dict):
            for k, v in wv.items():
                if not str(k).endswith("preview") and isinstance(v, (str, int, float, bool)):
                    out[k] = v
            out.update(connected)
            return out
        wv = wv or []
        if cls in oi:
            wnames = ordered_widget_names(cls)
            wi = 0
            for name in wnames:
                if name in connected:
                    wi += 1
                    if name in SEED_NAMES:
                        wi += 1
                    continue
                if wi < len(wv):
                    out[name] = wv[wi]
                    wi += 1
                    if name in SEED_NAMES and wi < len(wv) and isinstance(wv[wi], str):
                        wi += 1
        out.update(connected)
        return out

    return {str(n["id"]): {"class_type": n["type"], "inputs": build(n)} for n in live}


def subgraph(prompt, target_ids):
    """Оставить только target_ids и всех их предков по связям."""
    keep, stack = set(), [str(t) for t in target_ids]
    while stack:
        nid = stack.pop()
        if nid in keep or nid not in prompt:
            continue
        keep.add(nid)
        for v in prompt[nid]["inputs"].values():
            if isinstance(v, list) and len(v) == 2 and isinstance(v[0], str):
                stack.append(v[0])
    return {k: v for k, v in prompt.items() if k in keep}
