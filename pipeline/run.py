#!/usr/bin/env python3
"""Рабочий процесс InfiniteTalk + token-gate в одну команду.

Звать интерпретатором kf_venv — в системном python нет cv2/soundfile.

Шаг 1 — увидеть лица с номерами (obj_id):
    ~/kf_venv/bin/python run.py faces --video ~/video/clip.mp4

Шаг 2 — сгенерить липсинк выбранному лицу:
    ~/kf_venv/bin/python run.py gen --video ~/video/clip.mp4 --audio ~/snd/voice.mp3 --obj-id 2

Что делает сам: копирует ассеты в ComfyUI/input, ставит длину клипа в трёх
согласованных местах (frame_load_cap / num_frames / frame_window_size),
шлёт в ComfyUI, ждёт, печатает путь готового mp4.

Конфиг по умолчанию — валидированный 04.08: background=silence, ОДНО окно
(frame_window_size >= кадров клипа), MaskToMouthBand на маске SAM3.
"""
import argparse, json, os, shutil, sys, time, urllib.error, urllib.request, uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wf2api import to_api, subgraph

HOST = "http://127.0.0.1:8188"
COMFY = os.path.expanduser("~/comfyui/ComfyUI")
WF = os.path.join(COMFY, "user/default/workflows/WF_pick_face.json")
INPUT_DIR = os.path.join(COMFY, "input")
OUTPUT_DIR = os.path.join(COMFY, "output")

# id нод в WF_pick_face.json
N_VIDEO, N_AUDIO = "373", "377"
N_MAXFRAMES = "270"          # INTConstant -> frame_load_cap
N_I2V = "192"                # WanVideoImageToVideoMultiTalk.frame_window_size
N_SAMPLER = "128"
N_GATE = "508"               # WanVideoAudioTokenGate
N_BAND = "509"               # MaskToMouthBand
N_SAM_OUT = "503"            # SAM3VideoOutput (obj_id)
N_WAV2VEC = "194"            # MultiTalkWav2VecEmbeds (дорожки + ref_target_masks)
N_FACES_PREVIEW = "510"      # PreviewImage с раскрашенными лицами
N_COMBINE = "131"            # VHS_VideoCombine

WINDOW_LIMIT = 245           # выше этого 3090 не тянет одно окно (см. память)


def probe(path):
    """(кадров, fps) видео. ffprobe в системе нет — читаем через cv2."""
    try:
        import cv2
    except ImportError:
        sys.exit("нет cv2 — запускай через ~/kf_venv/bin/python")
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        return None, None
    frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or None
    fps = cap.get(cv2.CAP_PROP_FPS) or None
    cap.release()
    return frames, fps


def audio_seconds(path):
    try:
        import soundfile as sf
    except ImportError:
        return None
    try:
        info = sf.info(path)
        return info.frames / info.samplerate
    except Exception:
        try:
            import librosa
            return librosa.get_duration(path=path)
        except Exception:
            return None


def stage(path):
    """Скопировать ассет в ComfyUI/input, вернуть имя файла."""
    path = os.path.expanduser(path)
    if not os.path.isfile(path):
        sys.exit(f"нет файла: {path}")
    name = os.path.basename(path)
    dst = os.path.join(INPUT_DIR, name)
    if os.path.abspath(path) != os.path.abspath(dst):
        shutil.copy2(path, dst)
        print(f"[input] {name}")
    return name


def to_window(n):
    """Ближайшее сверху 4k+1 — движок принимает только такие длины окна."""
    return n + ((5 - n % 4) % 4)


