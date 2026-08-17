#!/bin/bash
cd /home/nikitalisin/Downloads/keyframe_mask
~/kf_venv/bin/python3 run_gen.py \
  --video /home/nikitalisin/Downloads/keyframe_mask/black_src.mp4 \
  --audio /home/nikitalisin/Downloads/keyframe_mask/black_snd.mp3 \
  --mask-dir /home/nikitalisin/Downloads/keyframe_mask/black_mouth_masks \
  --frames 276 --width 832 --height 480 --fps 25 \
  --denoise 0.7 --tag black_mouth
