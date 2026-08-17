#!/bin/bash
# Extract evaluation frames from the generated mp4 at within-window and seam points.
FFM=/home/nikitalisin/miniconda3/envs/sage310/lib/python3.10/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2
OUTDIR=/home/nikitalisin/comfyui/ComfyUI/output
# newest mp4 with our prefix
V=$(ls -t "$OUTDIR"/PERWINDOW_B_150_UI*.mp4 2>/dev/null | head -1)
echo "GEN_VIDEO=$V"
[ -z "$V" ] && { echo "no output mp4 found"; ls -t "$OUTDIR"/*.mp4 2>/dev/null | head; exit 1; }
E=/home/nikitalisin/ab_eval; mkdir -p "$E"; rm -f "$E"/*.png
# frames: mid of each window + both sides of each seam (56,112)
for f in 25 50 54 58 80 108 114 135 148; do
  "$FFM" -y -loglevel error -i "$V" -vf "select=eq(n\,$f)" -frames:v 1 "$E/g_$f.png"
done
ls "$E"
