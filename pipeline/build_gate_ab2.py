#!/usr/bin/env python3
"""A/B v2: апстримная маска (194.ref_target_masks_video) ОТРЕЗАНА,
гейтит только нода 508. Отличие пары -- только background silence/zero."""
import json

KF = '/home/nikitalisin/Downloads/keyframe_mask'

for tag in ('silence', 'zero'):
    d = json.load(open(f'{KF}/WF_gate_{tag}.json'))
    cut = None
    for n in d['nodes']:
        if n['id'] == 194:
            for inp in n.get('inputs', []):
                if inp.get('name') == 'ref_target_masks_video':
                    cut = inp.get('link')
                    inp['link'] = None
        for inp in n.get('inputs', []):
            pass
    assert cut is not None, 'link not found'
    d['links'] = [l for l in d['links'] if l[0] != cut]
    # источнику (507) убрать линк из outputs
    for n in d['nodes']:
        for out in n.get('outputs', []) or []:
            if out.get('links') and cut in out['links']:
                out['links'] = [x for x in out['links'] if x != cut]
    for n in d['nodes']:
        if n['type'] == 'VHS_VideoCombine':
            n['widgets_values']['filename_prefix'] = f'gate2_{tag}'
    json.dump(d, open(f'{KF}/WF_gate2_{tag}.json', 'w'))
    print(f'WF_gate2_{tag}.json: cut link {cut}, prefix gate2_{tag}')
