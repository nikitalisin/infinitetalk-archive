from PIL import Image, ImageDraw
# corrected guess for curly woman's FACE on frame 60
cx,cy,w,h=550,355,140,170
base=Image.open('/home/nikitalisin/ab_frames/z60.png').convert('RGB')
W,H=base.size
# light grid for verification
g=base.copy(); dg=ImageDraw.Draw(g)
for x in range(0,W,50):
    dg.line([(x,0),(x,H)],fill=(0,255,255),width=1); dg.text((x+1,1),str(x),fill=(0,255,255))
for y in range(0,H,50):
    dg.line([(0,y),(W,y)],fill=(255,255,0),width=1); dg.text((1,y+1),str(y),fill=(255,255,0))
bbox=[cx-w/2,cy-h/2,cx+w/2,cy+h/2]
ov=Image.new('RGBA',(W,H),(0,0,0,0))
ImageDraw.Draw(ov).ellipse(bbox, fill=(0,255,0,90), outline=(0,255,0,255), width=3)
comp=Image.alpha_composite(g.convert('RGBA'), ov).convert('RGB')
comp=comp.resize((W*2,H*2))
comp.save('/home/nikitalisin/ab_frames/mask_fix.png')
import shutil; shutil.copy('/home/nikitalisin/ab_frames/mask_fix.png','/mnt/c/Users/NikitaLisin/Downloads/mask_fix.png')
print('saved + copied to Downloads/mask_fix.png  center=(550,355) 140x170')
