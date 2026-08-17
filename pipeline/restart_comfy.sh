#!/bin/bash
# Перезапуск ComfyUI с IT_MOTION_SOURCE=source_latent, отвязанно от текущей сессии.
MODE="${1:-source_latent}"
LOG=/home/nikitalisin/comfyui/comfy_${MODE}.log
PY=/home/nikitalisin/miniconda3/envs/sage310/bin/python
echo "режим motion-кадров: $MODE"

OLD=$(pgrep -f "python main.py" | head -1)
if [ -n "$OLD" ]; then
    echo "останавливаю старый ComfyUI (pid $OLD)"
    kill "$OLD"
    for i in $(seq 1 20); do
        kill -0 "$OLD" 2>/dev/null || break
        sleep 1
    done
    kill -0 "$OLD" 2>/dev/null && { echo "не завершился, kill -9"; kill -9 "$OLD"; sleep 2; }
fi

cd /home/nikitalisin/comfyui/ComfyUI || exit 1
echo "старт с IT_MOTION_SOURCE=$MODE"
IT_MOTION_SOURCE="$MODE" setsid nohup "$PY" main.py > "$LOG" 2>&1 < /dev/null &
disown

for i in $(seq 1 90); do
    if curl -sf -m 3 http://127.0.0.1:8188/system_stats > /dev/null 2>&1; then
        echo "ComfyUI поднялся за ~${i}с, pid $(pgrep -f 'python main.py' | head -1)"
        echo "--- лог: строки про motion-режим ---"
        grep -i "motion-кадры\|IT_MOTION\|Traceback\|Error" "$LOG" | head -20
        echo "--- хвост лога ---"
        tail -5 "$LOG"
        exit 0
    fi
    sleep 2
done
echo "НЕ поднялся за 180с, хвост лога:"
tail -30 "$LOG"
exit 1
