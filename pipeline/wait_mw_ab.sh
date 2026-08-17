#!/bin/bash
# Ждать оба выхода A/B (mw_gateON / mw_gateOFF), потом показать оконные строки гейта из лога.
OUT=/home/nikitalisin/comfyui/ComfyUI/output
LOG=/home/nikitalisin/comfyui/comfy_prev_latent.log
for i in $(seq 1 240); do   # до 2ч, шаг 30с
    ON=$(ls "$OUT"/mw_gateON*-audio.mp4 2>/dev/null | head -1)
    OFF=$(ls "$OUT"/mw_gateOFF*-audio.mp4 2>/dev/null | head -1)
    if [ -n "$ON" ] && [ -n "$OFF" ]; then
        echo "ГОТОВО: $ON  $OFF"
        echo "--- оконные строки гейта ---"
        grep -a "WanAudioTokenGate\] window\|Sampling .* frames in .* windows" "$LOG" | tail -10
        echo "--- ошибки ---"
        grep -a "Traceback\|RuntimeError\|CUDA" "$LOG" | tail -5
        exit 0
    fi
    sleep 30
done
echo "ТАЙМАУТ 2ч. Очередь:"
curl -s http://127.0.0.1:8188/queue | head -c 400
echo; echo "хвост лога:"; tail -15 "$LOG"
exit 1
