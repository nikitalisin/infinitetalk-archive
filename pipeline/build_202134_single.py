#!/usr/bin/env python3
"""202134 одним окном: frame_window_size 121 > 120 кадров = склейки нет вообще."""
import json

KF = '/home/nikitalisin/Downloads/keyframe_mask'
d = json.load(open(f'{KF}/WF_202134_silence.json'))
nodes = {n['id']: n for n in d['nodes']}

w = list(nodes[192]['widgets_values'])
w[2] = 121   # frame_window_size > клипа -> одно окно
w[3] = 9
nodes[192]['widgets_values'] = w

for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = 'test_202134_single'

json.dump(d, open(f'{KF}/WF_202134_single.json', 'w'))
print('SAVED WF_202134_single.json: window 121, single pass')
