import json, urllib.request
HOST='http://127.0.0.1:8188'
q=json.loads(urllib.request.urlopen(HOST+'/queue',timeout=10).read())
print('running', len(q['queue_running']), 'pending', len(q['queue_pending']))
for r in q['queue_running']:
    print('  RUNNING pid', r[1])
for r in q['queue_pending']:
    print('  PENDING pid', r[1])
try:
    pr=json.loads(urllib.request.urlopen(HOST+'/prompt',timeout=10).read())
    print('exec_info', pr.get('exec_info'))
except Exception as e:
    print('prompt info err', e)
