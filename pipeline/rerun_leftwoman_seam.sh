#!/bin/bash
set -e
KF="$HOME/Downloads/keyframe_mask"
bash "$KF/restart_comfy_stock.sh" | tail -2
cd "$KF"
python3 submit_wf.py WF_leftwoman_seam81.json
