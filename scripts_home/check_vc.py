import json
p=json.load(open('/home/nikitalisin/ab_prompt.json'))
print('total nodes', len(p))
for k in ('130','131','315','299','301','317','307'):
    print(k, 'in prompt:', k in p)
print('131 inputs:', p.get('131',{}).get('inputs'))
print('315 inputs:', p.get('315',{}).get('inputs'))
