from PIL import Image, ImageDraw
# EXACT values from user's node
cx,cy,w,h=655,395,130,160
base=Image.open('/home/nikitalisin/ab_frames/z60.png').convert('RGB')
W,H=base.size
bbox=[cx-w/2, cy-h/2, cx+w/2, cy+h/2]
ov=Image.new('RGBA',(W,H),(0,0,0,0))
ImageDraw.Draw(ov).ellipse(bbox, fill=(0,255,0,90), outline=(0,255,0,255), width=3)
comp=Image.alpha_composite(base.convert('RGBA'), ov).convert('RGB')
comp.save('/home/nikitalisin/ab_frames/mask_actual.png')
print('ok')
