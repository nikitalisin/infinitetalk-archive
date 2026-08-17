#!/bin/bash
FFM=/home/nikitalisin/miniconda3/envs/sage310/lib/python3.10/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2
PY=/home/nikitalisin/miniconda3/envs/sage310/bin/python
SRC=/home/nikitalisin/comfyui/ComfyUI/input/7894102-uhd_4096_2160_25fps.mp4
OUT=/home/nikitalisin/ab_frames
"$FFM" -y -loglevel error -i "$SRC" -vf "select=eq(n\,116),scale=832:480" -frames:v 1 "$OUT/o116.png"
$PY - <<'PY'
from PIL import Image, ImageDraw
base=Image.open('/home/nikitalisin/ab_frames/o116.png').convert('RGB'); W,H=base.size
# full grid
g=base.copy(); dg=ImageDraw.Draw(g)
for x in range(0,W,50):
    dg.line([(x,0),(x,H)],fill=(0,255,255),width=1); dg.text((x+1,1),str(x),fill=(0,255,255))
for y in range(0,H,50):
    dg.line([(0,y),(W,y)],fill=(255,255,0),width=1); dg.text((1,y+1),str(y),fill=(255,255,0))
g.resize((W*2,H*2)).save('/home/nikitalisin/ab_frames/o116_full.png')
# zoom her region
x0,y0,x1,y1=460,280,700,480; sc=4
crop=base.crop((x0,y0,x1,y1)).resize(((x1-x0)*sc,(y1-y0)*sc)); dr=ImageDraw.Draw(crop)
for gx in range(x0,x1,20):
    X=(gx-x0)*sc; dr.line([(X,0),(X,crop.height)],fill=(0,200,200),width=1); dr.text((X+1,1),str(gx),fill=(0,255,255))
for gy in range(y0,y1,20):
    Y=(gy-y0)*sc; dr.line([(0,Y),(crop.width,Y)],fill=(180,180,0),width=1); dr.text((1,Y+1),str(gy),fill=(255,255,0))
crop.save('/home/nikitalisin/ab_frames/o116_zoom.png')
print('ok')
PY
