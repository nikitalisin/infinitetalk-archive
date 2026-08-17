#!/bin/bash
set -e
KF="$HOME/Downloads/keyframe_mask"
# вернуть prev_latent (source_latent-прогон уже сделан)
bash "$KF/restart_comfy.sh" prev_latent 2>&1 | grep -E 'поднялся' || true
cd "$KF"
python3 build_seam81_nogate194.py
python3 submit_wf.py WF_seam81_nogate194.json
