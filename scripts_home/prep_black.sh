#!/bin/bash
set -e
KM=/home/nikitalisin/Downloads/keyframe_mask
SRC="/mnt/c/Users/NikitaLisin/Documents/Infinite talk/3human_prezen_1 - Copy.mp4"

echo "=== GPU ==="
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader

echo "=== copy video ==="
cp "$SRC" "$KM/black_src.mp4"
ls -la "$KM/black_src.mp4"

echo "=== locate ffmpeg ==="
FF=$(command -v ffmpeg || true)
if [ -z "$FF" ]; then
  FF=$(~/kf_venv/bin/python3 -c "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())" 2>/dev/null || true)
fi
echo "ffmpeg: $FF"

echo "=== extract audio ==="
"$FF" -y -i "$KM/black_src.mp4" -vn -ac 1 -ar 16000 "$KM/black_snd.mp3" 2>&1 | tail -2
ls -la "$KM/black_snd.mp3"
