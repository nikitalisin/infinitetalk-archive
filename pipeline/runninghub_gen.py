"""Полный автопрогон через RunningHub API: видео -> трекинг цели -> координаты пути ->
подмена полей нод -> запуск -> результат в Downloads.

  python runninghub_gen.py --video "<путь>" --audio "<путь>" [--click X,Y | --target largest]

Цель по умолчанию: крупнейший человек на кадре 0 (--target largest), клик переопределяет.
Конфиг rh_config.json рядом со скриптом: api_key, workflow_id и nodeId'ы твоего воркфлоу.
nodeId=0 в конфиге = это поле не подменять.

Эндпоинты (из официального ComfyUI_RH_APICall):
  POST /task/openapi/upload   multipart file + {apiKey, fileType}   -> data.fileName
  POST /task/openapi/create   {workflowId, apiKey, nodeInfoList}    -> data.taskId
  POST /task/openapi/outputs  {taskId, apiKey}                      -> code 0 + [{fileUrl}] когда готово
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import tempfile
import time

import cv2
import numpy as np
import requests

KF = os.path.dirname(os.path.abspath(__file__))
PY = os.path.expanduser("~/kf_venv/bin/python")
CFG_PATH = os.path.join(KF, "rh_config.json")
DL = "/mnt/c/Users/NikitaLisin/Downloads"


def video_geometry(path):
    cap = cv2.VideoCapture(path)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    return w, h, n, fps


def track_target(video, click, target, out_dir, crop_w, crop_h):
    cmd = [PY, os.path.join(KF, "auto_boxes.py"), "--video", video, "--region", "face",
           "--crop-w", str(crop_w), "--crop-h", str(crop_h), "--out", out_dir]
    cmd += ["--target-point", click] if click else ["--target", target]
    subprocess.run(cmd, check=True)


def coords_from_masks(mask_dir):
    """mask_*.png -> список центров + размер бокса (как dump_path_coords.py)."""
    files = sorted(glob.glob(os.path.join(mask_dir, "mask_*.png")))
    if not files:
        sys.exit(f"нет mask_*.png в {mask_dir}")
    coords, ws, hs = [], [], []
    for f in files:
        m = cv2.imread(f, cv2.IMREAD_GRAYSCALE)
        ys, xs = np.nonzero(m > 127)
        if len(xs) == 0:
            coords.append(coords[-1] if coords else {"x": 0, "y": 0})
            continue
        x1, x2, y1, y2 = xs.min(), xs.max(), ys.min(), ys.max()
        coords.append({"x": int((x1 + x2) / 2), "y": int((y1 + y2) / 2)})
        ws.append(x2 - x1 + 1)
        hs.append(y2 - y1 + 1)
    return coords, int(np.mean(ws)), int(np.mean(hs))


def api(base, path, payload):
    r = requests.post(f"{base}{path}", json=payload,
                      headers={"User-Agent": "runninghub_gen/1.0"}, timeout=30)
    r.raise_for_status()
    return r.json()


def upload(base, key, path, ftype):
    for attempt in range(3):
        try:
            with open(path, "rb") as f:
                r = requests.post(f"{base}/task/openapi/upload",
                                  data={"apiKey": key, "fileType": ftype},
                                  files={"file": (os.path.basename(path), f)}, timeout=600)
            r.raise_for_status()
            j = r.json()
            if j.get("code") != 0:
                sys.exit(f"upload {ftype}: API code {j.get('code')}: {j.get('msg')}")
            name = j["data"]["fileName"] if isinstance(j["data"], dict) else j["data"]
            print(f"  загружен {ftype}: {name}")
            return name
        except requests.RequestException as e:
            print(f"  upload retry {attempt + 1}: {e}")
            time.sleep(2 ** attempt)
    sys.exit(f"не удалось загрузить {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--audio", required=True)
    ap.add_argument("--click", help="X,Y цели на кадре 0 (в геометрии crop)")
    ap.add_argument("--target", default="largest", help="largest|left|right|top|bottom")
    ap.add_argument("--crop-w", type=int, help="геометрия воркфлоу; по умолчанию = нативная ширина")
    ap.add_argument("--crop-h", type=int)
    ap.add_argument("--shape-pad", type=float, default=1.0,
                    help="множитель размера шейпа от среднего бокса (1.0 = средний)")
    ap.add_argument("--dry-run", action="store_true", help="только трекинг+координаты, без API")
    args = ap.parse_args()

    cfg = json.load(open(CFG_PATH))
    if not args.dry_run and "PASTE" in cfg.get("api_key", "PASTE"):
        sys.exit(f"впиши api_key в {CFG_PATH}")
    base, key = cfg["base_url"].rstrip("/"), cfg["api_key"]

    W, H, n_frames, fps = video_geometry(args.video)
    cw, ch = args.crop_w or W, args.crop_h or H
    print(f"видео {W}x{H}, {n_frames} кадров, {fps:.1f} fps; геометрия {cw}x{ch}")

    # 1. трекинг
    tag = os.path.splitext(os.path.basename(args.video))[0].replace(" ", "_")
    mask_dir = os.path.join(tempfile.gettempdir(), f"rh_masks_{tag}")
    print(f"трекинг ({'клик ' + args.click if args.click else args.target}) -> {mask_dir}")
    track_target(args.video, args.click, args.target, mask_dir, cw, ch)
    coords, mw, mh = coords_from_masks(mask_dir)
    coords_str = json.dumps(coords)
    sw, sh = int(mw * args.shape_pad), int(mh * args.shape_pad)
    print(f"{len(coords)} точек, старт {coords[0]} финиш {coords[-1]}, шейп {sw}x{sh}")
    if len(coords) != n_frames:
        print(f"⚠ точек {len(coords)} != кадров {n_frames} — проверь!")
    if args.dry_run:
        out = os.path.join(DL, f"PATH_coords_{tag}.txt")
        open(out, "w").write(coords_str)
        print(f"dry-run: координаты -> {out}")
        return

    # 2. загрузка ассетов
    print("загрузка на RunningHub…")
    video_name = upload(base, key, args.video, "video")
    audio_name = upload(base, key, args.audio, "audio")

    # 3. nodeInfoList из конфига (nodeId=0 = пропустить)
    values = {"coords": coords_str, "video": video_name, "audio": audio_name,
              "shape_width": str(sw), "shape_height": str(sh)}
    node_info = []
    for slot, spec in cfg["nodes"].items():
        if spec["nodeId"]:
            node_info.append({"nodeId": spec["nodeId"], "fieldName": spec["fieldName"],
                              "fieldValue": values[slot]})
    print("nodeInfoList:", json.dumps(
        [{**n, "fieldValue": n["fieldValue"][:50] + "…" if len(n["fieldValue"]) > 50
          else n["fieldValue"]} for n in node_info], ensure_ascii=False))

    # 4. запуск
    j = api(base, "/task/openapi/create",
            {"workflowId": cfg["workflow_id"], "apiKey": key, "nodeInfoList": node_info})
    if j.get("code") != 0:
        sys.exit(f"create: API code {j.get('code')}: {j.get('msg')}")
    task_id = j["data"]["taskId"]
    print(f"задача {task_id} запущена, жду…")

    # 5. поллинг (code 0 + список = готово)
    t0 = time.time()
    while True:
        time.sleep(15)
        j = api(base, "/task/openapi/outputs", {"taskId": task_id, "apiKey": key})
        code, msg, data = j.get("code"), j.get("msg", ""), j.get("data")
        if code == 0 and isinstance(data, list) and data:
            break
        if "fail" in msg.lower() or "error" in msg.lower():
            sys.exit(f"задача упала: code {code}: {msg}")
        el = int(time.time() - t0)
        print(f"  {el}с: code {code} {msg}")
        if el > 3600:
            sys.exit("таймаут 1ч")

    # 6. скачивание
    for i, out in enumerate(data):
        url = out.get("fileUrl")
        if not url:
            continue
        ext = os.path.splitext(url.split("?")[0])[1] or ".mp4"
        dst = os.path.join(DL, f"RH_{tag}_{i}{ext}")
        with requests.get(url, stream=True, timeout=600) as r:
            r.raise_for_status()
            with open(dst, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        print(f"результат -> {dst}")


if __name__ == "__main__":
    main()
