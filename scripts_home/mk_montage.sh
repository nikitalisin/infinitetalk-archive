#!/bin/bash
cd /home/nikitalisin/comfyui/ComfyUI/temp || exit 1
IN="WanVideo2_1_InfiniteTalk_00001-audio.mp4"
ffmpeg -y -i "$IN" -vf "select='not(mod(n,28))',scale=416:240,tile=3x2" -frames:v 1 /home/nikitalisin/router_montage.png 2>&1 | tail -3
echo "---"
ls -la /home/nikitalisin/router_montage.png
