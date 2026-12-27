# finger.py draw <agent> <strokes.json> | finger.py look <out.png> | finger.py stats
import sys,json,os,urllib.request
a=sys.argv; q=dict(do=a[1])
if a[1]=='draw': q.update(agent=a[2],strokes=json.load(open(a[3],encoding='utf8')))
if a[1]=='look': q['png']=os.path.abspath(a[2])
print(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:47811',json.dumps(q).encode()),timeout=590).read().decode())
