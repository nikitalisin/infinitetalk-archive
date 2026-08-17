import json, urllib.request
q = json.loads(urllib.request.urlopen("http://127.0.0.1:8188/queue", timeout=10).read())
for tag, items in (("RUN", q["queue_running"]), ("PEND", sorted(q["queue_pending"], key=lambda x: x[0]))):
    for it in items:
        p = it[2]
        s = p.get("128", {}).get("inputs", {})
        v = p.get("192", {}).get("inputs", {})
        e = p.get("194", {}).get("inputs", {})
        print(tag, it[1][:8],
              "| out=", p.get("131", {}).get("inputs", {}).get("filename_prefix"),
              "| video=", p.get("373", {}).get("inputs", {}).get("video"),
              "| N=", p.get("270", {}).get("inputs", {}).get("value"),
              "| WxH=", p.get("245", {}).get("inputs", {}).get("value"),
              "x", p.get("246", {}).get("inputs", {}).get("value"))
        print("     sampler: denoise=", s.get("denoise_strength"), "start_step=", s.get("start_step"),
              "seed=", s.get("seed"), "| model <-", s.get("model"),
              "| window=", v.get("frame_window_size"), "motion=", v.get("motion_frame"))
        print("     194: audio_token_gate=", e.get("audio_token_gate"),
              "| ref_target_masks_video <-", e.get("ref_target_masks_video"))
        for k, n in sorted(p.items()):
            if n["class_type"] in ("WanVideoAudioTokenGate", "CreateShapeMask"):
                print(f"     {k} {n['class_type']}: {json.dumps(n['inputs'], ensure_ascii=False)}")
if not q["queue_running"] and not q["queue_pending"]:
    print("очередь пуста")
