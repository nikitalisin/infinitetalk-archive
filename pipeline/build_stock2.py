#!/usr/bin/env python3
"""Штатная изоляция говорящего: две аудиодорожки + две маски, без нашей ноды.

Смысл. При ОДНОЙ дорожке движок уходит в fall-through
(`multitalk/multitalk.py`: human_num <= 1 -> super().forward) и всё штатное
разведение спикеров, включая ref_target_masks, не выполняется вообще. Даём
вторую дорожку (тишина) — human_num становится 2, механизм включается.

Маски в ref_target_masks идут ОДНИМ кадром на класс: класс 0 = цель,
класс 1 = всё остальное (инверсия). Покадровую пачку сюда нельзя — класс
считается по первой оси, argmax уезжает и падает device assert.

Наша нода 508 на время опыта выключается, чтобы мерить чистый сток.
"""
import json, os, sys, time, urllib.request, uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wf2api import to_api

HOST = "http://127.0.0.1:8188"
COMFY = os.path.expanduser("~/comfyui/ComfyUI")
WF = os.path.join(COMFY, "user/default/workflows/WF_pick_face.json")

VIDEO = "9080259-uhd_4096_2160_25fps.mp4"
AUDIO = "drake-forever.mp3"
SILENCE = "silence.wav"
OBJ_ID = int(sys.argv[1]) if len(sys.argv) > 1 else 2
FRAMES = int(sys.argv[2]) if len(sys.argv) > 2 else 402
PREFIX = sys.argv[3] if len(sys.argv) > 3 else "stock2_curly"

N_VIDEO, N_AUDIO, N_MAXFRAMES = "373", "377", "270"
N_SAM_OUT, N_GATE, N_COMBINE, N_EMB = "503", "508", "131", "194"

p = to_api(json.load(open(WF, encoding="utf-8")))

p[N_VIDEO]["inputs"]["video"] = VIDEO
p[N_AUDIO]["inputs"]["audio"] = AUDIO
p[N_MAXFRAMES]["inputs"]["value"] = FRAMES
p[N_SAM_OUT]["inputs"]["obj_id"] = OBJ_ID
p[N_SAM_OUT]["inputs"]["plot_all_masks"] = False
p[N_COMBINE]["inputs"]["filename_prefix"] = PREFIX
p[N_GATE]["inputs"]["enabled"] = False          # чистый сток, наша нода молчит

# вторая дорожка = тишина -> human_num 2 -> fall-through выключается
p["9101"] = {"class_type": "VHS_LoadAudioUpload",
             "inputs": {"audio": SILENCE, "start_time": 0.0, "duration": 0.0}}
p[N_EMB]["inputs"]["audio_2"] = ["9101", 0]

# ref_target_masks = [цель, всё остальное], по одному кадру на класс
p["9102"] = {"class_type": "MaskFromBatch+",
             "inputs": {"mask": [N_SAM_OUT, 0], "start": 0, "length": 1}}
p["9103"] = {"class_type": "InvertMask", "inputs": {"mask": ["9102", 0]}}
p["9104"] = {"class_type": "MaskBatchMulti",
             "inputs": {"inputcount": 2, "mask_1": ["9102", 0], "mask_2": ["9103", 0]}}
p[N_EMB]["inputs"]["ref_target_masks"] = ["9104", 0]

req = urllib.request.Request(
    f"{HOST}/prompt",
    data=json.dumps({"prompt": p, "client_id": str(uuid.uuid4())}).encode(),
    headers={"Content-Type": "application/json"}, method="POST")
try:
    pid = json.loads(urllib.request.urlopen(req, timeout=60).read())["prompt_id"]
except urllib.error.HTTPError as e:
    body = e.read().decode("utf-8", "replace")
    try:
        j = json.loads(body)
        for nid, err in j.get("node_errors", {}).items():
            print(nid, err.get("class_type"),
                  "; ".join(x["details"] for x in err.get("errors", [])))
        if not j.get("node_errors"):
            print(body[:1200])
    except Exception:
        print(body[:1200])
    sys.exit(1)

print(f"[stock2] {VIDEO} obj_id={OBJ_ID}, {FRAMES} кадров, "
      f"audio_2=тишина, ref_target_masks=[цель, фон], нода 508 ВЫКЛ")
print("prompt_id", pid)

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
                    d = m[1]
                    sys.exit(f"ОШИБКА {d.get('node_id')} {d.get('node_type')}: "
                             f"{d.get('exception_message')}")
            sys.exit("ОШИБКА выполнения")
        for nid, out in h[pid].get("outputs", {}).items():
            for key in ("gifs", "videos", "images"):
                for f in out.get(key, []) or []:
                    if f.get("type", "output") == "output":
                        print("готово:", os.path.join(COMFY, "output",
                                                      f.get("subfolder", ""), f["filename"]))
        break
    print(f"  считает… {int(time.time() - t0)}с", flush=True)
    time.sleep(20)
