#!/bin/bash
# Ждёт готовности прогона и сразу меряет кривую резкости.
PID="$1"
PY=/home/nikitalisin/kf_venv/bin/python
for i in $(seq 1 240); do   # до ~80 минут
    done_flag=$($PY - "$PID" <<'EOF'
import json, sys, urllib.request
pid = sys.argv[1]
try:
    with urllib.request.urlopen(f"http://127.0.0.1:8188/history/{pid}", timeout=10) as r:
        h = json.loads(r.read())
    print("1" if h.get(pid, {}).get("status", {}).get("completed") else "0")
except Exception:
    print("0")
EOF
)
    if [ "$done_flag" = "1" ]; then
        echo "=== прогон $PID завершён ==="
        echo "--- подтверждение режима motion-кадров из лога ---"
        grep -ih "motion-кадры\|откат на апстримный" /home/nikitalisin/comfyui/comfy_*.log | tail -6
        echo "--- крупный план границы (A / B / C) ---"
        $PY /home/nikitalisin/Downloads/keyframe_mask/boundary_zoom.py 2>&1 | grep -E "===|ИТОГ|пик скачка"
        exit 0
    fi
    sleep 20
done
echo "=== таймаут ожидания $PID ==="
exit 1
