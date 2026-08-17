#!/bin/bash
FFM=/home/nikitalisin/miniconda3/envs/sage310/lib/python3.10/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2
PY=/home/nikitalisin/miniconda3/envs/sage310/bin/python
SRC=$(find "/mnt/c/Users/NikitaLisin/Downloads" "/mnt/c/Users/NikitaLisin/Documents/Infinite talk" /home/nikitalisin/comfyui/ComfyUI/input -iname '7894102*.mp4' 2>/dev/null | head -1)
echo "VIDEO=$SRC"
[ -z "$SRC" ] && { echo NOT_FOUND; exit 1; }
"$FFM" -hide_banner -i "$SRC" 2>&1 | grep -E 'Duration|Stream.*Video'
echo "in_comfy_input: $(ls /home/nikitalisin/comfyui/ComfyUI/input/7894102* 2>/dev/null || echo NO)"
OUT=/home/nikitalisin/ab_frames
for f in 0 56 112; do
  "$FFM" -y -loglevel error -i "$SRC" -vf "select=eq(n\,$f),scale=832:480" -frames:v 1 "$OUT/x$f.png"
done
$PY - <<'PY'
from PIL import Image, ImageDraw
import os
for f in (0,56,112):
    p=f'/home/nikitalisin/ab_frames/x{f}.png'
    if not os.path.exists(p): print('miss',f); continue
    im=Image.open(p).convert('RGB').resize((1664,960)); dr=ImageDraw.Draw(im)
    for x in range(0,832,50):
        X=x*2; major=(x%100==0)
        dr.line([(X,0),(X,960)],fill=(0,255,255) if major else (0,110,110),width=1)
        if major: dr.text((X+2,2),str(x),fill=(0,255,255))
    for y in range(0,480,50):
        Y=y*2; major=(y%100==0)
        dr.line([(0,Y),(1664,Y)],fill=(255,255,0) if major else (110,110,0),width=1)
        if major: dr.text((2,Y+2),str(y),fill=(255,255,0))
    im.save(f'/home/nikitalisin/ab_frames/x{f}_big.png'); print('big',f)
PY
