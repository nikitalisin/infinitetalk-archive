#!/usr/bin/env python3
import sys, json, time, urllib.request
PID = sys.argv[1]
H = "http://127.0.0.1:8188"
for i in range(80):
    try:
        h = json.load(urllib.request.urlopen(f"{H}/history/{PID}", timeout=5))
    except Exception as e:
        h = {}
    if h:
        v = list(h.values())[0]
        print("ГОТОВО итер", i, "status:", v["status"]["status_str"])
        for k, o in v["outputs"].items():
            g = o.get("gifs") or o.get("images")
            if g:
                for f in g:
                    print("  out:", f.get("filename"), f.get("subfolder"), f.get("type"))
        sys.exit(0)
    try:
        q = json.load(urllib.request.urlopen(f"{H}/queue", timeout=5))
        r, p = len(q.get("queue_running", [])), len(q.get("queue_pending", []))
    except Exception:
        r = p = "?"
    print(f"[{i}] идёт (run={r} pend={p})", flush=True)
    time.sleep(20)
print("таймаут")
