#!/usr/bin/env python3
"""202134 с motion_frame 9->25: больше контекстных кадров на стыке окон."""
import json

KF = '/home/nikitalisin/Downloads/keyframe_mask'
d = json.load(open(f'{KF}/WF_202134_silence.json'))
nodes = {n['id']: n for n in d['nodes']}

w = list(nodes[192]['widgets_values'])
print('sampler window widgets before:', w)
w[3] = 25          # motion_frame (w[2]=frame_window_size=81)
nodes[192]['widgets_values'] = w

g = list(nodes[508]['widgets_values'])
print('gate widgets before:', g)
g[4] = 25          # motion_frame ноды ОБЯЗАН совпадать с сэмплером
nodes[508]['widgets_values'] = g

for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = 'test_202134_mf25'

json.dump(d, open(f'{KF}/WF_202134_mf25.json', 'w'))
print('SAVED WF_202134_mf25.json')
