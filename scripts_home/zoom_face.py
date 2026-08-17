from PIL import Image, ImageDraw
base=Image.open('/home/nikitalisin/ab_frames/z60.png').convert('RGB')  # 832x480
# crop her region
x0,y0,x1,y1=480,290,680,470
crop=base.crop((x0,y0,x1,y1))
sc=4
crop=crop.resize(((x1-x0)*sc,(y1-y0)*sc))
dr=ImageDraw.Draw(crop)
# grid every 20px (orig) with labels in ORIGINAL coords
for gx in range(x0- x0%20, x1, 20):
    X=(gx-x0)*sc
    dr.line([(X,0),(X,crop.height)],fill=(0,255,255),width=1)
    dr.text((X+1,1),str(gx),fill=(0,255,255))
for gy in range(y0 - y0%20, y1, 20):
    Y=(gy-y0)*sc
    dr.line([(0,Y),(crop.width,Y)],fill=(255,255,0),width=1)
    dr.text((1,Y+1),str(gy),fill=(255,255,0))
crop.save('/home/nikitalisin/ab_frames/zoom_face.png')
import shutil; shutil.copy('/home/nikitalisin/ab_frames/zoom_face.png','/mnt/c/Users/NikitaLisin/Downloads/zoom_face.png')
print('ok')
