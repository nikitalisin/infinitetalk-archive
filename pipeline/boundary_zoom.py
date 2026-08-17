#!/usr/bin/env python3
"""Крупный план границы окна: покадрово 74..95 для теста A и B + величина шва."""
import cv2, numpy as np
W, H = 832, 480
RUNS = [("A  апстрим (generated)", "seamtest_single_00001-audio.mp4"),
        ("B  source_latent",       "seamtest_srclatent_00001-audio.mp4"),
        ("C  prev_latent",         "seamtest_prevlatent_00001-audio.mp4"),
        ("D  prev_latent БЕЗ ГЕЙТА", "seamtest_nogate_00001-audio.mp4"),
        ("E  prev_latent + ГЕЙТ + фикс маски", "seamtest_maskfix_00001-audio.mp4"),
        ("F  E + add_noise_to_samples=OFF", "seamtest_nonoise_00001-audio.mp4")]

for label, fn in RUNS:
    import os
    if not os.path.exists(f"/home/nikitalisin/comfyui/ComfyUI/output/{fn}"):
        print(f"\n=== {label}: ещё не прогнан"); continue
    cap = cv2.VideoCapture(f"/home/nikitalisin/comfyui/ComfyUI/output/{fn}")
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
