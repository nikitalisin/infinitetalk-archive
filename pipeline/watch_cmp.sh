#!/bin/bash
OUT=/home/nikitalisin/comfyui/ComfyUI/output
for t in $(seq 1 90); do
  a=0; b=0
  [ -f "$OUT/cmp_patch_00001-audio.mp4" ] && a=1
  [ -f "$OUT/cmp_node_00001-audio.mp4" ] && b=1
  q=$(curl -s http://127.0.0.1:8188/queue | python3 -c 'import sys,json;q=json.load(sys.stdin);print(len(q["queue_running"])+len(q["queue_pending"]))')
  echo "[$t] patch=$a node=$b queue=$q"
  if [ "$a" = "1" ] && [ "$b" = "1" ]; then echo "ОБА ГОТОВЫ"; exit 0; fi
  if [ "$q" = "0" ]; then echo "ОЧЕРЕДЬ ПУСТА, а файлов нет — упало"; exit 1; fi
  sleep 60
done
echo TIMEOUT
