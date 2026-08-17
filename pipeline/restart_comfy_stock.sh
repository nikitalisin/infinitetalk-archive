#!/bin/bash
# Поднять ComfyUI в СТОКОВОМ режиме стыков окон (апстримный путь: хвост генерации
# через VAE decode->encode). Замер 04.08: тон Δконтр +0.01, поток на стыке x1.6 —
# шва нет. Наш патч IT_MOTION_SOURCE признан тупиковым:
#   prev_latent   -> тональная ступенька (Δконтр +2.55, дрейф +4.21)
#   source_latent -> телепорт позы (избыток потока x13.5 на границе)
LOG="$HOME/comfyui/comfy_stock.log"
PY="$HOME/miniconda3/envs/sage310/bin/python"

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

cd "$HOME/comfyui/ComfyUI" || exit 1
echo "старт БЕЗ IT_MOTION_SOURCE (сток)"
env -u IT_MOTION_SOURCE setsid nohup "$PY" main.py > "$LOG" 2>&1 < /dev/null &
disown

for i in $(seq 1 90); do
    if curl -sf -m 3 http://127.0.0.1:8188/system_stats > /dev/null 2>&1; then
        PID=$(pgrep -f "python main.py" | head -1)
        echo "ComfyUI поднялся за ~$((i*2))с, pid $PID"
        tr '\0' '\n' < "/proc/$PID/environ" | grep -q '^IT_MOTION_SOURCE=' \
            && echo "ВНИМАНИЕ: переменная всё же задана!" \
            || echo "IT_MOTION_SOURCE не задан — режим стоковый, верно"
        exit 0
    fi
    sleep 2
done
echo "НЕ поднялся за 180с:"; tail -20 "$LOG"; exit 1
