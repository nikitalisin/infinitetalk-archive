#!/usr/bin/env python3
"""Левая женщина, свобода 5/8: steps 8 / start_step 3 (было 8/5 = 3/8)."""
import json

KF = '/home/nikitalisin/Downloads/keyframe_mask'
d = json.load(open(f'{KF}/WF_leftwoman2.json'))
nodes = {n['id']: n for n in d['nodes']}

s = list(nodes[128]['widgets_values'])
print('было steps/start_step:', s[0], s[11])
s[11] = 3
nodes[128]['widgets_values'] = s
print('стало:', s[0], s[11])

for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = 'leftwoman3_ss3'

json.dump(d, open(f'{KF}/WF_leftwoman3.json', 'w'))
print('SAVED WF_leftwoman3.json')
