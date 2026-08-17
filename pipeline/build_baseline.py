#!/usr/bin/env python3
"""Тот же клип через нашу ноду: изоляция гейтом вместо штатной маршрутизации.

strength рулит жёсткостью: 1.0 глушит соседей наглухо, 0.7 оставляет им часть
звука — рот живёт, но не проговаривает текст. background=silence, потому что
жёсткий ноль выводит фон из распределения и даёт шов.
"""
import json, os, sys, time, urllib.request, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wf2api import to_api

HOST = "http://127.0.0.1:8188"
COMFY = os.path.expanduser("~/comfyui/ComfyUI")
WF = os.path.join(COMFY, "user/default/workflows/WF_pick_face.json")
STRENGTH = float(sys.argv[1]); PREFIX = sys.argv[2]
OBJ_ID, FRAMES = 2, 402

p = to_api(json.load(open(WF, encoding="utf-8")))
p["373"]["inputs"]["video"] = "9080259-uhd_4096_2160_25fps.mp4"
p["377"]["inputs"]["audio"] = "drake-forever.mp3"
p["270"]["inputs"]["value"] = FRAMES
p["503"]["inputs"]["obj_id"] = OBJ_ID
p["503"]["inputs"]["plot_all_masks"] = False
p["131"]["inputs"]["filename_prefix"] = PREFIX
p["508"]["inputs"]["enabled"] = False
p["508"]["inputs"]["strength"] = STRENGTH
p["508"]["inputs"]["background"] = "silence"

req = urllib.request.Request(f"{HOST}/prompt",
    data=json.dumps({"prompt": p, "client_id": str(uuid.uuid4())}).encode(),
    headers={"Content-Type": "application/json"}, method="POST")
pid = json.loads(urllib.request.urlopen(req, timeout=60).read())["prompt_id"]
print(f"[gate {STRENGTH}] {PREFIX} prompt_id {pid}", flush=True)
t0 = time.time()
while True:
    try:
        h = json.loads(urllib.request.urlopen(f"{HOST}/history/{pid}", timeout=15).read())
    except Exception:
        h = {}
    if pid in h:
        st = h[pid].get("status", {})
        if st.get("status_str") == "error":
            for m in st.get("messages", []):
                if m[0] == "execution_error":
                    d = m[1]; sys.exit(f"ОШИБКА {d.get('node_id')}: {d.get('exception_message')}")
            sys.exit("ОШИБКА")
        for nid, out in h[pid].get("outputs", {}).items():
            for key in ("gifs", "videos"):
                for f in out.get(key, []) or []:
                    if f.get("type", "output") == "output":
                        print("готово:", os.path.join(COMFY, "output", f.get("subfolder",""), f["filename"]))
        break
    print(f"  {int(time.time()-t0)}с", flush=True); time.sleep(20)
