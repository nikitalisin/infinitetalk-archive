import json, urllib.request
h = json.loads(urllib.request.urlopen("http://127.0.0.1:8188/history?max_items=8", timeout=10).read())
print("записей:", len(h))
for k, v in h.items():
    st = v.get("status", {})
    print("=" * 60)
    print(k[:8], "status:", st.get("status_str"), "completed:", st.get("completed"))
    for m in st.get("messages", []):
        kind = m[0]
        if kind in ("execution_error", "execution_interrupted", "execution_cached"):
            d = m[1] if len(m) > 1 else {}
            if kind == "execution_cached":
                continue
            print("  ", kind, "| node", d.get("node_id"), d.get("node_type"))
            print("   exception:", str(d.get("exception_type")), str(d.get("exception_message"))[:400])
            tb = d.get("traceback") or []
            for line in tb[-6:]:
                print("      ", str(line).rstrip()[:160])
