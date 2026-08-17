#!/bin/bash
PID=7544eaae-c1d2-4fb2-9e73-7c161b40505c
for i in $(seq 1 120); do
    s=$(curl -s -m 10 "http://127.0.0.1:8188/history/$PID" | python3 -c '
import json,sys
try: h=json.load(sys.stdin)
except Exception: print("wait"); raise SystemExit
r=h.get(sys.argv[1])
print("done" if r and r.get("status",{}).get("completed") else "wait")
' "$PID")
    [ "$s" = done ] && break
    sleep 15
done
echo "=== окна после фикса (ожидание: window 0,1,2 — по одному на окно) ==="
grep 'TokenGate\] window\|Sampling audio indices 0-25\|Sampling audio indices 16\|Sampling audio indices 32\|shorter than the clip' "$HOME/comfyui/comfy_dbg.log" | grep -v GATE_DEBUG | head -12
