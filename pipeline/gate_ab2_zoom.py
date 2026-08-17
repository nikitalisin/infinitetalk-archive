#!/usr/bin/env python3
"""A/B v2: только нода гейтит (апстримная маска отрезана). silence vs zero + nogate эталон."""
import os
import cv2
import numpy as np

W, H = 832, 480
RUNS = [("SILENCE v2 (нода, тишина вне маски)", "gate2_silence_00001-audio.mp4"),
        ("ZERO v2 (нода, жёсткий ноль)",        "gate2_zero_00001-audio.mp4"),
        ("БЕЗ ГЕЙТА (эталон июль)",              "seamtest_nogate_00001-audio.mp4")]

for label, fn in RUNS:
    path = f"/home/nikitalisin/comfyui/ComfyUI/output/{fn}"
    if not os.path.exists(path):
        print(f"\n=== {label}: нет файла"); continue
    cap = cv2.VideoCapture(path)
    F = []
    while True:
        ok, fr = cap.read()
        if not ok: break
        F.append(cv2.resize(fr, (W, H)) if (fr.shape[1], fr.shape[0]) != (W, H) else fr)
    cap.release()
    n = len(F)
    d = [np.abs(F[i].astype(np.float32) - F[i-1].astype(np.float32)).mean() for i in range(1, n)]
    med = float(np.median(d))
    pre  = np.mean([cv2.Laplacian(cv2.cvtColor(F[i], cv2.COLOR_BGR2GRAY).astype(np.float32), cv2.CV_32F).var() for i in range(60, 81)])
    post = np.mean([cv2.Laplacian(cv2.cvtColor(F[i], cv2.COLOR_BGR2GRAY).astype(np.float32), cv2.CV_32F).var() for i in range(88, min(n, 117))])
    print(f"\n=== {label}   кадров={n}   фон={med:.2f}")
    print(f"  скачок на границе (кадры 80-83): {max(d[79:84]):.2f} = x{max(d[79:84])/med:.1f} от фона")
    print(f"  резкость до {pre:.0f} -> после {post:.0f} = {100*post/pre:.0f}%")
    for i in range(79, 86):
        print(f"    кадр {i}: скачок {d[i-1]:6.2f} (x{d[i-1]/med:.1f})" + ("  <== ГРАНИЦА" if i == 81 else ""))
