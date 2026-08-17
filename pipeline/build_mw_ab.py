#!/usr/bin/env python3
"""A/B многооконного прогона: гейт вкл/выкл, один seed, 233 кадра = 2 окна (121 + 112).

База WF_pick_face.json. Правки:
  нода 270 (INTConstant frame_load_cap): 120 -> 233
  нода 508 (WanVideoAudioTokenGate): enabled True/False
  префиксы выходов: mw_gateON / mw_gateOFF
"""
import json

SRC = "/home/nikitalisin/Downloads/keyframe_mask/WF_pick_face.json"
FRAMES = 233

d = json.load(open(SRC, encoding="utf-8"))
combines = [n for n in d["nodes"] if n["type"] == "VHS_VideoCombine"
            and n.get("mode", 0) not in (2, 4)]
print("VHS_VideoCombine:", [(n["id"], (n.get("widgets_values") or {}).get("filename_prefix"))
                            for n in combines])

for tag, enabled in (("mw_gateON", True), ("mw_gateOFF", False)):
    g = json.loads(json.dumps(d))
    for n in g["nodes"]:
        if n["id"] == 270:
            n["widgets_values"] = [FRAMES]
        elif n["id"] == 508:
            wv = n["widgets_values"]
            wv[0] = enabled
        elif n["type"] == "VHS_VideoCombine" and isinstance(n.get("widgets_values"), dict):
            n["widgets_values"]["filename_prefix"] = tag
    out = f"/home/nikitalisin/Downloads/keyframe_mask/WF_{tag}.json"
    json.dump(g, open(out, "w", encoding="utf-8"))
    print("written", out, "frames", FRAMES, "gate", enabled)
