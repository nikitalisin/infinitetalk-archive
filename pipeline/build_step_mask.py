"""Собирает WF_step_mask.json: ступенчатая маска (CreateShapeMask x N + MaskBatchMulti)
вместо покадровых PNG. Окно 81 / motion 56, чтобы движок читал маску каждые 25 кадров.

База: WF_black_eminem_ss2.json (denoise 1.0 / start_step 2).
Клип: black_mouth_src.mp4 (276 кадров, камера едет, цель уходит cx 213->471).
Боксы = union по сегментам из seg_boxes.py (маска гарантированно накрывает рот весь сегмент).
"""
import json

KF = "/home/nikitalisin/Downloads/keyframe_mask"
BASE = f"{KF}/WF_black_eminem_ss2.json"
OUT = f"{KF}/WF_step_mask.json"

N = 276
W, H = 832, 480
# (frames, cx, cy, w, h) — union-боксы сегментов по 75 кадров
SEGS = [
    (75, 240, 217, 286, 152),
    (75, 375, 196, 255, 111),
    (75, 460, 196, 157, 118),
    (51, 456, 199, 160, 109),
]
assert sum(s[0] for s in SEGS) == N, sum(s[0] for s in SEGS)

g = json.load(open(BASE, encoding="utf-8"))
nodes = {n["id"]: n for n in g["nodes"]}

# --- источник / аудио / длина / выход
nodes[373]["widgets_values"]["video"] = "black_mouth_src.mp4"
nodes[377]["widgets_values"]["audio"] = "black_mouth_snd.mp3"
nodes[270]["widgets_values"] = [N]
nodes[131]["widgets_values"]["filename_prefix"] = "step_mask"

# --- окно 81 / motion 56: шаг окна 25 => маска читается каждые 25 кадров
wv = nodes[192]["widgets_values"]          # [w,h,frame_window_size,motion_frame,...]
wv[2], wv[3] = 81, 56

# --- отключаем старый тракт покадровых PNG (506 -> 507)
for nid in (506, 507):
    nodes[nid]["mode"] = 4                 # bypass

# --- новые ноды: CreateShapeMask на сегмент + MaskBatchMulti
link_id = g["last_link_id"]
node_id = max(nodes) + 1
shape_ids = []
new_nodes, new_links = [], []

for i, (frames, cx, cy, sw, sh) in enumerate(SEGS):
    nid = node_id + i
    shape_ids.append(nid)
    new_nodes.append({
        "id": nid, "type": "CreateShapeMask",
        "pos": [-600, -400 + i * 220], "size": [300, 200],
        "flags": {}, "order": 0, "mode": 0,
        "inputs": [],
        "outputs": [{"name": "mask", "type": "MASK", "links": []},
                    {"name": "mask_inverted", "type": "MASK", "links": []}],
        "properties": {"Node name for S&R": "CreateShapeMask"},
        # порядок виджетов из /object_info:
        # shape, frames, location_x, location_y, grow, frame_width, frame_height, shape_width, shape_height
        "widgets_values": ["square", frames, cx, cy, 0, W, H, sw, sh],
    })

batch_id = node_id + len(SEGS)
batch_inputs = []
for slot, sid in enumerate(shape_ids):
    link_id += 1
    new_links.append([link_id, sid, 0, batch_id, slot, "MASK"])
    batch_inputs.append({"name": f"mask_{slot+1}", "type": "MASK", "link": link_id})
    next(n for n in new_nodes if n["id"] == sid)["outputs"][0]["links"] = [link_id]

new_nodes.append({
    "id": batch_id, "type": "MaskBatchMulti",
    "pos": [-250, -300], "size": [240, 130],
    "flags": {}, "order": 0, "mode": 0,
    "inputs": batch_inputs,
    "outputs": [{"name": "masks", "type": "MASK", "links": []}],
    "properties": {"Node name for S&R": "MaskBatchMulti"},
    "widgets_values": [len(SEGS)],
})

# --- перецепляем 194.ref_target_masks_video (слот 6) на MaskBatchMulti
link_id += 1
g["links"] = [l for l in g["links"] if not (l[3] == 194 and l[4] == 6)]
g["links"].append([link_id, batch_id, 0, 194, 6, "MASK"])
next(n for n in new_nodes if n["id"] == batch_id)["outputs"][0]["links"] = [link_id]
for inp in nodes[194]["inputs"]:
    if inp["name"] == "ref_target_masks_video":
        inp["link"] = link_id
nodes[507]["outputs"][0]["links"] = []

g["nodes"].extend(new_nodes)
g["links"].extend(new_links)
g["last_node_id"] = batch_id
g["last_link_id"] = link_id

json.dump(g, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
print("OK ->", OUT)
print(f"  клип black_mouth_src.mp4, {N} кадров, окно {wv[2]}/motion {wv[3]} (шаг {wv[2]-wv[3]} кадров)")
print(f"  CreateShapeMask: {shape_ids} -> MaskBatchMulti {batch_id} -> 194.ref_target_masks_video")
for (frames, cx, cy, sw, sh), sid in zip(SEGS, shape_ids):
    cov = 100.0 * sw * sh / (W * H)
    print(f"  #{sid}: {frames:3d} кадров, центр {cx},{cy}, бокс {sw}x{sh} ({cov:.1f}% кадра)")
