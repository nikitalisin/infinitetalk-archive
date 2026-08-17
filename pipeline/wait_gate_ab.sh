#!/bin/bash
# Ждёт оба A/B прогона gate silence/zero, валится при execution_error.
PID_S=${1:-441701ba-2e15-4ab2-82b8-6ccdfe60cffa}
PID_Z=${2:-5706c28a-e30c-4b41-ba6f-3e40a5e3bf11}
H=http://127.0.0.1:8188

check() {  # $1 = prompt_id -> done|error|wait
    curl -s -m 10 "$H/history/$1" | python3 -c '
import json, sys
pid = sys.argv[1]
try:
    h = json.load(sys.stdin)
except Exception:
    print("wait"); raise SystemExit
rec = h.get(pid)
if not rec:
    print("wait"); raise SystemExit
st = rec.get("status", {})
if st.get("status_str") == "error":
    print("error")
elif st.get("completed"):
    print("done")
else:
    print("wait")
' "$1"
}

for i in $(seq 1 480); do
    s=$(check "$PID_S"); z=$(check "$PID_Z")
    echo "tick $i silence=$s zero=$z"
    if [ "$s" = error ] || [ "$z" = error ]; then
        echo "EXECUTION_ERROR"
        exit 1
    fi
    if [ "$s" = done ] && [ "$z" = done ]; then
        echo "ALL_DONE"
        exit 0
    fi
    sleep 30
done
echo TIMEOUT
exit 1
