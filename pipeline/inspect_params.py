import json, sys
g = json.load(open(sys.argv[1]))
KEYS = ("denoise", "cfg", "steps", "strength", "shift", "seed", "scheduler", "sampler")
for n in g["nodes"]:
    t = n["type"]
    if not any(k in t for k in ("Sampler", "WanVideo", "MultiTalk", "ImageToVideo", "Wav2Vec", "Embeds")):
        continue
    wv = n.get("widgets_values")
    if isinstance(wv, dict):
        hits = {k: v for k, v in wv.items() if any(s in str(k).lower() for s in KEYS)}
    elif isinstance(wv, list):
        hits = wv
    else:
        hits = None
    if hits:
        print(f'[{n["id"]}] {t}: {hits}')
