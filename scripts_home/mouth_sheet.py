import numpy as np
import imageio.v2 as imageio
from PIL import Image

VID='/home/nikitalisin/comfyui/ComfyUI/output/PERWINDOW_B_150_UI_00003.mp4'
rd=imageio.get_reader(VID); frames=[np.asarray(im) for im in rd]; rd.close()
H,W=frames[0].shape[:2]; sx=W/832.0; sy=H/480.0
KF=[0,56,112]
def cen(pos,f):
    if f<=0: return pos[0]
    if f>=112: return pos[-1]
    for i in range(2):
        if KF[i]<=f<=KF[i+1]:
            t=(f-KF[i])/(KF[i+1]-KF[i])
            return (pos[i][0]+t*(pos[i+1][0]-pos[i][0]), pos[i][1]+t*(pos[i+1][1]-pos[i][1]))
TARGET=[(388,162),(462,168),(558,192)]
WOMAN=[(470,165),(540,170),(645,192)]
cols=[18,22,26,30,34,38]
CW,CH=110,80; Z=3
def strip(pos,label):
    tiles=[]
    for f in cols:
        cx,cy=cen(pos,f); cx*=sx; cy=(cy+38)*sy
        x0=max(0,int(cx-CW//2)); y0=max(0,int(cy-CH//2))
        c=frames[f][y0:y0+CH, x0:x0+CW]
        im=Image.fromarray(c).resize((CW*Z,CH*Z))
        tiles.append(im)
    w=sum(t.width for t in tiles); h=tiles[0].height
    row=Image.new('RGB',(w,h))
    x=0
    for t in tiles: row.paste(t,(x,0)); x+=t.width
    return row
t=strip(TARGET,'target'); w=strip(WOMAN,'woman')
sheet=Image.new('RGB',(t.width, t.height+w.height+4),(0,0,0))
sheet.paste(t,(0,0)); sheet.paste(w,(0,t.height+4))
sheet.save('/home/nikitalisin/ab_eval/mouth_sheet.png')
print('saved mouth_sheet.png  cols(frames)=',cols,' top=TARGET(glasses) bottom=WOMAN')
