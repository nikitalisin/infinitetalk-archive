#!/usr/bin/env python3
"""Разбор RunningHub-воркфлоу: сэмплер, окно, модель, colormatch, VAE."""
import json
import sys

P = sys.argv[1]
d = json.load(open(P, encoding='utf-8'))
nodes = d['nodes'] if isinstance(d, dict) and 'nodes' in d else None
if nodes is None:
    print('API-формат')
    for k, v in d.items():
        if any(s in v['class_type'] for s in ('Sampler', 'MultiTalk', 'Image', 'Vae', 'VAE', 'Color', 'Load')):
            ins = {a: b for a, b in v['inputs'].items() if not isinstance(b, list)}
            print(k, v['class_type'], ins)
    sys.exit()

for n in sorted(nodes, key=lambda x: x['id']):
    t = n['type']
    if any(s in t for s in ('Sampler', 'MultiTalk', 'ImageToVideo', 'Color', 'VAE', 'Vae', 'Loader',
                            'LoadVideo', 'Resize', 'Combine', 'Wav2Vec', 'Torch', 'Block')):
        mode = {2: ' [MUTED]', 4: ' [BYPASS]'}.get(n.get('mode', 0), '')
        print(f"{n['id']:>4} {t}{mode}: {str(n.get('widgets_values'))[:190]}")
