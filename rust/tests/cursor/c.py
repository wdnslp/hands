import sys,json,subprocess,threading,time,base64,os,ctypes as C,ctypes.wintypes as W
from PIL import ImageGrab,Image
N=r'U:\many-hands\next'; u=C.WinDLL('user32'); u.SetProcessDpiAwarenessContext.argtypes=[C.c_void_p]; u.SetProcessDpiAwarenessContext(C.c_void_p(-4)); u.FindWindowW.restype=W.HWND
sys.stdout.reconfigure(encoding='utf8')
def pid_of(h): p=W.DWORD(); u.GetWindowThreadProcessId(W.HWND(h),C.byref(p)); return p.value
def rect(h): r=W.RECT(); u.GetWindowRect(W.HWND(h),C.byref(r)); return r.left,r.top,r.right,r.bottom
SHELL=pid_of(u.FindWindowW('Shell_TrayWnd',None))
class MC:
    def __init__(s,exe=N+r'\hands.exe'):
        s.p=subprocess.Popen([exe],stdin=-1,stdout=-1,text=True,encoding='utf8'); s.i=0; s.img=None; s.rq('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='t',version='1')))
    def rq(s,m,p):
        s.i+=1; s.p.stdin.write(json.dumps(dict(jsonrpc='2.0',id=s.i,method=m,params=p))+'\n'); s.p.stdin.flush()
        while True:
            l=s.p.stdout.readline()
            if not l: raise SystemExit('server died')
            r=json.loads(l)
            if r.get('id')==s.i: return r.get('result') or r
    def __call__(s,t,**a):
        r=s.rq('tools/call',dict(name=t,arguments=a)); o=[]
        for c in r['content']:
            if c['type']=='text': o.append(c['text'])
            else: s.img=base64.b64decode(c['data'])
        return ' '.join(o)
    def bg(s,t,**a): th=threading.Thread(target=lambda:s(t,**a)); th.start(); return th
    def end(s): s.p.stdin.close(); s.p.wait(10)
    def cpu(s):
        k=C.WinDLL('kernel32'); k.OpenProcess.restype=W.HANDLE; h=k.OpenProcess(0x1000,0,s.p.pid); f=[W.FILETIME() for _ in range(4)]; k.GetProcessTimes(W.HANDLE(h),*[C.byref(q) for q in f]); k.CloseHandle(W.HANDLE(h)); return sum((q.dwHighDateTime<<32|q.dwLowDateTime) for q in f[2:])/1e7
def grab(b): return ImageGrab.grab(b,include_layered_windows=True,all_screens=True)
def place(h,x,y,w,hh): u.SetWindowPos(W.HWND(h),W.HWND(-1),x,y,w,hh,0x10); time.sleep(.6)
def film(box,th,every=.03,most=6):
    t0=time.time(); o=[]
    while th.is_alive() and time.time()-t0<most: o.append((round(time.time()-t0,3),grab(box))); time.sleep(every)
    return o
def sheet(fr,name,cols=6,k=2):
    w,h=fr[0][1].size; from PIL import ImageDraw
    S=Image.new('RGB',(cols*w*k,((len(fr)+cols-1)//cols)*(h*k+14)),(60,0,60)); d=ImageDraw.Draw(S)
    for i,(t,f) in enumerate(fr): x,y=i%cols*w*k,i//cols*(h*k+14); S.paste(f.resize((w*k,h*k),0),(x,y+14)); d.text((x+2,y+1),str(t),fill=(255,255,255))
    S.save(N+'\\shots\\'+name)
def explorer(m):
    r=m('open_program',program='explorer',file=N+r'\files',my_name='Тест'); print(r); l=[l for l in m('list_windows').split('\n') if '"files' in l]; print(l); h=int(l[0].split()[1].rstrip(':')); p=pid_of(h); assert p!=SHELL; return h,p
def close(p): assert p!=SHELL; os.kill(p,9)
