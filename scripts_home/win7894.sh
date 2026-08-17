#!/bin/bash
FFM=/home/nikitalisin/miniconda3/envs/sage310/lib/python3.10/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2
PY=/home/nikitalisin/miniconda3/envs/sage310/bin/python
SRC=/home/nikitalisin/comfyui/ComfyUI/input/7894102-uhd_4096_2160_25fps.mp4
OUT=/home/nikitalisin/ab_frames
for f in 0 56 112 168; do
  "$FFM" -y -loglevel error -i "$SRC" -vf "select=eq(n\,$f),scale=832:480" -frames:v 1 "$OUT/y$f.png"
done
$PY - <<'PY'
from PIL import Image, ImageDraw
for f in (0,56,112,168):
    im=Image.open(f'/home/nikitalisin/ab_frames/y{f}.png').convert('RGB').resize((1664,960)); dr=ImageDraw.Draw(im)
    for x in range(0,832,50):
        X=x*2; major=(x%100==0)
        dr.line([(X,0),(X,960)],fill=(0,255,255) if major else (0,110,110),width=1)
        if major: dr.text((X+2,2),str(x),fill=(0,255,255))
    for y in range(0,480,50):
        Y=y*2; major=(y%100==0)
        dr.line([(0,Y),(1664,Y)],fill=(255,255,0) if major else (110,110,0),width=1)
        if major: dr.text((2,Y+2),str(y),fill=(255,255,0))
    im.save(f'/home/nikitalisin/ab_frames/y{f}_big.png'); print('big',f)
PY
