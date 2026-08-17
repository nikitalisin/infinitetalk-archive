#!/usr/bin/env python3
"""7669 c start_step 2->3: меньше свободы перерисовки (хвост блондину и т.п.)."""
import json

KF = '/home/nikitalisin/Downloads/keyframe_mask'
d = json.load(open(f'{KF}/WF_7669_silence.json'))
nodes = {n['id']: n for n in d['nodes']}

w = list(nodes[128]['widgets_values'])
print('sampler widgets:', w[:14])
assert w[11] == 2, f'start_step ожидался 2, тут {w[11]}'
w[11] = 3
nodes[128]['widgets_values'] = w

for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = 'test_7669_ss3'

json.dump(d, open(f'{KF}/WF_7669_ss3.json', 'w'))
print('SAVED WF_7669_ss3.json (start_step 3)')
