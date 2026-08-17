#!/usr/bin/env python3
"""Левая женщина: audio_scale 1.21 -> 3.0 (гейт держит соседей). Свобода 5/8."""
import json
import sys

KF = '/home/nikitalisin/Downloads/keyframe_mask'
SCALE = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0

d = json.load(open(f'{KF}/WF_leftwoman3.json'))
nodes = {n['id']: n for n in d['nodes']}

w = list(nodes[194]['widgets_values'])
print('194 было: audio_scale', w[3], 'audio_cfg_scale', w[4])
w[3] = SCALE
w[4] = SCALE
nodes[194]['widgets_values'] = w
print('194 стало:', w[3], w[4])

tag = str(SCALE).replace('.', 'p')
for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = f'leftwoman4_as{tag}'

json.dump(d, open(f'{KF}/WF_leftwoman4.json', 'w'))
print(f'SAVED WF_leftwoman4.json (audio_scale {SCALE})')
