#!/bin/bash
FFM=/home/nikitalisin/miniconda3/envs/sage310/lib/python3.10/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2
IN=/home/nikitalisin/comfyui/ComfyUI/input
echo "=== sound.mp3 / silence.wav present? ==="
ls -l "$IN"/sound.mp3 "$IN"/silence.wav 2>&1
echo "=== sound.mp3 loudness/duration ==="
S=$(find "$IN" -iname 'sound.mp3' | head -1)
"$FFM" -hide_banner -i "$S" 2>&1 | grep -E 'Duration|Audio'
"$FFM" -hide_banner -i "$S" -af volumedetect -f null /dev/null 2>&1 | grep -E 'mean_volume|max_volume'
echo "=== #194 / #128 audio params in ran prompt ==="
python3 - <<'PY'
import json
p=json.load(open('/home/nikitalisin/ab_prompt.json'))
n=p['194']['inputs']
for k in ('audio_1','audio_2','audio_3','audio_scale','audio_cfg_scale','multi_audio_type','audio_token_gate'):
    print('  194',k,'=',n.get(k))
s=p['128']['inputs']
for k in ('cfg','steps','start_step','end_step','denoise_strength'):
    print('  128',k,'=',s.get(k))
PY
echo "=== ComfyUI log: per-window mask + audio messages ==="
for L in /home/nikitalisin/comfyui/ComfyUI/comfyui.log /home/nikitalisin/comfyui/ComfyUI/user/comfyui.log /tmp/comfyui.log; do
  [ -f "$L" ] && { echo "LOG=$L"; grep -E -i 'per-window|target mask|multitalk mode|audio|window' "$L" | tail -25; break; }
done
