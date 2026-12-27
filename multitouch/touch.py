# one place that owns all fingers: Windows wants every contact of the injector in each frame
import ctypes as C, threading, time, math
from ctypes import wintypes as W
u=C.WinDLL('user32',use_last_error=True); u.SetProcessDpiAwarenessContext(C.c_void_p(-4))
class PI(C.Structure): _fields_=[('type',C.c_uint32),('id',C.c_uint32),('frame',C.c_uint32),('flags',C.c_uint32),('dev',C.c_void_p),('hwnd',C.c_void_p),('px',W.POINT),('him',W.POINT),('pxr',W.POINT),('himr',W.POINT),('time',C.c_uint32),('hist',C.c_uint32),('inp',C.c_int32),('keys',C.c_uint32),('perf',C.c_uint64),('chg',C.c_int32)]
class TI(C.Structure): _fields_=[('p',PI),('tf',C.c_uint32),('tm',C.c_uint32),('rc',W.RECT),('rcr',W.RECT),('ori',C.c_uint32),('pres',C.c_uint32)]
u.WindowFromPoint.argtypes=[W.POINT]; u.WindowFromPoint.restype=C.c_void_p; u.GetAncestor.argtypes=[C.c_void_p,C.c_uint]; u.GetAncestor.restype=C.c_void_p
u.GetForegroundWindow.restype=C.c_void_p; u.GetWindowRect.argtypes=[C.c_void_p,C.POINTER(W.RECT)]; u.GetWindowLongPtrW.argtypes=[C.c_void_p,C.c_int]; u.GetWindowLongPtrW.restype=C.c_ssize_t; u.SetWindowLongPtrW.argtypes=[C.c_void_p,C.c_int,C.c_ssize_t]; u.SetWindowPos.argtypes=[C.c_void_p,C.c_void_p]+[C.c_int]*4+[C.c_uint]
assert u.InitializeTouchInjection(10,3), C.get_last_error()   # 3 = no visual feedback
DOWN,UPD,UP=0x10006,0x20006,0x40000
def root(x,y): return u.GetAncestor(u.WindowFromPoint(W.POINT(int(x),int(y))),2)
class Fingers:
    def __init__(s,hwnd,fps=90): s.h=hwnd; s.jobs={}; s.mx=threading.Lock(); s.fps=fps; s.maxdown=0; s.log=[]; s.err=None; threading.Thread(target=s.loop,daemon=True).start()
    def org(s): r=W.RECT(); u.GetWindowRect(s.h,C.byref(r)); return r
    def stroke(s,fid,pts,speed=500):   # screen points; returns when the finger is lifted
        path=[pts[0]]
        for a,b in zip(pts,pts[1:]):
            n=max(1,round(math.dist(a,b)/(speed/s.fps))); path+=[(a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n) for k in range(1,n+1)]
        for p in pts:
            if root(*p)!=s.h: raise RuntimeError(f'point {p} is not on my window (covered or outside)')
        j=dict(path=path,i=0,ev=threading.Event(),err=None,t0=time.time())
        with s.mx:
            if fid in s.jobs: raise RuntimeError('this finger is busy')
            s.jobs[fid]=j
        j['ev'].wait(60)
        if j['err']: raise RuntimeError(j['err'])
        return j['t0'],time.time()
    def loop(s):
        nx=time.perf_counter()
        while 1:
            nx+=1/s.fps; time.sleep(max(0,nx-time.perf_counter()))
            with s.mx: js=list(s.jobs.items())
            if not js: nx=time.perf_counter(); continue
            a=(TI*len(js))()
            for c,(fid,j) in zip(a,js):
                n=len(j['path']); i=min(j['i'],n-1); x,y=map(round,j['path'][i]); c.p.type=2; c.p.id=fid; c.p.flags=DOWN if j['i']==0 else UP if j['i']>=n else UPD
                c.p.px=W.POINT(x,y); c.tm=7; c.rc=W.RECT(x-2,y-2,x+2,y+2); c.ori=90; c.pres=512
            s.maxdown=max(s.maxdown,len(js)); ok=u.InjectTouchInput(len(js),a); e=C.get_last_error()
            s.log.append((time.time(),[f for f,_ in js]))
            for fid,j in js:
                if not ok: j['err']=f'inject failed {e}'
                j['i']+=1
                if not ok or j['i']>len(j['path']):
                    with s.mx: s.jobs.pop(fid)
                    j['ev'].set()
