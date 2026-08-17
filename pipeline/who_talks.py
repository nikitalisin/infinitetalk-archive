#!/usr/bin/env python3
"""Кто на самом деле открывает рот: цель или все подряд.
Меряем, насколько движок переписал КАЖДОЕ лицо относительно исходника."""
import cv2, numpy as np, os
W, H = 832, 480
SRC = "/home/nikitalisin/comfyui/ComfyUI/input/black_eminem_src.mp4"
OD = "/home/nikitalisin/Downloads/keyframe_mask/_who"
os.makedirs(OD, exist_ok=True)

# зоны лиц на 832x480 (сняты с кадра; цель = та, что в маске)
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
RUNS = [("D гейт ВЫКЛ шум ВКЛ", "seamtest_nogate_00001-audio.mp4"),
        ("E гейт ВКЛ шум ВКЛ",  "seamtest_maskfix_00001-audio.mp4"),
        ("F гейт ВКЛ шум ВЫКЛ", "seamtest_nonoise_00001-audio.mp4")]

print(f"{'зона':24s}" + "".join(f"{l:>21s}" for l, _ in RUNS))
print("насколько движок переписал лицо относительно исходника (0 = не тронул)")
res = {}
for label, fn in RUNS:
    G = load(f"/home/nikitalisin/comfyui/ComfyUI/output/{fn}")
    n = min(len(G), len(S))
    res[label] = {k: np.mean([np.abs(G[i][y1:y2, x1:x2] - S[i][y1:y2, x1:x2]).mean() for i in range(n)])
                  for k, (x1, y1, x2, y2) in FACES.items()}
    ref = G[40].copy()
    for k, (x1, y1, x2, y2) in FACES.items():
        col = (0, 255, 0) if "ЦЕЛЬ" in k else (0, 165, 255)
        cv2.rectangle(ref, (x1, y1), (x2, y2), col, 2)
    cv2.imwrite(f"{OD}/zones_{label.split()[0]}.png", ref)

for k in FACES:
    print(f"{k:24s}" + "".join(f"{res[l][k]:21.2f}" for l, _ in RUNS))
print(f"\nзоны отрисованы -> {OD}/zones_D.png (зелёный = цель, оранжевый = соседи)")
