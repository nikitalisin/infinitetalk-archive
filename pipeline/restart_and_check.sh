#!/bin/bash
set -e
cd "$HOME/comfyui/ComfyUI/custom_nodes/ComfyUI-WanAudioTokenGate"
python3 -c "import ast; ast.parse(open('nodes.py').read())" && echo SYNTAX_OK
bash "$HOME/Downloads/keyframe_mask/restart_comfy.sh" prev_latent 2>&1 | grep -E 'поднялся|Traceback'
sleep 2
curl -s http://127.0.0.1:8188/object_info/MaskToMouthBand | head -c 120
echo
