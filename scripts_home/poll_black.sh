#!/bin/bash
PID=fa41ab53-29e4-459e-a8ac-dccae9ed75d5
i=0
while [ $i -lt 80 ]; do
  i=$((i+1))
  R=$(curl -s -m 5 "http://127.0.0.1:8188/history/$PID")
  if echo "$R" | grep -q 'status_str'; then
    echo "DONE after $i polls"
    echo "$R" | grep -o '"status_str": *"[a-z]*"' | head -1
    break
  fi
  Q=$(curl -s -m 5 "http://127.0.0.1:8188/queue" | grep -o 'queue_running' | head -1)
  G=$(nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader 2>/dev/null)
  echo "poll $i  gpu=$G"
  sleep 20
done
echo "=== output ==="
ls -lat /home/nikitalisin/comfyui/ComfyUI/output/ 2>/dev/null | grep -i black_mouth | head
