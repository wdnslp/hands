import subprocess,json,base64,threading,time,sys
sys.stdout.reconfigure(encoding='utf8')
class Hand:
    def __init__(s):
        s.p=subprocess.Popen([r'U:\many-hands\hands.exe'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf8'); s.i=0
        s.rq('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='t',version='1'))); s.w(dict(jsonrpc='2.0',method='notifications/initialized'))
    def w(s,o): s.p.stdin.write(json.dumps(o)+'\n'); s.p.stdin.flush()
    def rq(s,m,p):
        s.i+=1; s.w(dict(jsonrpc='2.0',id=s.i,method=m,params=p))
        while True:
            l=s.p.stdout.readline()
            if not l: raise RuntimeError('hands.exe died')
            r=json.loads(l)
            if r.get('id')==s.i: return r.get('result') or r
    def __call__(s,t,png=None,**a):
        r=s.rq('tools/call',dict(name=t,arguments=a)); o=[]; n=0
        for c in r.get('content',[]):
            if c['type']=='text': o.append(c['text'])
            elif png: open(png,'wb').write(base64.b64decode(c['data']))
        return '\n'.join(o) or json.dumps(r)[:500]
