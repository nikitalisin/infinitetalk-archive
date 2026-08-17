#!/bin/bash
FFM=/home/nikitalisin/miniconda3/envs/sage310/lib/python3.10/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2
PY=/home/nikitalisin/miniconda3/envs/sage310/bin/python
# locate the mp4
CAND=$(find /mnt/c/Users/NikitaLisin/Downloads /home/nikitalisin/comfyui/ComfyUI/input -iname '6278035*uhd*25fps*.mp4' 2>/dev/null | head -1)
echo "VIDEO=$CAND"
[ -z "$CAND" ] && { echo "NOT FOUND - listing candidates:"; find /mnt/c/Users/NikitaLisin/Downloads /home/nikitalisin/comfyui/ComfyUI/input -iname '6278035*' 2>/dev/null; exit 1; }
"$FFM" -hide_banner -i "$CAND" 2>&1 | grep -E 'Duration|Stream.*Video'
echo "in_comfy_input: $(ls /home/nikitalisin/comfyui/ComfyUI/input/6278035* 2>/dev/null || echo NO)"
# extract frames 0, 56, 112 at 832x480 with grid
OUT=/home/nikitalisin/ab_frames
for f in 0 56 112; do
  "$FFM" -y -loglevel error -i "$CAND" -vf "select=eq(n\,$f),scale=832:480" -frames:v 1 "$OUT/n$f.png" 2>/dev/null
done
$PY - <<'PY'
from PIL import Image, ImageDraw
import os
for f in (0,56,112):
    p=f'/home/nikitalisin/ab_frames/n{f}.png'
    if not os.path.exists(p): print('missing',p); continue
    im=Image.open(p).convert('RGB'); dr=ImageDraw.Draw(im)
    for x in range(0,832,50):
        c=(0,255,255) if x%100==0 else (0,110,110)
        dr.line([(x,0),(x,480)],fill=c,width=1)
        if x%100==0: dr.text((x+2,2),str(x),fill=(0,255,255))
    for y in range(0,480,50):
        c=(255,255,0) if y%100==0 else (110,110,0)
        dr.line([(0,y),(832,y)],fill=c,width=1)
        if y%100==0: dr.text((2,y+2),str(y),fill=(255,255,0))
    im.save(f'/home/nikitalisin/ab_frames/n{f}_grid.png'); print('grid n%d'%f)
PY