def submit(prompt):
    req = urllib.request.Request(
        f"{HOST}/prompt",
        data=json.dumps({"prompt": prompt, "client_id": str(uuid.uuid4())}).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            resp = json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        print("HTTP", e.code)
        try:
            j = json.loads(body)
            for nid, err in j.get("node_errors", {}).items():
                details = "; ".join(x["details"] for x in err.get("errors", []))
                print(f"  нода {nid} {err.get('class_type')}: {details}")
            if not j.get("node_errors"):
                print(json.dumps(j, ensure_ascii=False)[:1500])
        except Exception:
            print(body[:1500])
        sys.exit(1)
    if resp.get("node_errors"):
        print("node_errors:", resp["node_errors"])
    return resp["prompt_id"]


def wait(prompt_id, poll=5):
    t0 = time.time()
    last = ""
    while True:
        try:
            with urllib.request.urlopen(f"{HOST}/history/{prompt_id}", timeout=15) as r:
                hist = json.loads(r.read())
        except Exception:
            hist = {}
        if prompt_id in hist:
            h = hist[prompt_id]
            status = h.get("status", {})
            if status.get("status_str") == "error":
                for m in status.get("messages", []):
                    if m[0] == "execution_error":
                        d = m[1]
                        sys.exit(f"ОШИБКА в ноде {d.get('node_id')} {d.get('node_type')}: "
                                 f"{d.get('exception_message')}")
                sys.exit("ОШИБКА выполнения (подробности в логе ComfyUI)")
            return h.get("outputs", {})
        try:
            with urllib.request.urlopen(f"{HOST}/prompt", timeout=10) as r:
                q = json.loads(r.read()).get("exec_info", {}).get("queue_remaining", "?")
        except Exception:
            q = "?"
        line = f"\r  считает… {int(time.time()-t0)}с, в очереди {q}   "
        if line != last:
            sys.stdout.write(line)
            sys.stdout.flush()
            last = line
        time.sleep(poll)


def collect(outputs):
    """Пути готовых файлов. Превью из temp отбрасываем — это мусор просмотра."""
    files, temp = [], 0
    for nid, out in outputs.items():
        for key in ("images", "gifs", "videos", "audio"):
            for f in out.get(key, []) or []:
                if f.get("type", "output") != "output":
                    temp += 1
                    continue
                files.append(os.path.join(OUTPUT_DIR, f.get("subfolder", ""), f["filename"]))
    if temp:
        print(f"\n({temp} превью в temp — не показываю)")
    return files


def load_prompt():
    if not os.path.isfile(WF):
        sys.exit(f"нет воркфлоу: {WF}")
    with open(WF, encoding="utf-8") as f:
        return to_api(json.load(f))


def cmd_faces(a):
    video = stage(a.video)
    frames, fps = probe(os.path.join(INPUT_DIR, video))
    p = load_prompt()
    p[N_VIDEO]["inputs"]["video"] = video
    p[N_MAXFRAMES]["inputs"]["value"] = a.frames or min(frames or 120, 120)
    p[N_SAM_OUT]["inputs"]["plot_all_masks"] = True
    # превью -> файл на диск (иначе осело бы в temp), и только первый кадр:
    # для выбора лица хватает одной картинки, не всей раскладки по кадрам
    p["9001"] = {"class_type": "GetImageRangeFromBatch",
                 "inputs": {"images": p[N_FACES_PREVIEW]["inputs"]["images"],
                            "start_index": 0, "num_frames": 1}}
    p[N_FACES_PREVIEW] = {"class_type": "SaveImage",
                          "inputs": {"images": ["9001", 0], "filename_prefix": "faces"}}
    p = subgraph(p, [N_FACES_PREVIEW])
    print(f"[faces] {video}: {frames} кадров @ {fps:.0f} fps, SAM3 по первым "
          f"{p[N_MAXFRAMES]['inputs']['value']}")
    if a.dry_run:
        print(json.dumps({k: v["class_type"] for k, v in p.items()}, ensure_ascii=False))
        return
    files = collect(wait(submit(p)))
    print("\nномера лиц на картинке:")
    for f in files:
        print(" ", f)
    print(f"\nдальше: ~/kf_venv/bin/python run.py gen --video {a.video} "
          f"--audio ЗВУК.mp3 --obj-id НОМЕР")


def cmd_gen(a):
    video = stage(a.video)
    audio = stage(a.audio)
    vframes, fps = probe(os.path.join(INPUT_DIR, video))
    fps = fps or 25.0
    secs = audio_seconds(os.path.join(INPUT_DIR, audio))
    limit = vframes or 0
    if secs:
        limit = min(limit, int(secs * fps)) if limit else int(secs * fps)
    frames = a.frames or limit
    if not frames:
        sys.exit("не понял длину клипа — задай --frames")

    p = load_prompt()
    p[N_VIDEO]["inputs"]["video"] = video
    p[N_AUDIO]["inputs"]["audio"] = audio
    # длину ставим ТОЛЬКО здесь: num_frames у 194 и frame_rate у 131 приходят
    # по связи от LoadVideo/VideoInfo — записать туда число значит порвать связь
    p[N_MAXFRAMES]["inputs"]["value"] = frames
    p[N_SAM_OUT]["inputs"]["obj_id"] = a.obj_id
    p[N_SAM_OUT]["inputs"]["plot_all_masks"] = False
    p[N_GATE]["inputs"]["background"] = a.background
    p[N_BAND]["inputs"]["mouth_frac"] = a.mouth_frac
    p[N_COMBINE]["inputs"]["filename_prefix"] = a.prefix

    if a.combo:
        # КОМБО (валидировано 08.08): штатное разведение спикеров + наш гейт.
        # С ОДНОЙ дорожкой human_num=1 и multitalk.py уходит в fall-through,
        # где ref_target_masks не читается вообще — поэтому вторая дорожка
        # тишины обязательна, иначе штатный механизм просто выключен.
        p[N_GATE]["inputs"]["mask"] = [N_SAM_OUT, 0]   # голова, не полоска рта:
        # рот = 0.45% кадра, после даунскейла в токены это единицы токенов,
        # гейт душит саму цель (замер: 1.36 против 1.50)
        p["9101"] = {"class_type": "VHS_LoadAudioUpload",
                     "inputs": {"audio": a.silence, "start_time": 0.0, "duration": 0.0}}
        p[N_WAV2VEC]["inputs"]["audio_2"] = ["9101", 0]
        p["9102"] = {"class_type": "MaskFromBatch+",
                     "inputs": {"mask": [N_SAM_OUT, 0], "start": 0, "length": 1}}
        p["9103"] = {"class_type": "InvertMask", "inputs": {"mask": ["9102", 0]}}
        if a.mask_mode == "swapped":
            # ДИАГНОСТИКА: цель и фон местами. Если картинка не изменилась —
            # штатный ref_target_masks в этой связке ни на что не влияет.
            p["9104"] = {"class_type": "MaskBatchMulti",
                         "inputs": {"inputcount": 2, "mask_1": ["9103", 0], "mask_2": ["9102", 0]}}
        else:
            p["9104"] = {"class_type": "MaskBatchMulti",
                         "inputs": {"inputcount": 2, "mask_1": ["9102", 0], "mask_2": ["9103", 0]}}
        if a.mask_mode != "none":
            p[N_WAV2VEC]["inputs"]["ref_target_masks"] = ["9104", 0]
        if a.moving_mask:
            # per-ОКНО маска: каждое окно берёт кадр по своему audio_start_idx,
            # штатное разведение переезжает за движущимся человеком между окнами.
            # Внутри окна оно всё равно статично — движение там ловит только гейт.
            p[N_WAV2VEC]["inputs"]["ref_target_masks_video"] = [N_SAM_OUT, 0]

    window = to_window(frames) if a.window in (None, "auto") else int(a.window)
    if a.window in (None, "auto") and window > WINDOW_LIMIT:
        window = p[N_I2V]["inputs"]["frame_window_size"]
        print(f"! клип {frames} кадров > {WINDOW_LIMIT}: одно окно не влезет в 3090, "
              f"остаюсь на многооконном {window} — стык проверить глазами")
    p[N_I2V]["inputs"]["frame_window_size"] = window

    if a.start_step is not None:
        p[N_SAMPLER]["inputs"]["start_step"] = a.start_step
    if a.seed is not None:
        p[N_SAMPLER]["inputs"]["seed"] = a.seed

    print(f"[gen] {video} + {audio}: {frames} кадров @ {round(fps)} fps, "
          f"лицо obj_id={a.obj_id}, окно {window}, фон {a.background}, "
          f"start_step {p[N_SAMPLER]['inputs']['start_step']}, "
          f"{'КОМБО' if a.combo else 'старый конфиг'}"
          f"{', per-окно маска' if a.combo and a.moving_mask else ''}")
    if a.dry_run:
        for nid in (N_VIDEO, N_AUDIO, N_MAXFRAMES, N_I2V, N_SAM_OUT, N_GATE, N_BAND, N_COMBINE):
            print(" ", nid, p[nid]["class_type"],
                  {k: v for k, v in p[nid]["inputs"].items() if not isinstance(v, list)})
        return
    files = collect(wait(submit(p)))
    print("\nготово:")
    for f in files:
        print(" ", f)


ap = argparse.ArgumentParser(description=__doc__,
                             formatter_class=argparse.RawDescriptionHelpFormatter)
sub = ap.add_subparsers(dest="cmd", required=True)
DRY = dict(action="store_true", help="собрать задание и показать параметры, ничего не запуская")

f = sub.add_parser("faces", help="показать лица с номерами obj_id")
f.add_argument("--video", required=True)
f.add_argument("--frames", type=int, help="сколько кадров скормить SAM3 (по умолчанию 120)")
f.add_argument("--dry-run", **DRY)
f.set_defaults(fn=cmd_faces)

g = sub.add_parser("gen", help="сгенерить липсинк выбранному лицу")
g.add_argument("--video", required=True)
g.add_argument("--audio", required=True)
g.add_argument("--obj-id", type=int, required=True, help="номер лица из шага faces")
g.add_argument("--frames", type=int, help="длина клипа; по умолчанию min(видео, аудио)")
g.add_argument("--window", default="auto", help="frame_window_size: auto = одно окно")
g.add_argument("--start-step", type=int, help="глубина перерисовки лица; больше = бережнее")
g.add_argument("--seed", type=int)
g.add_argument("--background", default="silence", choices=["silence", "zero"],
               help="silence = валидированный конфиг; zero даёт шов между окнами")
g.add_argument("--mouth-frac", type=float, default=0.45,
               help="только для --no-combo: в КОМБО гейт сидит на маске головы")
g.add_argument("--combo", dest="combo", action="store_true", default=True,
               help="КОМБО: две дорожки + ref_target_masks + гейт по голове (по умолчанию)")
g.add_argument("--no-combo", dest="combo", action="store_false",
               help="старый конфиг: одна дорожка, гейт по полоске рта")
g.add_argument("--silence", default="silence.wav", help="файл тишины для второй дорожки")
g.add_argument("--mask-mode", default="normal", choices=["normal", "swapped", "none"],
               help="диагностика штатной маски: swapped = цель и фон местами, "
                    "none = ref_target_masks не подавать вовсе")
g.add_argument("--moving-mask", action="store_true",
               help="подать покадровую маску в ref_target_masks_video (per-окно таргет)")
g.add_argument("--prefix", default="run", help="filename_prefix для результата")
g.add_argument("--dry-run", **DRY)
g.set_defaults(fn=cmd_gen)

args = ap.parse_args()
args.fn(args)
