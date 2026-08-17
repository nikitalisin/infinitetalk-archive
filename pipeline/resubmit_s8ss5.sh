#!/bin/bash
PID=$(pgrep -f "python main.py" | head -1)
if tr '\0' '\n' < "/proc/$PID/environ" | grep -q '^IT_MOTION_SOURCE=prev_latent'; then
    echo "prev_latent OK (pid $PID)"
else
    echo "ВНИМАНИЕ: IT_MOTION_SOURCE не выставлен у pid $PID — перезапускаю"
    bash "$HOME/Downloads/keyframe_mask/restart_comfy.sh" prev_latent 2>&1 | grep -E 'поднялся'
fi
cd "$HOME/Downloads/keyframe_mask"
python3 submit_wf.py WF_7669_s8ss5.json
