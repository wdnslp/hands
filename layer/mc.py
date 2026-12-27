# tiny MCP client for tests: talks to hands_mcp.py exactly as Claude Code does
import subprocess,json,base64,sys
class MC:
    def __init__(s): s.p=subprocess.Popen([sys.executable,r'U:\many-hands\hands_mcp.py'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=open(r'U:\many-hands\layer\mcp_err.txt','w'),text=True,encoding='utf8'); s.i=0; s.rq('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='t',version='1'))); s.w(dict(jsonrpc='2.0',method='notifications/initialized'))
    def w(s,o): s.p.stdin.write(json.dumps(o)+'\n'); s.p.stdin.flush()
    def rq(s,m,p):
        s.i+=1; s.w(dict(jsonrpc='2.0',id=s.i,method=m,params=p))
        while True:
            l=s.p.stdout.readline()
            if not l: raise SystemExit('server died: '+open(r'U:\many-hands\layer\mcp_err.txt').read()[-1500:])
            r=json.loads(l)
            if r.get('id')==s.i: return r.get('result') or r
    def __call__(s,t,png=None,**a):
        r=s.rq('tools/call',dict(name=t,arguments=a)); o=[]
        for c in r.get('content',[]):
            if c['type']=='text': o.append(c['text'][:300])
            elif png: open(png,'wb').write(base64.b64decode(c['data']))
        return o or r
    def end(s): s.p.stdin.close(); s.p.wait(10)
