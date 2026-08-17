#!/usr/bin/env python3
"""Что такое шов: шаг яркости/цвета или структурный скачок + сдвиг по времени?

Для каждого многооконного прогона:
  d[i]   — межкадровая разница (структура)
  g[i]   — шаг средней яркости (цвет)
  lag[i] — на сколько кадров исходника похож кадр i (детект дрейфа v2v-гайданса)
"""
import cv2, numpy as np, sys

SRC = "/home/nikitalisin/comfyui/ComfyUI/input/black_eminem_src.mp4"
W, H = 832, 480

def crop_like(fr):
    h, w = fr.shape[:2]
    nw = int(round(w * H / h)); r = cv2.resize(fr, (nw, H))
    x0 = max(0, (nw - W) // 2); return r[:, x0:x0 + W]

def frames(path, is_src=False, cap_n=None):
    cap = cv2.VideoCapture(path); out = []
    while True:
        ok, fr = cap.read()
        if not ok: break
        out.append(crop_like(fr) if is_src else (cv2.resize(fr, (W, H)) if (fr.shape[1], fr.shape[0]) != (W, H) else fr))
        if cap_n and len(out) >= cap_n: break
    cap.release(); return out

S = [f.astype(np.float32) for f in frames(SRC, True, 200)]

RUNS = [
    ("seam81      win=81 motion=56 adv=25 (25%4=1)", "black_eminem_seam81_00001-audio.mp4",      81, 25),
    ("seam81sharp win=81 motion=5  adv=76 (76%4=0)", "black_eminem_seam81sharp_00001-audio.mp4", 81, 76),
    ("seamfix     win=81 motion=56 adv=25 +colormatch hm", "black_eminem_seamfix_00001-audio.mp4", 81, 25),
    ("ss2_120     win=245 -> ОДНО окно (контроль)",  "black_eminem_ss2_120_00001-audio.mp4",    999, 999),
]

for label, fn, first, adv in RUNS:
    G = [f.astype(np.float32) for f in frames(f"/home/nikitalisin/comfyui/ComfyUI/output/{fn}")]
    n = len(G)
    d = [np.abs(G[i] - G[i - 1]).mean() for i in range(1, n)]
    g = [abs(G[i].mean() - G[i - 1].mean()) for i in range(1, n)]
    med_d, med_g = np.median(d), np.median(g)
    bounds = [b for b in range(first, n, adv)] if adv < 900 else []
    print(f"\n=== {label}   кадров={n}")
    print(f"    фон: медиана межкадровой d={med_d:.2f}, шага яркости g={med_g:.3f}")
    top = np.argsort(d)[-4:][::-1]
    print(f"    пики d: " + ", ".join(f"кадр {int(t)+1}: {d[t]:.2f} (x{d[t]/med_d:.1f})" for t in top))
    for b in bounds:
        if 1 <= b < n:
            print(f"    ГРАНИЦА окна на кадре {b}:  d={d[b-1]:.2f} (x{d[b-1]/med_d:.1f} от фона)   "
                  f"шаг яркости={g[b-1]:.3f} (x{g[b-1]/med_g:.1f})")

    # дрейф: для каждого 10-го кадра ищем наиболее похожий кадр исходника в окне +-6
    if len(S) > 60:
        print("    лаг относительно исходника (кадр: best_match-кадр):", end=" ")
        outp = []
        for i in range(0, min(n, len(S) - 8), 15):
            best, bj = 1e9, i
            for j in range(max(0, i - 6), min(len(S), i + 7)):
                v = np.abs(G[i] - S[j]).mean()
                if v < best: best, bj = v, j
            outp.append(f"{i}:{bj-i:+d}")
        print(" ".join(outp))
