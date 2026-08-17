#!/usr/bin/env python3
"""Композит: оригинал везде, генерация только вокруг цели.

Зачем. Гейт правит аудио-аттеншен, но кадр движок пересобирает целиком, поэтому
нетаргетные люди дрейфуют (седеющий мужик, лишний стакан у соседки). Удержать их
внутри сэмплера нечем: differential diffusion в nodes_sampler.py:1716 выключен
условием `not multitalk_sampling`. Значит держим их снаружи — берём их пиксели
из исходника.

Замеряет три вещи:
  collateral вне цели - должен упасть в ноль (по построению)
  шов на границе     - скачок яркости на кольце вокруг маски против того же
                       кольца в исходнике; если генерация увела тон, вылезет тут
  рот                - артикуляция внутри маски не должна пострадать
"""
import cv2, glob, numpy as np, subprocess, sys

W, H, N = 832, 480, 233
SRC = "/home/nikitalisin/comfyui/ComfyUI/input/7669000-uhd_3840_2160_25fps.mp4"
CROP_X, CROP_W = 48, 3744
GENS = {"ss3": "pickface_7669_obj2_00001", "ss4": "AB_ss4_00001",
        "ss5": "AB_ss5_00001"}
WHICH = sys.argv[3] if len(sys.argv) > 3 else "ss4"
GEN = f"/home/nikitalisin/comfyui/ComfyUI/output/{GENS[WHICH]}.mp4"
MASKS = "/home/nikitalisin/Downloads/keyframe_mask/7669_glasses_240/mask_*.png"
MOUTH = "/home/nikitalisin/Downloads/keyframe_mask/7669_mouth_masks/mask_*.png"
DST = f"/home/nikitalisin/Downloads/CMP_composite_{WHICH}.mp4"
FF = ("/home/nikitalisin/.cache/uv/archive-v0/Buz51dcwr96C4wTxXXegn/"
      "imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2")

DILATE = int(sys.argv[1]) if len(sys.argv) > 1 else 24   # запас на смещение головы
FEATHER = int(sys.argv[2]) if len(sys.argv) > 2 else 17  # ширина растушёвки, нечётная


def frames(path, src=False, n=N):
    c = cv2.VideoCapture(path)
    F = []
    for _ in range(n):
        ok, f = c.read()
        if not ok:
            break
        if src:
            f = f[:, CROP_X:CROP_X + CROP_W]
        if (f.shape[1], f.shape[0]) != (W, H):
            f = cv2.resize(f, (W, H))
        F.append(f)
    c.release()
    return F


def masks(pattern, n):
    ps = sorted(glob.glob(pattern))
    return [cv2.imread(ps[min(i, len(ps) - 1)], 0) > 127 for i in range(n)]


S, G = frames(SRC, True), frames(GEN)
n = min(len(S), len(G))
M = masks(MASKS, n)
MO = masks(MOUTH, n)

k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (DILATE * 2 + 1,) * 2)


def tone_fit(gen, src, sel):
    """Покадровое усиление+сдвиг по каналу, подобранное ВНЕ цели.

    Генерация поднимает общую экспозицию и теплоту кадра, поэтому вставленное
    лицо светится ярче окружения. Снаружи маски у обоих кадров одно и то же
    содержимое, значит там честно ловится именно тоновый сдвиг, а не сюжет.
    """
    out = np.empty_like(gen, dtype=np.float32)
    for c in range(3):
        g, s = gen[..., c][sel], src[..., c][sel]
        gs = g.std()
        gain = (s.std() / gs) if gs > 1e-3 else 1.0
        gain = float(np.clip(gain, 0.8, 1.25))
        out[..., c] = (gen[..., c] - g.mean()) * gain + s.mean()
    return np.clip(out, 0, 255)


alphas, comp = [], []
for i in range(n):
    a = cv2.GaussianBlur(cv2.dilate(M[i].astype(np.float32), k),
                         (FEATHER, FEATHER), 0)[..., None]
    alphas.append(a)
    g = tone_fit(G[i].astype(np.float32), S[i].astype(np.float32), a[..., 0] == 0)
    comp.append((S[i] * (1 - a) + g * a).astype(np.uint8))

gray = lambda F: [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32) for f in F]
SG, GG, CG = gray(S), gray(G), gray(comp)

# «вне цели» = там, где альфа нулевая: эти пиксели обязаны совпасть с исходником
outside = np.stack([(a[..., 0] == 0) for a in alphas])
# кольцо вокруг маски - зона, где шов и вылезает
ring = np.stack([(cv2.dilate(M[i].astype(np.uint8), k, iterations=2) > 0)
                 & (cv2.dilate(M[i].astype(np.uint8), k) == 0) for i in range(n)])
mouth = np.stack(MO)


def dev(F, sel):
    return float(np.mean([np.abs(F[i] - SG[i])[sel[i]].mean() for i in range(n)]))


def motion(F, sel):
    return float(np.mean([np.abs(F[i] - F[i - 1])[sel[i]].mean() for i in range(1, n)]))


print(f"dilate={DILATE} feather={FEATHER}, маска цели покрывает "
      f"{100 * np.mean([a.mean() for a in alphas]):.1f}% кадра\n")
print("%-12s%14s%12s%14s" % ("", "вне цели", "кольцо", "рот: движение"))
for name, F in (("генерация", GG), ("композит", CG)):
    print("%-12s%14.2f%12.2f%13.2fx"
          % (name, dev(F, outside), dev(F, ring), motion(F, mouth) / motion(SG, mouth)))

wr = cv2.VideoWriter("/tmp/_comp.mp4", cv2.VideoWriter_fourcc(*"mp4v"), 25, (W, H))
for f in comp:
    wr.write(f)
wr.release()
subprocess.run([FF, "-y", "-v", "error", "-i", "/tmp/_comp.mp4",
                "-i", GEN.replace(".mp4", "-audio.mp4"),
                "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "16",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", DST], check=True)
print("\nwritten", DST)
