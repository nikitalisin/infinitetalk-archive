#!/usr/bin/env python3
"""Тональная ступенька у стокового generated-прогона."""
import cv2
import numpy as np

W, H = 832, 480
p = '/home/nikitalisin/comfyui/ComfyUI/output/seam81_generated_00001-audio.mp4'
cap = cv2.VideoCapture(p)
F = []
i = 0
while True:
    ok, fr = cap.read()
    if not ok or i > 90:
        break
    if (fr.shape[1], fr.shape[0]) != (W, H):
        fr = cv2.resize(fr, (W, H))
    F.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32))
    i += 1
cap.release()

def st(i):
    return F[i].mean(), F[i].std(), cv2.Laplacian(F[i], cv2.CV_32F).var()

b0, c0, s0 = st(80)
b1, c1, s1 = st(81)
c5 = F[85].std()
print(f'2 окна generated (сток):  Δярк {b1-b0:+.2f}  Δконтр {c1-c0:+.2f}  '
      f'Δрезк {s1-s0:+.1f} | дрейф контр {c5-c0:+.2f}')
for i in range(78, 87):
    b, c, s = st(i)
    print(f'  кадр {i}: ярк {b:6.2f} контр {c:6.2f} резк {s:7.1f}' + ('  <== ГРАНИЦА' if i == 81 else ''))
