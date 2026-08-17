#!/usr/bin/env python3
"""Цвет и экспозиция целиком: не сломал ли add_noise_to_samples=OFF картинку."""
import cv2, numpy as np, os
W, H = 832, 480
OD = "/home/nikitalisin/Downloads/keyframe_mask/_who"
SRC = "/home/nikitalisin/comfyui/ComfyUI/input/black_eminem_src.mp4"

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

RUNS = [("ИСХОДНИК", SRC, True),
        ("D гейт ВЫКЛ шум ВКЛ", "/home/nikitalisin/comfyui/ComfyUI/output/seamtest_nogate_00001-audio.mp4", False),
        ("E гейт ВКЛ шум ВКЛ", "/home/nikitalisin/comfyui/ComfyUI/output/seamtest_maskfix_00001-audio.mp4", False),
        ("F гейт ВКЛ шум ВЫКЛ", "/home/nikitalisin/comfyui/ComfyUI/output/seamtest_nonoise_00001-audio.mp4", False)]

print(f"{'прогон':24s} {'B':>7s} {'G':>7s} {'R':>7s}   {'яркость':>8s}  красный/синий")
tiles = []
for label, fn, is_src in RUNS:
    F = load(fn, is_src)
    a = np.stack([f.astype(np.float32) for f in F[:117]])
    b, g, r = a[..., 0].mean(), a[..., 1].mean(), a[..., 2].mean()
    print(f"{label:24s} {b:7.2f} {g:7.2f} {r:7.2f}   {a.mean():8.2f}  {r/max(b,1e-6):.2f}")
    t = F[40].copy()
    cv2.putText(t, label, (10, 34), 0, 0.8, (255, 255, 255), 2)
    tiles.append(cv2.resize(t, (W // 2, H // 2)))
grid = np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])])
cv2.imwrite(f"{OD}/color_check.png", grid)
print(f"\n-> {OD}/color_check.png")
