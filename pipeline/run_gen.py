#!/usr/bin/env python3
"""
Патчит копию GOLDEN под заданные видео/аудио/маски и шлёт в ComfyUI.
То же, что convert_run.py, но параметрами, а не константами в коде.

  ~/kf_venv/bin/python run_gen.py --video demo.mp4 --audio /path/sound.mp3 \
      --mask-dir mask_ab_body --frames 81 --tag AB_body

Конвертер UI->API берём из convert_run.py: старый auto_masks терял виджеты,
не вынесенные в inputs (у WanVideo-нод почти все такие).
"""
import argparse, json, shutil, os, sys, uuid, urllib.request, urllib.error, urllib.parse

GOLDEN = "/mnt/c/Users/NikitaLisin/Downloads/GOLDEN_movingmask_1-2speakers_19jun.json"
INPUT  = "/home/nikitalisin/comfyui/ComfyUI/input"
H      = "http://127.0.0.1:8188"
SEED_NAMES = {"seed", "noise_seed", "rand_seed"}

ap = argparse.ArgumentParser()
ap.add_argument("--video", required=True)
ap.add_argument("--audio", required=True)
ap.add_argument("--mask-dir", required=True)
ap.add_argument("--frames", type=int, default=81)
ap.add_argument("--width", type=int, default=832)
ap.add_argument("--height", type=int, default=480)
ap.add_argument("--fps", type=int, default=25)
ap.add_argument("--denoise", type=float, help="denoise_strength сэмплера (нода 128, дефолт из GOLDEN 0.7)")
ap.add_argument("--seed", type=int, help="фикс. seed сэмплера (нода 128) для честного A/B")
ap.add_argument("--tag", required=True, help="префикс имени результата")
args = ap.parse_args()

# ---------- 1) ассеты в ComfyUI/input ----------
vid_name = f"{args.tag}_src.mp4"
snd_name = f"{args.tag}_snd.mp3"
shutil.copy(args.video, f"{INPUT}/{vid_name}")
shutil.copy(args.audio, f"{INPUT}/{snd_name}")
mask_dir = f"{INPUT}/masks_{args.tag}"
shutil.rmtree(mask_dir, ignore_errors=True); os.makedirs(mask_dir)
n_masks = 0
for fn in sorted(os.listdir(args.mask_dir)):
    if fn.startswith("mask_"):
        shutil.copy(f"{args.mask_dir}/{fn}", f"{mask_dir}/{fn}"); n_masks += 1
if n_masks < args.frames:
    sys.exit(f"масок {n_masks}, а кадров просят {args.frames}")

# ---------- 2) патч копии GOLDEN ----------
g = json.load(open(GOLDEN)); nodes = {n["id"]: n for n in g["nodes"]}
nodes[245]["widgets_values"] = [args.width]
nodes[246]["widgets_values"] = [args.height]
nodes[270]["widgets_values"] = [args.frames]
nodes[373]["widgets_values"]["video"] = vid_name
nodes[377]["widgets_values"]["audio"] = snd_name
nodes[131]["widgets_values"]["filename_prefix"] = args.tag
nodes[131]["widgets_values"]["frame_rate"] = args.fps      # в GOLDEN лежит 8 — это слоумо
if args.denoise is not None: nodes[128]["widgets_values"][8] = args.denoise   # denoise_strength
if args.seed is not None:
    nodes[128]["widgets_values"][3] = args.seed                                # seed
    nodes[128]["widgets_values"][4] = "fixed"                                  # control_after_generate
nodes[315]["mode"] = 4          # стопка вход+результат, для A/B не нужна
for i in (500, 501, 502, 503, 504, 505):                   # SAM3 -> bypass
    if i in nodes: nodes[i]["mode"] = 4

maxn = max(n["id"] for n in g["nodes"]); maxl = max(l[0] for l in g["links"])
n_load, n_i2m = maxn+1, maxn+2; l_img, l_mask = maxl+1, maxl+2
g["nodes"].append({"id": n_load, "type": "VHS_LoadImagesPath", "mode": 0, "pos": [100, 100],
    "inputs": [{"name": "directory", "type": "STRING", "widget": {"name": "directory"}, "link": None}],
    "outputs": [{"name": "IMAGE", "type": "IMAGE", "links": [l_img]},
                {"name": "MASK", "type": "MASK", "links": []},
                {"name": "frame_count", "type": "INT", "links": []}],
    "widgets_values": {"directory": mask_dir, "image_load_cap": 0,
                       "skip_first_images": 0, "select_every_nth": 1}})
g["nodes"].append({"id": n_i2m, "type": "ImageToMask", "mode": 0, "pos": [400, 100],
    "inputs": [{"name": "image", "type": "IMAGE", "link": l_img},
               {"name": "channel", "type": "COMBO", "widget": {"name": "channel"}, "link": None}],
    "outputs": [{"name": "MASK", "type": "MASK", "links": [l_mask]}], "widgets_values": ["red"]})
n194 = nodes[194]
slot = next(i for i, inp in enumerate(n194["inputs"]) if inp["name"] == "ref_target_masks_video")
n194["inputs"][slot]["link"] = l_mask
g["links"].append([l_img, n_load, 0, n_i2m, 0, "IMAGE"])
g["links"].append([l_mask, n_i2m, 0, 194, slot, "MASK"])
json.dump(g, open(f"/home/nikitalisin/Downloads/keyframe_mask/WF_{args.tag}.json", "w"), ensure_ascii=False)
print(f"патч ок: {n_masks} масок, {args.frames} кадров, {args.width}x{args.height}, маска->194[{slot}]")

# ---------- 3) UI -> API через /object_info ----------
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
    if isinstance(base, list): return True          # COMBO списком (кастомные ноды)
    if base == "COMBO": return True                 # COMBO строкой (core-ноды)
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

# ---------- 4) сабмит ----------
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
