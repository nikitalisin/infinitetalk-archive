from PIL import Image, ImageDraw
base=Image.open('/home/nikitalisin/ab_frames/o116.png').convert('RGB')
x0,y0,x1,y1=460,280,700,480; sc=4
crop=base.crop((x0,y0,x1,y1)).resize(((x1-x0)*sc,(y1-y0)*sc)).convert('RGBA')
cx,cy,w,h=562,332,95,80
dr=ImageDraw.Draw(crop)
for gx in range(x0,x1,20):
    X=(gx-x0)*sc; dr.line([(X,0),(X,crop.height)],fill=(0,200,200),width=1); dr.text((X+1,1),str(gx),fill=(0,255,255))
for gy in range(y0,y1,20):
    Y=(gy-y0)*sc; dr.line([(0,Y),(crop.width,Y)],fill=(180,180,0),width=1); dr.text((1,Y+1),str(gy),fill=(255,255,0))
ov=Image.new('RGBA',crop.size,(0,0,0,0))
bb=[(cx-w/2-x0)*sc,(cy-h/2-y0)*sc,(cx+w/2-x0)*sc,(cy+h/2-y0)*sc]
ImageDraw.Draw(ov).ellipse(bb,fill=(0,255,0,90),outline=(0,255,0,255),width=3)
Image.alpha_composite(crop,ov).convert('RGB').save('/home/nikitalisin/ab_frames/verify116b.png')
import shutil; shutil.copy('/home/nikitalisin/ab_frames/verify116b.png','/mnt/c/Users/NikitaLisin/Downloads/verify116b.png')
print('ok 562,332,95,80')
