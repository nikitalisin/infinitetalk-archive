#!/usr/bin/env python3
"""Абсолютные величины скачка + жив ли липсинк (двигается ли рот)."""
import cv2, numpy as np, glob, os
W, H = 832, 480
B = 81
MD = "/home/nikitalisin/comfyui/ComfyUI/input/masks_black_eminem_120"
SRC = "/home/nikitalisin/comfyui/ComfyUI/input/black_eminem_src.mp4"

MF = sorted(glob.glob(f"{MD}/mask_*.png"))
def load(fn, is_src=False):
    cap = cv2.VideoCapture(fn); F = []
    while True:
        ok, fr = cap.read()
        if not ok: break
        if is_src:
            h, w = fr.shape[:2]; nw = int(round(w * H / h)); r = cv2.resize(fr, (nw, H))
            x0 = max(0, (nw - W) // 2); fr = r[:, x0:x0 + W]
        elif (fr.shape[1], fr.shape[0]) != (W, H):
            fr = cv2.resize(fr, (W, H))
        F.append(fr.astype(np.float32))
    cap.release(); return F

S = load(SRC, True)
RUNS = [("E  гейт, шум ВКЛ",  "seamtest_maskfix_00001-audio.mp4"),
        ("F  гейт, шум ВЫКЛ", "seamtest_nonoise_00001-audio.mp4"),
        ("D  без гейта",      "seamtest_nogate_00001-audio.mp4")]

print(f"{'прогон':22s} {'фон':>6s} {'скачок f81':>11s} {'вне маски':>10s} | "
      f"{'движение рта':>13s} {'отличие от исходника':>21s}")
for label, fn in RUNS:
    G = load(f"/home/nikitalisin/comfyui/ComfyUI/output/{fn}")
    n = min(len(G), len(S), len(MF))
    base = np.mean([np.abs(G[i] - G[i-1]).mean() for i in range(60, 79)])
    d81 = np.abs(G[B] - G[B-1]).mean()
    m = cv2.resize(cv2.imread(MF[B], 0), (W, H))
    msk = cv2.dilate((m > 127).astype(np.uint8), np.ones((21, 21), np.uint8)) > 0
    d81_out = np.abs(G[B] - G[B-1]).mean(axis=2)[~msk].mean()

    # движение рта: межкадровая разница в НИЖНЕЙ трети маски (зона рта/челюсти)
    mouth_mv = []
    src_dev = []
    for i in range(1, n):
        mm = cv2.resize(cv2.imread(MF[i], 0), (W, H)) > 127
        ys, xs = np.where(mm)
        if len(ys) == 0: continue
        y1 = int(ys.min() + 0.55 * (ys.max() - ys.min()))
        band = np.zeros((H, W), bool); band[y1:ys.max()+1, xs.min():xs.max()+1] = True
        mouth_mv.append(np.abs(G[i] - G[i-1]).mean(axis=2)[band].mean())
        src_dev.append(np.abs(G[i] - S[i]).mean(axis=2)[band].mean())
    print(f"{label:22s} {base:6.2f} {d81:11.2f} {d81_out:10.2f} | "
          f"{np.mean(mouth_mv):13.2f} {np.mean(src_dev):21.2f}")

print("\nдвижение рта = межкадровая разница в нижней части маски (0 = рот не шевелится)")
print("отличие от исходника в зоне рта (0 = движок вообще не тронул рот, липсинка нет)")
