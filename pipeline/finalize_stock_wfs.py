#!/usr/bin/env python3
"""Привести клиентские воркфлоу к финальному конфигу:
steps 8 / start_step 5, silence-гейт, старый гейт враппера (194) ВЫКЛ.
Режим стыков окон — стоковый, он задаётся запуском ComfyUI (restart_comfy_stock.sh),
внутри воркфлоу не хранится."""
import json
import os
import shutil

KF = '/home/nikitalisin/Downloads/keyframe_mask'
WFDIR = '/home/nikitalisin/comfyui/ComfyUI/user/default/workflows'
FILES = ['WF_pick_face.json', 'WF_click_target.json', 'WF_7669_silence.json',
         'WF_202134_silence.json', 'WF_202134_single.json', 'WF_7669_seam81.json']

for f in FILES:
    p = f'{KF}/{f}'
    if not os.path.exists(p):
        print(f'{f:26s} — нет файла')
        continue
    d = json.load(open(p))
    nodes = {n['id']: n for n in d['nodes']}
    changes = []

    if 128 in nodes:
        w = list(nodes[128]['widgets_values'])
        if w[0] != 8 or w[11] != 5:
            changes.append(f'сэмплер {w[0]}/{w[11]} -> 8/5')
            w[0], w[11] = 8, 5
            nodes[128]['widgets_values'] = w

    if 194 in nodes:
        w = list(nodes[194]['widgets_values'])
        if len(w) > 6 and w[6]:
            changes.append('старый гейт 194 -> OFF')
            w[6] = False
            nodes[194]['widgets_values'] = w

    if 508 in nodes:
        w = list(nodes[508]['widgets_values'])
        if w[3] != 'silence':
            changes.append(f'фон гейта {w[3]} -> silence')
            w[3] = 'silence'
            nodes[508]['widgets_values'] = w

    if changes:
        json.dump(d, open(p, 'w'))
        print(f'{f:26s} {"; ".join(changes)}')
    else:
        print(f'{f:26s} уже финальный')
    if os.path.isdir(WFDIR):
        shutil.copy(p, WFDIR)
