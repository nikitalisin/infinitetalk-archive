#!/bin/bash
set -e
KF="$HOME/Downloads/keyframe_mask"
LOG="$HOME/comfyui/comfy_dbg.log"
PY="$HOME/miniconda3/envs/sage310/bin/python"

OLD=$(pgrep -f "python main.py" | head -1)
[ -n "$OLD" ] && { kill "$OLD"; sleep 6; kill -9 "$OLD" 2>/dev/null || true; sleep 2; }

cd "$HOME/comfyui/ComfyUI"
GATE_DEBUG=1 env -u IT_MOTION_SOURCE setsid nohup "$PY" main.py > "$LOG" 2>&1 < /dev/null &
disown
for i in $(seq 1 90); do
    curl -sf -m 3 http://127.0.0.1:8188/system_stats > /dev/null 2>&1 && break
    sleep 2
done
echo "ComfyUI(debug) поднят"

cd "$KF"
python3 - <<'EOF'
import json
KF = '/home/nikitalisin/Downloads/keyframe_mask'
d = json.load(open(f'{KF}/WF_leftwoman3.json'))
nodes = {n['id']: n for n in d['nodes']}
nodes[270]['widgets_values'] = [49]                        # короткий клип
w = list(nodes[192]['widgets_values']); w[2], w[3] = 25, 9  # окно 25 -> 2-3 окна, быстро
nodes[192]['widgets_values'] = w
g = list(nodes[508]['widgets_values']); g[4] = 9
nodes[508]['widgets_values'] = g
for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = 'dbg_windows'
json.dump(d, open(f'{KF}/WF_dbg_windows.json', 'w'))
print('SAVED WF_dbg_windows.json: 49 кадров, окно 25')
EOF
python3 submit_wf.py WF_dbg_windows.json
