#!/bin/bash
set -e
KF="$HOME/Downloads/keyframe_mask"
bash "$KF/restart_comfy.sh" generated 2>&1 | grep -E 'поднялся' || true
cd "$KF"
python3 - <<'EOF'
import json
KF = '/home/nikitalisin/Downloads/keyframe_mask'
d = json.load(open(f'{KF}/WF_7669_seam81.json'))
for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = 'seam81_generated'
json.dump(d, open(f'{KF}/WF_seam81_generated.json', 'w'))
print('SAVED WF_seam81_generated.json')
EOF
python3 submit_wf.py WF_seam81_generated.json
