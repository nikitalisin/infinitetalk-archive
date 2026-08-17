#!/usr/bin/env python3
"""Решающий тест: старый гейт враппера (194.audio_token_gate) ВЫКЛ,
гейтит только наша нода 508. Окно 81 — шов на кадре 81."""
import json

KF = '/home/nikitalisin/Downloads/keyframe_mask'
d = json.load(open(f'{KF}/WF_7669_seam81.json'))
nodes = {n['id']: n for n in d['nodes']}

w = list(nodes[194]['widgets_values'])
print('194 было:', w)
w[6] = False          # audio_token_gate
nodes[194]['widgets_values'] = w
print('194 стало:', w)

for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = 'seam81_nogate194'

json.dump(d, open(f'{KF}/WF_seam81_nogate194.json', 'w'))
print('SAVED WF_seam81_nogate194.json')
