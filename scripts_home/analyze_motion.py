import numpy as np, sys
import imageio.v2 as imageio

VID='/home/nikitalisin/comfyui/ComfyUI/output/PERWINDOW_B_150_UI_00003.mp4'
rd=imageio.get_reader(VID)
frames=[np.asarray(im).astype(np.float32).mean(axis=2) for im in rd]  # grayscale
rd.close()
T=len(frames); H,W=frames[0].shape
print(f'frames={T} size={W}x{H}')

# per-person keyframe face centers at frames 0,56,112 (832x480 space -> scale if needed)
sx=W/832.0; sy=H/480.0
KF=[0,56,112]
PEOPLE={
 'TARGET(glasses)':[(388,162),(462,168),(558,192)],
 'LEFT(blackman) ':[(218,180),(295,158),(372,182)],
 'RIGHT(woman)   ':[(470,165),(540,170),(645,192)],
}
def center(pos,f):
    if f<=KF[0]: cx,cy=pos[0]
    elif f>=KF[-1]: cx,cy=pos[-1]
    else:
        for i in range(len(KF)-1):
            if KF[i]<=f<=KF[i+1]:
                t=(f-KF[i])/(KF[i+1]-KF[i])
                cx=pos[i][0]+t*(pos[i+1][0]-pos[i][0])
                cy=pos[i][1]+t*(pos[i+1][1]-pos[i][1])
                break
    return cx*sx,(cy+35)*sy   # mouth = a bit below face center

MW,MH=int(70*sx),int(46*sy)
def crop(f,cx,cy):
    x0=max(0,int(cx-MW//2)); y0=max(0,int(cy-MH//2))
    return f[y0:y0+MH, x0:x0+MW]

scores={k:0.0 for k in PEOPLE}
perwin={k:[0.0,0.0,0.0] for k in PEOPLE}
def win(f): return 0 if f<56 else (1 if f<112 else 2)
for f in range(1,T):
    for name,pos in PEOPLE.items():
        cx,cy=center(pos,f); cxp,cyp=center(pos,f-1)
        a=crop(frames[f],cx,cy); b=crop(frames[f-1],cxp,cyp)
        h=min(a.shape[0],b.shape[0]); w=min(a.shape[1],b.shape[1])
        if h<2 or w<2: continue
        d=np.abs(a[:h,:w]-b[:h,:w]).mean()
        scores[name]+=d; perwin[name][win(f)]+=d
print('\n=== mouth-region motion (higher = more lip movement) ===')
mx=max(scores.values())
for name,s in sorted(scores.items(),key=lambda x:-x[1]):
    bar='#'*int(40*s/mx)
    print(f'{name}: total={s:8.1f}  {bar}')
print('\n=== per window (0:0-55, 1:56-111, 2:112-149) ===')
for name in PEOPLE:
    w=perwin[name]
    print(f'{name}: win0={w[0]:7.1f}  win1={w[1]:7.1f}  win2={w[2]:7.1f}')
