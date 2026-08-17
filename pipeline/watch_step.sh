#!/bin/bash
# Ждёт step_mask и копирует результат в Downloads
OUT=/home/nikitalisin/comfyui/ComfyUI/output
DST=/mnt/c/Users/NikitaLisin/Downloads
for t in $(seq 1 120); do
  f="$OUT/step_mask_00001-audio.mp4"
  q=$(curl -s http://127.0.0.1:8188/queue | python3 -c 'import sys,json;q=json.load(sys.stdin);print(len(q["queue_running"])+len(q["queue_pending"]))')
  if [ -f "$f" ]; then
    cp "$f" "$DST/RESULT_step_mask_w81.mp4"
    echo "READY -> Downloads/RESULT_step_mask_w81.mp4"
    exit 0
  fi
  echo "[$t] queue=$q"
  if [ "$q" = "0" ]; then echo "ОЧЕРЕДЬ ПУСТА, файла нет — упало"; exit 1; fi
  sleep 60
done
echo TIMEOUT
