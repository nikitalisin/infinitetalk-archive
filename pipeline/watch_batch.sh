#!/bin/bash
# Ждёт batch3..6 и копирует результаты в Downloads
OUT=/home/nikitalisin/comfyui/ComfyUI/output
DST=/mnt/c/Users/NikitaLisin/Downloads
for t in $(seq 1 400); do
  done_n=0
  for i in 3 4 5 6; do
    f="$OUT/batch${i}_00001-audio.mp4"
    if [ -f "$f" ]; then
      done_n=$((done_n+1))
      d="$DST/BATCH_result_${i}.mp4"
      if [ ! -f "$d" ] || [ "$f" -nt "$d" ]; then cp "$f" "$d"; echo "copied batch$i"; fi
    fi
  done
  q=$(curl -s http://127.0.0.1:8188/queue | python3 -c 'import sys,json;q=json.load(sys.stdin);print(len(q["queue_running"])+len(q["queue_pending"]))')
  echo "[$t] done=$done_n queue=$q"
  if [ "$done_n" -ge 4 ] && [ "$q" = "0" ]; then echo "ALL DONE"; exit 0; fi
  sleep 60
done
echo "TIMEOUT"
