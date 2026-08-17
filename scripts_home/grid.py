from PIL import Image, ImageDraw
OUT='/home/nikitalisin/ab_frames'
for fr in (0,56,112):
    im=Image.open(f'{OUT}/frame_{fr}.png').convert('RGB')
    dr=ImageDraw.Draw(im)
    for x in range(0,832,100):
        dr.line([(x,0),(x,480)], fill=(0,255,255), width=1)
        dr.text((x+2,2), str(x), fill=(0,255,255))
    for y in range(0,480,100):
        dr.line([(0,y),(832,y)], fill=(255,255,0), width=1)
        dr.text((2,y+2), str(y), fill=(255,255,0))
    im.save(f'{OUT}/grid_{fr}.png')
    print('grid_'+str(fr))
