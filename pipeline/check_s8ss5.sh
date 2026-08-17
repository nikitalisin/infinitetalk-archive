#!/bin/bash
echo "=== history 0b3d2bcf ==="
curl -s 'http://127.0.0.1:8188/history/0b3d2bcf-b854-4bb5-883c-c8910a8539ec' | python3 -c '
import json, sys
h = json.load(sys.stdin)
rec = h.get("0b3d2bcf-b854-4bb5-883c-c8910a8539ec")
if not rec:
    print("НЕТ В ИСТОРИИ (ComfyUI перезапускался или прервали)")
else:
    st = rec.get("status", {})
    print("status:", st.get("status_str"), "completed:", st.get("completed"))
    for m in st.get("messages", []):
        if m[0] in ("execution_error", "execution_interrupted"):
            print(json.dumps(m)[:600])
'
echo "=== процесс ==="
PID=$(pgrep -f "python main.py" | head -1)
ps -o pid,lstart -p "$PID"
echo "=== хвост лога ==="
tail -8 "$HOME/comfyui/comfy_prev_latent.log"
