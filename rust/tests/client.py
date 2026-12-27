# Test client: layer/mc.py with a choice of server (rust = hands.exe, python = hands_mcp.py) and calls that do not wait for the answer.
import sys,os,json,base64,subprocess,threading,queue,time,ctypes as C,ctypes.wintypes as W
ROOT=r'U:\many-hands'; OUT=ROOT+r'\rust\tests\out'; D=ROOT+r'\explorer_test'; sys.path.insert(0,ROOT+r'\layer'); sys.stdout.reconfigure(encoding='utf8')
import hands as H
class MC:
    def __init__(s,kind='rust',env=None):
        cmd=[ROOT+r'\hands.exe'] if kind=='rust' else [sys.executable,ROOT+r'\hands_mcp.py']; s.err=open(OUT+rf'\err_{kind}_{time.time_ns()}.txt','w+',encoding='utf8')
        s.p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=s.err,text=True,encoding='utf8',env={**os.environ,**(env or {})}); s.i=0; s.got={}; s.raw=[]; s.cv=threading.Condition(); threading.Thread(target=s.read,daemon=True).start()
        s.init=s.rq('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='t',version='1'))); s.w(dict(jsonrpc='2.0',method='notifications/initialized'))
    def read(s):
        for l in s.p.stdout:
            r=json.loads(l)
            with s.cv: s.raw.append(r.get('id')); s.got[r.get('id')]=r; s.cv.notify_all()
        with s.cv: s.got['end']=1; s.cv.notify_all()
    def w(s,o): s.p.stdin.write(json.dumps(o)+'\n'); s.p.stdin.flush()
    lock=threading.Lock()
    def post(s,m,p):
        with s.lock: s.i+=1; i=s.i; s.w(dict(jsonrpc='2.0',id=i,method=m,params=p)); return i
    def wait(s,i,t=120):
        with s.cv:
            if not s.cv.wait_for(lambda:i in s.got or 'end' in s.got,t) or i not in s.got: raise RuntimeError('no answer')
            return s.got.pop(i)
    def rq(s,m,p,t=120): r=s.wait(s.post(m,p),t); return r.get('result',r)
    def start(s,t,**a): return s.post('tools/call',dict(name=t,arguments=a))
    def full(s,t,png=None,**a):
        r=s.rq('tools/call',dict(name=t,arguments=a)); s.kb=0; s.isError=r.get('isError'); o=[]
        for c in r.get('content',[]):
            if c['type']=='text': o.append(c['text'])
            else:
                b=base64.b64decode(c['data']); s.kb=len(b)/1024
                if png: open(OUT+'\\'+png,'wb').write(b)
        return o
    def __call__(s,t,png=None,**a): return ' '.join(s.full(t,png,**a))
    def end(s): s.p.stdin.close(); s.p.wait(10)
    def mem(s):
        class M(C.Structure): _fields_=[('cb',W.DWORD),('pf',W.DWORD)]+[(n,C.c_size_t) for n in 'pws ws a b c d page ppage priv'.split()]
        k=C.WinDLL('kernel32'); k.OpenProcess.restype=W.HANDLE; h=k.OpenProcess(0x410,0,s.p.pid); m=M(); m.cb=C.sizeof(m); C.WinDLL('psapi').GetProcessMemoryInfo(W.HANDLE(h),C.byref(m),m.cb); f=[W.FILETIME() for _ in range(4)]; k.GetProcessTimes(W.HANDLE(h),*[C.byref(q) for q in f]); k.CloseHandle(W.HANDLE(h))
        return dict(ws=round(m.ws/2**20,1),private=round(m.priv/2**20,1),peak=round(m.pws/2**20,1),cpu=round(sum((q.dwHighDateTime<<32|q.dwLowDateTime) for q in f[2:])/1e7,3))
def refill(): subprocess.run([sys.executable,'-c',"exec(open(r'U:\\many-hands\\layer\\ex_open.py',encoding='utf8').read().split('def cab')[0])"],cwd=ROOT+r'\layer')
SHELL=H.pid_of(H.u.FindWindowW('Shell_TrayWnd',None))
def explorer(m,png=None,**a): # opens explorer_test through the tool, returns window and pid; both are this test's own
    t=time.time(); r=m('open_program',png,program='explorer',file=D,**a); m.t=round(time.time()-t,2); h=int([l for l in m('list_windows').split('\n') if 'explorer_test' in l][0].split()[1].rstrip(':')); p=H.pid_of(h); assert p!=SHELL; return h,p,r
def close(pid): # like a human: a killed Explorer leaves its transfers hanging in the shell for ever
    assert pid!=SHELL; import ctypes as C; time.sleep(1); l=[]
    @C.WINFUNCTYPE(C.c_bool,H.W.HWND,H.W.LPARAM)
    def f(h,_):
        if H.pid_of(int(h or 0))==pid and H.u.IsWindowVisible(H.W.HWND(int(h))): l.append(int(h))
        return True
    H.u.EnumWindows(f,0); [H.u.PostMessageW(H.W.HWND(h),0x10,0,0) for h in l]
    k=C.windll.kernel32; k.OpenProcess.restype=C.c_void_p; p=k.OpenProcess(0x100000,0,pid)
    if p:
        gone=k.WaitForSingleObject(C.c_void_p(p),6000)==0; k.CloseHandle(C.c_void_p(p))
        if not gone and not any(H.u.IsWindow(H.W.HWND(h)) and H.cls(h)=='CabinetWClass' for h in l): os.kill(pid,9)
def cover(r,z=-1): # my own test window over everything in r
    c=subprocess.Popen([ROOT+r'\layer\host.exe'],stdout=subprocess.PIPE,text=True); hh=int(c.stdout.readline().split()[1]); H.u.SetWindowPos(H.W.HWND(hh),H.W.HWND(z),r[0],r[1],r[2]-r[0],r[3]-r[1],0x10); return c,hh
