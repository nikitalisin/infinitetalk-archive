#!/usr/bin/env python3
"""7669: steps 4->8, start_step 5. Доля свободы 3/8=0.375 — между 0.5 (хвост) и 0.25 (нет липсинка)."""
import json

KF = '/home/nikitalisin/Downloads/keyframe_mask'
d = json.load(open(f'{KF}/WF_7669_silence.json'))
nodes = {n['id']: n for n in d['nodes']}

w = list(nodes[128]['widgets_values'])
assert w[0] == 4 and w[11] == 2, f'ожидал steps=4 start_step=2, тут {w[0]}/{w[11]}'
w[0] = 8    # steps
w[11] = 5   # start_step
nodes[128]['widgets_values'] = w

for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = 'test_7669_s8ss5'

json.dump(d, open(f'{KF}/WF_7669_s8ss5.json', 'w'))
print('SAVED WF_7669_s8ss5.json (steps 8, start_step 5)')
