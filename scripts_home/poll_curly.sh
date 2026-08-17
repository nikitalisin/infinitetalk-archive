#!/bin/bash
PID=dbf3ddf7-ab44-4b21-9756-033b7f486c8a
i=0
while [ $i -lt 60 ]; do
  i=$((i+1))
  R=$(curl -s -m 5 "http://127.0.0.1:8188/history/$PID")
  if echo "$R" | grep -q '"status"'; then echo "DONE after $i polls"; break; fi
  echo "wait $i ..."
  sleep 15
done
echo "=== output curly_mouth ==="
ls -lat /home/nikitalisin/comfyui/ComfyUI/output/ 2>/dev/null | grep -i curly_mouth | head
echo "=== temp curly_mouth ==="
ls -lat /home/nikitalisin/comfyui/ComfyUI/temp/ 2>/dev/null | grep -i curly_mouth | head
