#!/bin/bash
FFM=/home/nikitalisin/miniconda3/envs/sage310/lib/python3.10/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2
V=/home/nikitalisin/comfyui/ComfyUI/input/268230_medium.mp4
echo "=== source resolution ==="
"$FFM" -hide_banner -i "$V" 2>&1 | grep -E 'Stream.*Video' || true
echo "=== generation dims from workflow (WanVideo embeds / width/height widgets) ==="
python3 - <<'PY'
import json
d=json.load(open('/home/nikitalisin/comfyui/ComfyUI/user/default/workflows/V2V_perwindow_B_UI.json'))
for n in d['nodes']:
    t=n.get('type','')
    if any(k in t for k in ('EmptyEmbeds','ImageToVideoMultiTalk','Resize','ImageResize','VideoEncode','EmptyEmbed')) or ('width' in str(n.get('widgets_values',''))[:0]):
        print(f"#{n['id']} {t} widgets={n.get('widgets_values')}")
# also dump any node with two values that look like 832/480 dims
print('--- nodes mentioning 832 or 480 ---')
for n in d['nodes']:
    wv=n.get('widgets_values')
    if isinstance(wv,(list,)) and (832 in wv or 480 in wv):
        print(f"#{n['id']} {n.get('type')} widgets={wv}")
PY
