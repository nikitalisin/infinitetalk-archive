#!/usr/bin/env python3
"""7669 с ВИДИМЫМ швом: клип 120 кадров, окно 81 -> склейка на кадре 81.
Всё остальное = выигравший конфиг (steps 8 / start_step 5, silence-гейт)."""
import json

KF = '/home/nikitalisin/Downloads/keyframe_mask'
d = json.load(open(f'{KF}/WF_7669_s8ss5.json'))
nodes = {n['id']: n for n in d['nodes']}

w = list(nodes[192]['widgets_values'])
print('окно было:', w[2], 'motion:', w[3])
w[2], w[3] = 81, 9      # окно 81 < 120 кадров -> 2 окна, граница на 81
nodes[192]['widgets_values'] = w

g = list(nodes[508]['widgets_values'])
g[4] = 9                # motion_frame гейта = сэмплеру
nodes[508]['widgets_values'] = g

s = list(nodes[128]['widgets_values'])
assert s[0] == 8 and s[11] == 5, f'ожидал 8/5, тут {s[0]}/{s[11]}'

for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = 'test_7669_seam81'

json.dump(d, open(f'{KF}/WF_7669_seam81.json', 'w'))
print('SAVED WF_7669_seam81.json: окно 81 при клипе 120 -> шов на кадре 81')
