from PIL import Image, ImageDraw
cx,cy,w,h=545,358,100,85
base=Image.open('/home/nikitalisin/ab_frames/z60.png').convert('RGB'); W,H=base.size
g=base.copy(); dg=ImageDraw.Draw(g)
for x in range(0,W,50):
    dg.line([(x,0),(x,H)],fill=(0,255,255),width=1); dg.text((x+1,1),str(x),fill=(0,255,255))
for y in range(0,H,50):
    dg.line([(0,y),(W,y)],fill=(255,255,0),width=1); dg.text((1,y+1),str(y),fill=(255,255,0))
bb=[cx-w/2,cy-h/2,cx+w/2,cy+h/2]
ov=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(ov).ellipse(bb,fill=(0,255,0,95),outline=(0,255,0,255),width=3)
out=Image.alpha_composite(g.convert('RGBA'),ov).convert('RGB').resize((W*2,H*2))
out.save('/home/nikitalisin/ab_frames/mask_final_full.png')
import shutil; shutil.copy('/home/nikitalisin/ab_frames/mask_final_full.png','/mnt/c/Users/NikitaLisin/Downloads/mask_final_full.png')
print('ok')
