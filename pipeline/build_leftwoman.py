#!/usr/bin/env python3
"""Цель = женщина слева (SAM obj_id), окно 81 (2 окна), стоковый режим стыка.
База: WF_pick_face.json (SAM3 -> obj_id -> MaskToMouthBand -> гейт)."""
import json
import sys

KF = '/home/nikitalisin/Downloads/keyframe_mask'
OBJ = int(sys.argv[1]) if len(sys.argv) > 1 else 0

d = json.load(open(f'{KF}/WF_pick_face.json'))
nodes = {n['id']: n for n in d['nodes']}

# окно 81 -> два окна на клипе 120 кадров
w = list(nodes[192]['widgets_values'])
w[2], w[3] = 81, 9
nodes[192]['widgets_values'] = w
g = list(nodes[508]['widgets_values'])
g[4] = 9
nodes[508]['widgets_values'] = g

# цель по номеру SAM
nodes[503]['widgets_values'] = [OBJ, True]

s = list(nodes[128]['widgets_values'])
print('сэмплер steps/start_step:', s[0], s[11])

for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = f'leftwoman_obj{OBJ}'

json.dump(d, open(f'{KF}/WF_leftwoman.json', 'w'))
print(f'SAVED WF_leftwoman.json: obj_id={OBJ}, окно 81 (2 окна)')
