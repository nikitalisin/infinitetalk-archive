#!/bin/bash
set -e
KF="$HOME/Downloads/keyframe_mask"
cd "$KF"

echo "=== маски очкастой на 240 кадров ==="
"$HOME/kf_venv/bin/python" auto_boxes.py \
    --video "$HOME/comfyui/ComfyUI/input/7669000-uhd_3840_2160_25fps.mp4" \
    --region mouth --target-point 2140,620 --interval 1 \
    --crop-w 832 --crop-h 480 --frames 240 \
    --out "$KF/7669_glasses_240" 2>&1 | tail -2

mkdir -p "$HOME/comfyui/ComfyUI/input/masks_7669_240"
rm -f "$HOME/comfyui/ComfyUI/input/masks_7669_240/"*.png
cp "$KF/7669_glasses_240/"mask_*.png "$HOME/comfyui/ComfyUI/input/masks_7669_240/"
echo "масок: $(ls "$HOME/comfyui/ComfyUI/input/masks_7669_240" | wc -l)"

python3 - <<'EOF'
import json
KF = '/home/nikitalisin/Downloads/keyframe_mask'
d = json.load(open(f'{KF}/WF_7669_silence.json'))
nodes = {n['id']: n for n in d['nodes']}
nodes[270]['widgets_values'] = [233]                       # длина клипа -> 3 окна
nodes[506]['widgets_values']['directory'] = '/home/nikitalisin/comfyui/ComfyUI/input/masks_7669_240'
w = list(nodes[192]['widgets_values']); w[2], w[3] = 81, 9  # окно 81, motion 9
nodes[192]['widgets_values'] = w
g = list(nodes[508]['widgets_values']); g[4] = 9
nodes[508]['widgets_values'] = g
s = list(nodes[128]['widgets_values'])
print('сэмплер:', s[0], 'шагов, start_step', s[11])
for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = 'win3_stock'
json.dump(d, open(f'{KF}/WF_3windows_stock.json', 'w'))
print('SAVED WF_3windows_stock.json: 233 кадра, окно 81 -> 3 окна, стыки на 81 и 153')
EOF

python3 submit_wf.py WF_3windows_stock.json
