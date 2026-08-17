from PIL import Image, ImageDraw
base=Image.open('/home/nikitalisin/ab_frames/z60.png').convert('RGB')
x0,y0,x1,y1=480,290,680,470
sc=4
crop=base.crop((x0,y0,x1,y1)).resize(((x1-x0)*sc,(y1-y0)*sc)).convert('RGBA')
# candidate mouth ellipse in ORIGINAL coords
cands=[(550,375,105,90,(0,255,0))]
dr=ImageDraw.Draw(crop)
for gx in range(x0,x1,20):
    X=(gx-x0)*sc; dr.line([(X,0),(X,crop.height)],fill=(0,200,200),width=1); dr.text((X+1,1),str(gx),fill=(0,255,255))
for gy in range(y0,y1,20):
    Y=(gy-y0)*sc; dr.line([(0,Y),(crop.width,Y)],fill=(180,180,0),width=1); dr.text((1,Y+1),str(gy),fill=(255,255,0))
ov=Image.new('RGBA',crop.size,(0,0,0,0)); do=ImageDraw.Draw(ov)
for cx,cy,w,h,col in cands:
    bb=[(cx-w/2-x0)*sc,(cy-h/2-y0)*sc,(cx+w/2-x0)*sc,(cy+h/2-y0)*sc]
    do.ellipse(bb, fill=col+(90,), outline=col+(255,), width=3)
out=Image.alpha_composite(crop,ov).convert('RGB')
out.save('/home/nikitalisin/ab_frames/zoom_mask.png')
import shutil; shutil.copy('/home/nikitalisin/ab_frames/zoom_mask.png','/mnt/c/Users/NikitaLisin/Downloads/zoom_mask.png')
print('ok 550,375,105,90')
