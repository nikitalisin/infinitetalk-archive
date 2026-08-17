#!/usr/bin/env python3
"""A/B гейта: background=silence vs zero. Та же метрика, что boundary_zoom.py."""
import os
import cv2
import numpy as np

W, H = 832, 480
RUNS = [("SILENCE (encoded_silence вне маски)", "gate_silence_00001-audio.mp4"),
        ("ZERO (жёсткий ноль вне маски)",       "gate_zero_00001-audio.mp4")]

for label, fn in RUNS:
    path = f"/home/nikitalisin/comfyui/ComfyUI/output/{fn}"
    if not os.path.exists(path):
        print(f"\n=== {label}: ещё не прогнан"); continue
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
    print(f"\n=== {label}   кадров={n}   фон межкадровой разницы={med:.2f}")
    print("  кадр |  ярк  | контраст | резкость | скачок от пред.кадра")
    for i in range(74, min(96, n)):
        g = cv2.cvtColor(F[i], cv2.COLOR_BGR2GRAY).astype(np.float32)
        mark = "  <== ГРАНИЦА" if i == 81 else ""
        print(f"  {i:4d} | {g.mean():5.1f} | {g.std():7.2f}  | {cv2.Laplacian(g, cv2.CV_32F).var():7.0f}  | "
              f"{d[i-1]:6.2f} (x{d[i-1]/med:.1f}){mark}")
    pre  = np.mean([cv2.Laplacian(cv2.cvtColor(F[i], cv2.COLOR_BGR2GRAY).astype(np.float32), cv2.CV_32F).var() for i in range(60, 81)])
    post = np.mean([cv2.Laplacian(cv2.cvtColor(F[i], cv2.COLOR_BGR2GRAY).astype(np.float32), cv2.CV_32F).var() for i in range(88, min(n, 117))])
    print(f"  ИТОГ: резкость до границы {pre:.0f} -> после (кадры 88+) {post:.0f}  = {100*post/pre:.0f}% восстановления")
    print(f"        пик скачка на границе: x{max(d[79:84])/med:.1f} от фона")
