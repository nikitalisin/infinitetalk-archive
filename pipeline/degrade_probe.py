#!/usr/bin/env python3
"""Второе окно деградирует целиком или ломается один кадр на стыке?
Меряем контраст (std), яркость, резкость (дисперсия лапласиана) по кадрам —
для всего кадра и отдельно для зоны маски (то, что мы реально забираем в композит).
"""
import cv2, numpy as np, glob

MD = "/home/nikitalisin/comfyui/ComfyUI/input/masks_black_eminem_120"
W, H = 832, 480
RUNS = [("seamfix     win=81 motion=56 (3 окна)", "black_eminem_seamfix_00001-audio.mp4", [81, 106]),
        ("seam81sharp win=81 motion=5  (2 окна)", "black_eminem_seam81sharp_00001-audio.mp4", [81]),
        ("ss2_120     win=245 (1 окно, ЭТАЛОН)", "black_eminem_ss2_120_00001-audio.mp4", []),
        ("ТЕСТ A: Single + win81/motion9", "seamtest_single_00001-audio.mp4", [81]),
        ("ТЕСТ B: то же + IT_MOTION_SOURCE=source_latent", "seamtest_srclatent_00001-audio.mp4", [81]),
        ("ТЕСТ C: то же + IT_MOTION_SOURCE=prev_latent", "seamtest_prevlatent_00001-audio.mp4", [81])]

MF = sorted(glob.glob(f"{MD}/mask_*.png"))
ker = np.ones((21, 21), np.uint8)
MASKS = []
for f in MF:
    m = cv2.resize(cv2.imread(f, 0), (W, H))
    MASKS.append(cv2.dilate((m > 127).astype(np.uint8), ker) > 0)

import os
for label, fn, bounds in RUNS:
    path = f"/home/nikitalisin/comfyui/ComfyUI/output/{fn}"
    if not os.path.exists(path):
        print(f"\n=== {label}: ещё не прогнан ({fn})")
        continue
    cap = cv2.VideoCapture(path)
    rows = []
    i = 0
    while True:
        ok, fr = cap.read()
        if not ok: break
        if (fr.shape[1], fr.shape[0]) != (W, H): fr = cv2.resize(fr, (W, H))
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32)
        m = MASKS[min(i, len(MASKS) - 1)]
        lap = cv2.Laplacian(g, cv2.CV_32F)
        rows.append((g.mean(), g.std(), lap.var(), g[m].std(), lap[m].var()))
        i += 1
    cap.release()
    a = np.array(rows)
    print(f"\n=== {label}  кадров={len(a)}   границы окон: {bounds}")
    print("  кадр |  ярк  | контраст | резкость | контраст_маски | резкость_маски")
    for j in range(0, len(a), 5):
        mark = "  <== ГРАНИЦА" if any(abs(j - b) <= 2 for b in bounds) else ""
        print(f"  {j:4d} | {a[j,0]:5.1f} | {a[j,1]:7.2f}  | {a[j,2]:7.0f}  | {a[j,3]:12.2f}   | {a[j,4]:9.0f}{mark}")
    if bounds:
        for b in bounds:
            pre = a[max(0,b-6):b].mean(0); post = a[b:b+6].mean(0)
            print(f"  граница {b}: контраст {pre[1]:.2f} -> {post[1]:.2f} ({100*(post[1]/pre[1]-1):+.1f}%), "
                  f"резкость {pre[2]:.0f} -> {post[2]:.0f} ({100*(post[2]/pre[2]-1):+.1f}%), "
                  f"резкость_маски {pre[4]:.0f} -> {post[4]:.0f} ({100*(post[4]/pre[4]-1):+.1f}%)")
