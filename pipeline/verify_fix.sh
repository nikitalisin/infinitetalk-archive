#!/bin/bash
set -e
KF="$HOME/Downloads/keyframe_mask"
LOG="$HOME/comfyui/comfy_dbg.log"
PY="$HOME/miniconda3/envs/sage310/bin/python"

python3 -c "import ast; ast.parse(open('$HOME/comfyui/ComfyUI/custom_nodes/ComfyUI-WanAudioTokenGate/nodes.py').read())"
echo SYNTAX_OK

OLD=$(pgrep -f "python main.py" | head -1)
[ -n "$OLD" ] && { kill "$OLD"; sleep 6; kill -9 "$OLD" 2>/dev/null || true; sleep 2; }
cd "$HOME/comfyui/ComfyUI"
GATE_DEBUG=1 env -u IT_MOTION_SOURCE setsid nohup "$PY" main.py > "$LOG" 2>&1 < /dev/null &
disown
for i in $(seq 1 90); do
    curl -sf -m 3 http://127.0.0.1:8188/system_stats > /dev/null 2>&1 && break
    sleep 2
done
echo "ComfyUI поднят (debug, сток)"
cd "$KF"
python3 submit_wf.py WF_dbg_windows.json
