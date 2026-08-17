#!/usr/bin/env python3
"""Сетка 2x2 для сравнения глазами: исходник + три значения start_step.

Исходник режется той же геометрией, что и внутри воркфлоу (замерено корреляцией),
иначе половинки поедут друг относительно друга и сравнивать будет нечего.
"""
import subprocess

FF = ("/home/nikitalisin/.cache/uv/archive-v0/Buz51dcwr96C4wTxXXegn/"
      "imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2")
OUTDIR = "/home/nikitalisin/comfyui/ComfyUI/output"
SRC = "/home/nikitalisin/comfyui/ComfyUI/input/7669000-uhd_3840_2160_25fps.mp4"
DST = "/home/nikitalisin/Downloads/CMP_startstep_grid.mp4"
N = 233

CELLS = [
    ("ORIGINAL",     None),
    ("start_step 3", f"{OUTDIR}/pickface_7669_obj2_00001.mp4"),
    ("start_step 4", f"{OUTDIR}/AB_ss4_00001.mp4"),
    ("start_step 5", f"{OUTDIR}/AB_ss5_00001.mp4"),
]

inputs = ["-i", f"{OUTDIR}/pickface_7669_obj2_00001-audio.mp4", "-i", SRC]
fc = [f"[1:v]crop=3744:2160:48:0,scale=832:480,select=lt(n\\,{N}),setpts=PTS-STARTPTS[c0]"]
idx = 2
labels = ["c0"]
for i, (name, path) in enumerate(CELLS[1:], start=1):
    inputs += ["-i", path]
    fc.append(f"[{idx}:v]setpts=PTS-STARTPTS[c{i}]")
    labels.append(f"c{i}")
    idx += 1

fc.append(f"[{labels[0]}][{labels[1]}]hstack=inputs=2[top]")
fc.append(f"[{labels[2]}][{labels[3]}]hstack=inputs=2[bot]")
fc.append("[top][bot]vstack=inputs=2[v]")

cmd = [FF, "-y", "-v", "error", *inputs,
       "-filter_complex", ";".join(fc),
       "-map", "[v]", "-map", "0:a",
       "-c:v", "libx264", "-crf", "18", "-preset", "medium",
       "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", DST]
subprocess.run(cmd, check=True)
print("written", DST)
print("порядок ячеек: слева-сверху по часовой -", ", ".join(n for n, _ in CELLS))
