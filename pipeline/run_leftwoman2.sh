#!/bin/bash
set -e
KF="$HOME/Downloads/keyframe_mask"
cd "$KF"

# лицо левой женщины: в кадре 832x480 ~ (255,175) -> в исходнике 3840x2160
#   scale = 480/2160 = 0.2222, ширина 853, кроп x0 = 10
#   x = (255+10)/0.2222 = 1192 ; y = 175/0.2222 = 787
"$HOME/kf_venv/bin/python" auto_boxes.py \
    --video "$HOME/comfyui/ComfyUI/input/7669000-uhd_3840_2160_25fps.mp4" \
    --region mouth --target-point 1192,787 --interval 1 \
    --crop-w 832 --crop-h 480 --frames 130 --preview \
    --out "$KF/7669_leftwoman_masks" 2>&1 | tail -3

"$HOME/kf_venv/bin/python" - <<'EOF'
import cv2
im = cv2.imread('/home/nikitalisin/Downloads/keyframe_mask/7669_leftwoman_masks/_preview_00000.png')
cv2.imwrite('/home/nikitalisin/Downloads/keyframe_mask/_lw2_prev.png', cv2.resize(im, (960, 540)))
print('превью сохранено')
EOF

mkdir -p "$HOME/comfyui/ComfyUI/input/masks_7669_leftwoman"
rm -f "$HOME/comfyui/ComfyUI/input/masks_7669_leftwoman/"*.png
cp "$KF/7669_leftwoman_masks/"mask_*.png "$HOME/comfyui/ComfyUI/input/masks_7669_leftwoman/"
ls "$HOME/comfyui/ComfyUI/input/masks_7669_leftwoman" | wc -l
