#!/usr/bin/env bash
# Ждём завершения прогона black_mouth: пуллим /history/<pid> пока не появятся outputs.
PID="424a3479-2ec3-4c9a-82fa-702a57370969"
H="http://127.0.0.1:8188"
OUT="/home/nikitalisin/comfyui/ComfyUI/output"
for i in $(seq 1 120); do   # до ~60 мин (30с * 120)
  done=$(curl -s -m 5 "$H/history/$PID" 2>/dev/null | python3 -c "
import json,sys
try:
    d=json.load(sys.stdin)
except: print('WAIT'); sys.exit()
if not d: print('WAIT'); sys.exit()
h=d.get('$PID',{})
st=h.get('status',{})
if st.get('completed'): print('DONE')
elif st.get('status_str')=='error': print('ERROR')
else: print('RUN')
" 2>/dev/null)
  if [ "$done" = "DONE" ]; then
    echo "=== ГОТОВО ==="
    ls -lat "$OUT" | grep -i black_mouth | head
    exit 0
  fi
  if [ "$done" = "ERROR" ]; then
    echo "=== ОШИБКА в прогоне ==="
    curl -s -m 5 "$H/history/$PID" | python3 -c "import json,sys;d=json.load(sys.stdin);print(json.dumps(d.get('$PID',{}).get('status',{}),ensure_ascii=False)[:800])"
    exit 1
  fi
  sleep 30
done
echo "=== ТАЙМАУТ мониторинга (60 мин), проверь вручную ==="
exit 2
