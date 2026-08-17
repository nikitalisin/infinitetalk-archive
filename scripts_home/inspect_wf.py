import json, glob, os

WD = '/home/nikitalisin/comfyui/ComfyUI/user/default/workflows'
files = [
    'V2V_3class_sam_UI.json',
    'V2V_perwindow_A_UI.json',
    'V2V_perwindow_B_UI.json',
    'BLOCK_A_sam3_tracking.json',
]
for f in files:
    p = os.path.join(WD, f)
    if not os.path.exists(p):
        print(f'== {f} == MISSING'); continue
    d = json.load(open(p))
    nodes = d.get('nodes', [])
    types = [n.get('type','') for n in nodes]
    sam = sorted({t for t in types if 'sam' in t.lower()})
    mask = sorted({t for t in types if 'mask' in t.lower() or 'shape' in t.lower()})
    talk = sorted({t for t in types if 'talk' in t.lower() or 'wav2vec' in t.lower()})
    load = sorted({t for t in types if 'load' in t.lower() and ('video' in t.lower() or 'audio' in t.lower() or 'image' in t.lower())})
    print(f'== {f} ==  nodes={len(nodes)}')
    print('  SAM   :', sam)
    print('  MASK  :', mask)
    print('  TALK  :', talk)
    print('  LOAD  :', load)
