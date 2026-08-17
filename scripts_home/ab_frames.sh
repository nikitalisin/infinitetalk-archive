#!/bin/bash
set -e
FFM=/home/nikitalisin/miniconda3/envs/sage310/lib/python3.10/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2
IN=/home/nikitalisin/comfyui/ComfyUI/input
V=$(find "$IN" -iname '268230_medium.mp4' 2>/dev/null | head -1)
echo "VIDEO=$V"
OUT=/home/nikitalisin/ab_frames
mkdir -p "$OUT"
for f in 0 56 112; do
  "$FFM" -y -loglevel error -i "$V" -vf "select=eq(n\,$f),scale=832:480" -frames:v 1 "$OUT/frame_$f.png"
  echo "wrote frame_$f.png"
done
ls -la "$OUT"
