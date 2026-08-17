from PIL import Image, ImageDraw
# CreateShapeMask: shape=circle, center=(655,395), w=130,h=160, grow=0, frame 832x480
cx,cy,w,h=655,395,130,160
base=Image.open('/home/nikitalisin/ab_frames/z60.png').convert('RGB')  # 832x480 frame (orig frame 60)
W,H=base.size
# ellipse bbox (center -> bbox)
bbox=[cx-w/2, cy-h/2, cx+w/2, cy+h/2]
# translucent fill overlay
ov=Image.new('RGBA',(W,H),(0,0,0,0))
d=ImageDraw.Draw(ov)
d.ellipse(bbox, fill=(0,255,0,90), outline=(0,255,0,255), width=3)
comp=Image.alpha_composite(base.convert('RGBA'), ov).convert('RGB')
comp.save('/home/nikitalisin/ab_frames/mask_overlay.png')

# also the raw binary mask as the engine sees it
mask=Image.new('L',(W,H),0)
ImageDraw.Draw(mask).ellipse(bbox, fill=255)
mask.save('/home/nikitalisin/ab_frames/mask_raw.png')

# side by side: overlay (top) + raw mask (bottom)
sheet=Image.new('RGB',(W, H*2+6),(40,40,40))
sheet.paste(comp,(0,0))
sheet.paste(mask.convert('RGB'),(0,H+6))
sheet.save('/home/nikitalisin/ab_frames/mask_show.png')
print('saved mask_show.png  center=(655,395) ellipse 130x160 on 832x480')
