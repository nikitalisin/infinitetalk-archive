#!/usr/bin/env python3
import cv2, sys
IN = "/mnt/c/Users/NikitaLisin/Documents/Infinite talk/7894102-uhd_4096_2160_25fps.mp4"
OUT = "/home/nikitalisin/Downloads/keyframe_mask/curly_from60.mp4"
START, N = 60, 81
c = cv2.VideoCapture(IN)
W, H = int(c.get(3)), int(c.get(4))
fps = c.get(5) or 25
c.set(1, START)
fourcc = cv2.VideoWriter_fourcc(*"mp4v")
w = cv2.VideoWriter(OUT, fourcc, fps, (W, H))
got = 0
for i in range(N):
    ok, f = c.read()
    if not ok:
        break
    w.write(f); got += 1
w.release(); c.release()
print(f"wrote {got} frames -> {OUT} ({W}x{H} @ {fps})")
