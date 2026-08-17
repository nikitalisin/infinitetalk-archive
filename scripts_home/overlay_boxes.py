from PIL import Image, ImageDraw
OUT='/home/nikitalisin/ab_frames'
GROW=12
# class -> color, box w,h, positions per window
CL = {
  'target': ((0,255,0), 150,200, [(388,162),(462,168),(558,192)]),
  'left':   ((255,80,80), 125,180, [(218,180),(295,158),(372,182)]),
  'right':  ((80,160,255), 155,205, [(470,165),(540,170),(645,192)]),
}
frames=[0,56,112]
for s,fr in enumerate(frames):
    im=Image.open(f'{OUT}/frame_{fr}.png').convert('RGB')
    dr=ImageDraw.Draw(im)
    for name,(col,w,h,pos) in CL.items():
        x,y=pos[s]
        x0=x-w//2-GROW; y0=y-h//2-GROW; x1=x+w//2+GROW; y1=y+h//2+GROW
        dr.rectangle([x0,y0,x1,y1], outline=col, width=4)
        dr.text((x0+3,y0+3), name, fill=col)
    im.save(f'{OUT}/overlay_{fr}.png')
    print('wrote overlay_'+str(fr)+'.png')
