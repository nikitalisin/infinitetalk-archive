#!/bin/bash
set -e
KM=/home/nikitalisin/Downloads/keyframe_mask
cd "$KM"
~/kf_venv/bin/python3 auto_boxes.py \
  --video "$KM/black_src.mp4" \
  --region mouth --target-point 330,240 \
  --interval 1 --crop-w 832 --crop-h 480 \
  --preview --out "$KM/black_mouth_masks"
echo "=== mask count ==="
ls "$KM/black_mouth_masks"/mask_*.png | wc -l
echo "=== previews ==="
ls "$KM/black_mouth_masks"/_preview_*.png 2>/dev/null | head
