#!/usr/bin/env python3
"""Собрать КОМБО как ВОРКФЛОУ ДЛЯ UI (не задание в API), чтобы открыть мышкой.

КОМБО = единственный конфиг, который в замере дал и говорящую цель, и молчащих
соседей: штатные две дорожки (вторая - тишина) + ref_target_masks [цель, фон]
+ наш гейт по маске ГОЛОВЫ (503), а не по полоске рта (509).

Правится граф WF_pick_face.json: добавляются четыре ноды и три связи,
плюс вход маски гейта переводится с 509 на 503.
"""
import json, os, sys

COMFY = os.path.expanduser("~/comfyui/ComfyUI")
SRC = os.path.join(COMFY, "user/default/workflows/WF_pick_face.json")
DST = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Downloads/WF_COMBO.json")

g = json.load(open(SRC, encoding="utf-8"))
byid = {n["id"]: n for n in g["nodes"]}
next_id = max(n["id"] for n in g["nodes"]) + 1
next_link = max((l[0] for l in g["links"]), default=0) + 1


def add_node(ntype, pos, size, inputs, outputs, widgets):
    global next_id
    n = {"id": next_id, "type": ntype, "pos": pos, "size": size, "flags": {},
         "order": len(g["nodes"]), "mode": 0, "inputs": inputs, "outputs": outputs,
         "properties": {"Node name for S&R": ntype}, "widgets_values": widgets}
    g["nodes"].append(n)
    byid[next_id] = n
    next_id += 1
    return n


def connect(src_node, src_slot, dst_node, dst_input_name, type_):
    """Протянуть связь и записать её в оба конца, как это делает сам редактор."""
    global next_link
    lid = next_link
    next_link += 1
    g["links"].append([lid, src_node["id"], src_slot, dst_node["id"],
                       next(i for i, x in enumerate(dst_node["inputs"])
                            if x["name"] == dst_input_name), type_])
    for i in dst_node["inputs"]:
        if i["name"] == dst_input_name:
            i["link"] = lid
    outs = src_node["outputs"][src_slot]
    outs["links"] = (outs.get("links") or []) + [lid]
    return lid


emb = byid[194]      # MultiTalkWav2VecEmbeds
sam = byid[503]      # SAM3VideoOutput - маска головы цели
gate = byid[508]     # WanVideoAudioTokenGate

X, Y = -400, 1800    # свободное место под основным графом

silence = add_node("VHS_LoadAudioUpload", [X, Y], [280, 130],
                   [], [{"name": "AUDIO", "type": "AUDIO", "links": []},
                        {"name": "duration", "type": "FLOAT", "links": []}],
                   ["silence.wav", 0.0, 0.0, None])
one = add_node("MaskFromBatch+", [X, Y + 190], [230, 82],
               [{"name": "mask", "type": "MASK", "link": None}],
               [{"name": "MASK", "type": "MASK", "links": []}], [0, 1])
inv = add_node("InvertMask", [X + 270, Y + 190], [200, 26],
               [{"name": "mask", "type": "MASK", "link": None}],
               [{"name": "MASK", "type": "MASK", "links": []}], [])
batch = add_node("MaskBatchMulti", [X + 500, Y + 190], [220, 78],
                 [{"name": "mask_1", "type": "MASK", "link": None},
                  {"name": "mask_2", "type": "MASK", "link": None}],
                 [{"name": "MASK", "type": "MASK", "links": []}], [2])

connect(silence, 0, emb, "audio_2", "AUDIO")
connect(sam, 0, one, "mask", "MASK")
connect(one, 0, inv, "mask", "MASK")
connect(one, 0, batch, "mask_1", "MASK")
connect(inv, 0, batch, "mask_2", "MASK")
connect(batch, 0, emb, "ref_target_masks", "MASK")

# гейт переводим с полоски рта (509) на маску головы (503):
# полоска даёт 0.45% кадра, в токенах это единицы штук и цель глохнет
mask_in = next(i for i in gate["inputs"] if i["name"] == "mask")
old = mask_in["link"]
g["links"] = [l for l in g["links"] if l[0] != old]
for n in g["nodes"]:
    for o in n.get("outputs", []) or []:
        if o.get("links"):
            o["links"] = [x for x in o["links"] if x != old]
mask_in["link"] = None
connect(sam, 0, gate, "mask", "MASK")

g["last_node_id"] = next_id - 1
g["last_link_id"] = next_link - 1
json.dump(g, open(DST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("записан", DST)

# проверка: конвертируем в API и смотрим, что провода на месте
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wf2api import to_api
p = to_api(json.load(open(DST, encoding="utf-8")))
e = p["194"]["inputs"]
print("audio_1          ", e.get("audio_1"))
print("audio_2          ", e.get("audio_2"))
print("ref_target_masks ", e.get("ref_target_masks"))
print("маска гейта      ", p["508"]["inputs"]["mask"], "(должна быть от 503)")
