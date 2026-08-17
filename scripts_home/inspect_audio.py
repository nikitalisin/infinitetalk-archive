import json, urllib.request
p=json.load(open('/home/nikitalisin/ab_prompt.json'))
print('413 ->', p.get('413'))
print('414 ->', p.get('414'))
oi=json.loads(urllib.request.urlopen('http://127.0.0.1:8188/object_info/LoadAudio',timeout=15).read())['LoadAudio']['input']
print('LoadAudio input:', json.dumps(oi, ensure_ascii=False)[:800])
