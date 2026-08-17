from PIL import Image, ImageDraw
cx,cy,w,h=655,360,130,140   # adjusted: y 395->360, h 160->140
base=Image.open('/home/nikitalisin/ab_frames/z60.png').convert('RGB')
W,H=base.size
bbox=[cx-w/2, cy-h/2, cx+w/2, cy+h/2]
ov=Image.new('RGBA',(W,H),(0,0,0,0))
d=ImageDraw.Draw(ov)
d.ellipse(bbox, fill=(0,255,0,90), outline=(0,255,0,255), width=3)
comp=Image.alpha_composite(base.convert('RGBA'), ov).convert('RGB')
mask=Image.new('L',(W,H),0); ImageDraw.Draw(mask).ellipse(bbox, fill=255)
sheet=Image.new('RGB',(W, H*2+6),(40,40,40))
sheet.paste(comp,(0,0)); sheet.paste(mask.convert('RGB'),(0,H+6))
sheet.save('/home/nikitalisin/ab_frames/mask_show2.png')
print('saved mask_show2.png  center=(655,360) ellipse 130x140')
