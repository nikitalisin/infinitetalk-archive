"""Печатает настройки прогона из истории ComfyUI по id задачи."""
import json
import sys
import urllib.request

pid = sys.argv[1]
h = json.load(urllib.request.urlopen(f"http://127.0.0.1:8188/history/{pid}", timeout=10))
rec = h[pid]
prompt = rec["prompt"][2]
json.dump(prompt, open("/mnt/c/Users/NikitaLisin/Downloads/RUN_prompt.json", "w",
                       encoding="utf-8"), ensure_ascii=False, indent=1)
print("-> Downloads/RUN_prompt.json,", len(prompt), "нод")

WANT = ("WanVideoSampler", "WanVideoImageToVideoMultiTalk", "MultiTalkWav2VecEmbeds",
        "WanVideoModelLoader", "MultiTalkModelLoader", "WanVideoLoraSelect",
        "WanVideoAudioTokenGate", "CreateShapeImageOnPath", "CreateShapeMask",
        "ImageResizeKJv2", "WanVideoBlockSwap", "VHS_LoadVideo", "WanVideoEncode",
        "StringConstantMultiline")

for nid, n in sorted(prompt.items(), key=lambda kv: int(kv[0])):
    ct = n.get("class_type")
    if ct not in WANT:
        continue
    ins = {k: (v[:60] + "…" if isinstance(v, str) and len(v) > 60 else v)
           for k, v in n["inputs"].items() if not isinstance(v, list)}
    src = {k: v[0] for k, v in n["inputs"].items() if isinstance(v, list)}
    print(f"\n#{nid} {ct}")
    print("   ", json.dumps(ins, ensure_ascii=False)[:420])
    if src:
        print("    <-", json.dumps(src, ensure_ascii=False)[:220])
