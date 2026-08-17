#!/bin/bash
PID=a22a626c-ada8-4fd9-86a5-abcc794f4e72
for i in $(seq 1 120); do
    s=$(curl -s -m 10 "http://127.0.0.1:8188/history/$PID" | python3 -c '
import json,sys
try: h=json.load(sys.stdin)
except Exception: print("wait"); raise SystemExit
r=h.get(sys.argv[1])
print("done" if r and r.get("status",{}).get("completed") else ("error" if r and r.get("status",{}).get("status_str")=="error" else "wait"))
' "$PID")
    [ "$s" = done ] && break
    [ "$s" = error ] && { echo ERROR; break; }
    sleep 15
done
echo "=== GATE_DEBUG ==="
grep 'GATE_DEBUG\|TokenGate\] window\|Sampling audio indices' "$HOME/comfyui/comfy_dbg.log" | head -40
