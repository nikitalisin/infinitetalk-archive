#!/bin/bash
PY=/home/nikitalisin/miniconda3/envs/sage310/bin/python
J=$(find /mnt/c/Users/NikitaLisin/Downloads /home/nikitalisin/comfyui -iname 'SAM_perframe_composite_268230.json' 2>/dev/null | head -1)
echo "JSON=$J"
$PY - "$J" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
nodes=d['nodes']
print('total nodes', len(nodes))
import collections
c=collections.Counter(n['type'] for n in nodes)
for t,k in c.most_common():
    print(f'  {k:2} {t}')
print('--- key nodes ---')
for n in nodes:
    t=n['type']
    if any(k in t for k in ('MultiTalkWav2Vec','LoadVideo','LoadAudio','WanVideoSampler','ImageToVideoMultiTalk','VideoCombine')):
        print(f"#{n['id']} {t} title='{n.get('title','')}' wv={str(n.get('widgets_values'))[:90]}")
PY
# bigger grids
$PY - <<'PY'
from PIL import Image, ImageDraw
for f in (0,56,112):
    p=f'/home/nikitalisin/ab_frames/n{f}.png'
    im=Image.open(p).convert('RGB').resize((1664,960))
    dr=ImageDraw.Draw(im)
    for x in range(0,832,50):
        X=x*2; c=(0,255,255) if x%100==0 else (0,120,120)
        dr.line([(X,0),(X,960)],fill=c,width=1)
        if x%100==0: dr.text((X+2,2),str(x),fill=(0,255,255))
    for y in range(0,480,50):
        Y=y*2; c=(255,255,0) if y%100==0 else (120,120,0)
        dr.line([(0,Y),(1664,Y)],fill=c,width=1)
        if y%100==0: dr.text((2,Y+2),str(y),fill=(255,255,0))
    im.save(f'/home/nikitalisin/ab_frames/n{f}_big.png'); print('big n%d'%f)
PY
