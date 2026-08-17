#!/bin/bash
set -e
KF="$HOME/Downloads/keyframe_mask"
PID=$(pgrep -f "python main.py" | head -1)
MODE=$(tr '\0' '\n' < "/proc/$PID/environ" | grep '^IT_MOTION_SOURCE=' || echo 'IT_MOTION_SOURCE=(не задан = сток generated)')
echo "текущий режим стыка: $MODE (pid $PID)"
cd "$KF"
python3 build_leftwoman.py "${1:-0}"
python3 submit_wf.py WF_leftwoman.json
