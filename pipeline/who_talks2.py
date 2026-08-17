#!/usr/bin/env python3
"""v2: кто открывает рот при silence vs zero vs без гейта.
Дельта каждого лица относительно исходника (0 = не тронул)."""
import cv2, numpy as np
W, H = 832, 480
SRC = "/home/nikitalisin/comfyui/ComfyUI/input/black_eminem_src.mp4"

FACES = {
    "ЦЕЛЬ (в маске)":       (250, 90, 400, 240),
    "сосед: очки (центр)":  (405, 95, 500, 215),
    "сосед: правый 1":      (690, 60, 780, 190),
    "сосед: правый 2":      (770, 70, 832, 200),
}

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
RUNS = [("SILENCE v2", "gate2_silence_00001-audio.mp4"),
        ("ZERO v2",    "gate2_zero_00001-audio.mp4"),
        ("БЕЗ ГЕЙТА",  "seamtest_nogate_00001-audio.mp4")]

print(f"{'зона':24s}" + "".join(f"{l:>14s}" for l, _ in RUNS))
res = {}
for label, fn in RUNS:
    G = load(f"/home/nikitalisin/comfyui/ComfyUI/output/{fn}")
    n = min(len(G), len(S))
    res[label] = {k: np.mean([np.abs(G[i][y1:y2, x1:x2] - S[i][y1:y2, x1:x2]).mean() for i in range(n)])
                  for k, (x1, y1, x2, y2) in FACES.items()}
for k in FACES:
    print(f"{k:24s}" + "".join(f"{res[l][k]:14.2f}" for l, _ in RUNS))
