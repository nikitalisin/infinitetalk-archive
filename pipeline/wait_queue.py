#!/usr/bin/env python3
"""Ждёт, пока очередь ComfyUI опустеет. Отдельным файлом, потому что тот же код
инлайном через `wsl -- bash -lc "..."` разваливается на экранировании кавычек."""
import json, sys, time, urllib.request

H = "http://127.0.0.1:8188"
deadline = time.time() + (float(sys.argv[1]) if len(sys.argv) > 1 else 3600)

while time.time() < deadline:
    try:
        with urllib.request.urlopen(f"{H}/queue", timeout=10) as r:
            q = json.load(r)
        n = len(q.get("queue_running", [])) + len(q.get("queue_pending", []))
        print(f"[{time.strftime('%H:%M:%S')}] в работе+очереди: {n}", flush=True)
        if n == 0:
            print("ОЧЕРЕДЬ ПУСТА"); sys.exit(0)
    except Exception as e:
        print("опрос не удался:", e, flush=True)
    time.sleep(30)
print("ТАЙМАУТ"); sys.exit(2)
