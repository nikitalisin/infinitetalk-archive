#!/bin/bash
FFM=/home/nikitalisin/miniconda3/envs/sage310/lib/python3.10/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2
SRC="/mnt/c/Users/NikitaLisin/Documents/Infinite talk/268230_medium.mp4"
echo "exists: $([ -f "$SRC" ] && echo yes || echo NO)"
OUT=/home/nikitalisin/ab_frames
mkdir -p "$OUT"
# frame 56, force exact 832x480 (same as VHS custom_width/height = stretch)
"$FFM" -y -loglevel error -i "$SRC" -vf "select=eq(n\,56),scale=832:480" -frames:v 1 "$OUT/u56.png"
echo "wrote u56.png"
/home/nikitalisin/miniconda3/envs/sage310/bin/python - <<'PY'
from PIL import Image, ImageDraw
im=Image.open('/home/nikitalisin/ab_frames/u56.png').convert('RGB')
dr=ImageDraw.Draw(im)
for x in range(0,832,50):
    c=(0,255,255) if x%100==0 else (0,120,120)
    dr.line([(x,0),(x,480)],fill=c,width=1)
    if x%100==0: dr.text((x+2,2),str(x),fill=(0,255,255))
for y in range(0,480,50):
    c=(255,255,0) if y%100==0 else (120,120,0)
    dr.line([(0,y),(832,y)],fill=c,width=1)
    if y%100==0: dr.text((2,y+2),str(y),fill=(255,255,0))
im.save('/home/nikitalisin/ab_frames/u56_grid.png')
print('wrote u56_grid.png')
PY
