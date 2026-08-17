#!/usr/bin/env python3
"""Открывает ли рот СОСЕД: раскадровка его лица в исходнике / без гейта / с гейтом."""
import cv2, numpy as np, os
W, H = 832, 480
OD = "/home/nikitalisin/Downloads/keyframe_mask/_who"
os.makedirs(OD, exist_ok=True)
SRC = "/home/nikitalisin/comfyui/ComfyUI/input/black_eminem_src.mp4"
IDX = [10, 20, 30, 40, 50, 60, 70, 90, 100, 110]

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
        F.append(fr)
    cap.release(); return F

SEQ = [("ИСХОДНИК", load(SRC, True)),
       ("D без гейта", load("/home/nikitalisin/comfyui/ComfyUI/output/seamtest_nogate_00001-audio.mp4")),
       ("F с гейтом", load("/home/nikitalisin/comfyui/ComfyUI/output/seamtest_nonoise_00001-audio.mp4"))]

for zone_name, (x1, y1, x2, y2) in [("sosed_ochki", (400, 90, 505, 225)),
                                    ("cel_target",  (250, 90, 400, 245))]:
    rows = []
    for label, F in SEQ:
        tiles = []
        for i in IDX:
            if i >= len(F): continue
            crop = cv2.resize(F[i][y1:y2, x1:x2], ((x2 - x1) * 3, (y2 - y1) * 3), interpolation=cv2.INTER_LANCZOS4)
            cv2.putText(crop, f"f{i}", (6, 22), 0, 0.6, (0, 255, 0), 2)
            tiles.append(crop)
        row = np.hstack(tiles)
        cv2.putText(row, label, (8, row.shape[0] - 12), 0, 0.9, (0, 255, 255), 2)
        rows.append(row)
    out = np.vstack(rows)
    p = f"{OD}/montage_{zone_name}.png"
    cv2.imwrite(p, out)
    print("saved", p, out.shape)
