#!/bin/bash
set -e
bash "$HOME/Downloads/keyframe_mask/restart_comfy.sh" source_latent 2>&1 | grep -E 'поднялся|Traceback' || true
cd "$HOME/Downloads/keyframe_mask"
python3 - <<'EOF'
import json
KF = '/home/nikitalisin/Downloads/keyframe_mask'
d = json.load(open(f'{KF}/WF_7669_seam81.json'))
for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = 'test_7669_seam81_src'
json.dump(d, open(f'{KF}/WF_7669_seam81_src.json', 'w'))
print('SAVED WF_7669_seam81_src.json')
EOF
python3 submit_wf.py WF_7669_seam81_src.json
