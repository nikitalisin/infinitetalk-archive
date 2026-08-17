"""Достаёт воркфлоу, вшитый VHS_VideoCombine в mp4 (без ffprobe — ищем JSON в байтах)."""
import json
import re
import sys

path = sys.argv[1]
blob = open(path, "rb").read()

found = {}
for m in re.finditer(rb'\{"(?:last_node_id|\d+)":', blob):
    start = m.start()
    depth, i, n = 0, start, len(blob)
    while i < n:
        c = blob[i]
        if c == 0x7B:
            depth += 1
        elif c == 0x7D:
            depth -= 1
            if depth == 0:
                break
        i += 1
    try:
        d = json.loads(blob[start:i + 1].decode("utf-8", "strict"))
    except Exception:
        continue
    if isinstance(d, dict) and len(d) > 3:
        found["workflow" if "nodes" in d else "prompt"] = d

print("найдено:", list(found))
d = found.get("prompt") or found.get("workflow")
if not d:
    sys.exit("воркфлоу в файле нет")
json.dump(d, open("/mnt/c/Users/NikitaLisin/Downloads/EMBEDDED_workflow.json", "w",
                  encoding="utf-8"), ensure_ascii=False, indent=1)
print("-> Downloads/EMBEDDED_workflow.json")

WANT = ("WanVideoSampler", "WanVideoImageToVideoMultiTalk", "MultiTalkWav2VecEmbeds",
        "WanVideoModelLoader", "MultiTalkModelLoader", "WanVideoLoraSelect",
        "WanVideoAudioTokenGate", "CreateShapeImageOnPath", "ImageResizeKJv2",
        "WanVideoBlockSwap", "VHS_LoadVideo", "WanVideoEncode")

if "nodes" in d:
    for n in d["nodes"]:
        if n["type"] in WANT:
            print(f"#{n['id']} {n['type']}: {json.dumps(n.get('widgets_values'), ensure_ascii=False)[:220]}")
else:
    for nid, n in sorted(d.items(), key=lambda kv: int(kv[0])):
        if n.get("class_type") in WANT:
            ins = {k: v for k, v in n["inputs"].items() if not isinstance(v, list)}
            src = {k: v[0] for k, v in n["inputs"].items() if isinstance(v, list)}
            print(f"#{nid} {n['class_type']}")
            print(f"     {json.dumps(ins, ensure_ascii=False)[:300]}")
            if src:
                print(f"     входы <- {json.dumps(src, ensure_ascii=False)[:200]}")
