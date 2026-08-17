#!/usr/bin/env python3
"""Длина клипа и аудио для многооконного прогона."""
import cv2, wave, contextlib, subprocess, os

V = "/home/nikitalisin/comfyui/ComfyUI/input/7669000-uhd_3840_2160_25fps.mp4"
A = "/home/nikitalisin/comfyui/ComfyUI/input/black_eminem_snd.mp3"

cap = cv2.VideoCapture(V)
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
fps = cap.get(cv2.CAP_PROP_FPS)
cap.release()
print(f"video: {n} frames @ {fps:.2f} fps = {n/fps:.1f}s")

# длительность mp3 без ffprobe: через mutagen если есть, иначе оценка по битрейту
try:
    from mutagen.mp3 import MP3
    print(f"audio: {MP3(A).info.length:.1f}s")
except Exception as e:
    sz = os.path.getsize(A)
    print(f"audio: mutagen нет ({e}); размер {sz} байт")
