"""An agent's own mouse and keyboard. The human's mouse is never moved.
Works in programs that already carry the layer; it does not put the layer anywhere by itself."""
import ctypes as C, ctypes.wintypes as W, os, time, threading, math, random
from PIL import ImageGrab
C.WinDLL('winmm').timeBeginPeriod(1)
u=C.WinDLL('user32',use_last_error=True); u.SetProcessDpiAwarenessContext.argtypes=[C.c_void_p]; u.SetProcessDpiAwarenessContext(C.c_void_p(-4))
u.WindowFromPoint.restype=W.HWND; u.WindowFromPoint.argtypes=[W.POINT]; u.GetForegroundWindow.restype=W.HWND
u.SendMessageW.argtypes=[W.HWND,W.UINT,W.WPARAM,C.c_void_p]; u.SendMessageW.restype=C.c_ssize_t
def cls(h): b=C.create_unicode_buffer(256); u.GetClassNameW(W.HWND(h),b,256); return b.value
def text(h): b=C.create_unicode_buffer(512); u.SendMessageW(h,0xD,512,b); return b.value
def pid_of(h): p=W.DWORD(); u.GetWindowThreadProcessId(W.HWND(h),C.byref(p)); return p.value
def rect(h): r=W.RECT(); u.GetWindowRect(W.HWND(h),C.byref(r)); return r.left,r.top,r.right,r.bottom
ENUM=C.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
def windows(pid):
    out=[]; u.EnumWindows(ENUM(lambda h,l:(out.append(h) if u.IsWindowVisible(W.HWND(h)) and pid_of(h)==pid else 0,True)[1]),0); return out
def children(h): out=[]; u.EnumChildWindows(W.HWND(h),ENUM(lambda c,l:(out.append(c),True)[1]),0); return out
class Pipe:
    def __init__(s,pid):
        for i in range(100):
            try: s.f=open(rf'\\.\pipe\hands-{pid}','r+b',buffering=0); break
            except OSError: time.sleep(.02)
        else: raise RuntimeError('this program has no layer')
        s.lk=threading.Lock()
    def __call__(s,t):
        with s.lk: s.f.write(t.encode()); return s.f.read(4096).decode()
class Hand:
    def __init__(s,id,pid,arrow=None): s.id=id; s.p=Pipe(pid); s.pos=(0,0); s.held=False; s.arrow=arrow
    def __setattr__(s,k,v):
        object.__setattr__(s,k,v)
        if k=='pos' and getattr(s,'arrow',None): s.arrow.pos=v
    def ev(s,t,sync=2000,patience=30):
        r=s.p(t)
        if r!='ok' or not sync: return r
        e=time.time()+patience
        while True: # 'busy' = somebody is dragging in this very pane, the agent waits for him
            r=s.p(f'sync {s.id} 200')
            if r=='ok' or time.time()>e: return r
    def move(s,x,y,ms=None,sync=2000,held=False):
        # quick start, soft landing, a slight arc; the last step is exactly on the spot
        x0,y0=s.pos; d=math.hypot(x-x0,y-y0); held=held or s.held
        if s.arrow and s.arrow.fresh: s.arrow.fresh=False
        T=(ms if ms is not None else min(260,55+5.5*math.sqrt(d))*(1.7 if held else 1))/1000 if d>1 else 0; t0=time.perf_counter(); r='ok'; k=0 if held or d<60 or not s.arrow else random.choice((-1,1))*min(.05*d,28); last=None
        while d>1:
            v=(time.perf_counter()-t0)/T if T>0 else 1
            if v>=1: break
            v=v**.72; e=v*v*v*(v*(6*v-15)+10); a=k*math.sin(math.pi*e); q=(round(x0+(x-x0)*e-(y-y0)/d*a),round(y0+(y-y0)*e+(x-x0)/d*a))
            if q!=last: s.pos=q; last=q; s.ev(f'move {s.id} {q[0]} {q[1]} 0',0)
            time.sleep(.004)
        s.pos=(x,y); r=s.ev(f'move {s.id} {x} {y} 0',sync); s.look(); return r
    def look(s):
        if s.arrow:
            m=s.p(f'state {s.id}'); s.arrow.shape=int(m.rsplit('cur=',1)[1]) if 'cur=' in m else 0
    def down(s,b=0,sync=2000):
        s.held=True
        if s.arrow: s.arrow.press=True
        return s.ev(f'down {s.id} {s.pos[0]} {s.pos[1]} {b}',sync)
    def up(s,b=0,sync=2000):
        s.held=False
        if s.arrow: s.arrow.press=False
        return s.ev(f'up {s.id} {s.pos[0]} {s.pos[1]} {b}',sync)
    def click(s,x,y,b=0,n=1):
        s.move(x,y); r=''
        for i in range(n): s.down(b); time.sleep(.03); r=s.up(b); time.sleep(.04)
        return r
    def drag(s,x,y,x2,y2,ms=None): s.move(x,y); s.down(); time.sleep(.05); s.move(x2,y2,ms); time.sleep(.05); return s.up()
    def wheel(s,x,y,n): s.move(x,y); return s.ev(f'wheel {s.id} {x} {y} {n*120}')
    def type(s,t):
        for c in t: r=s.ev(f'ch {s.id} {ord(c)}')
        return r
    VK=dict(enter=13,esc=27,tab=9,back=8,delete=46,home=36,end=35,left=37,up=38,right=39,down=40,ctrl=17,shift=16,alt=18,space=32,backspace=8,pgup=33,pgdn=34,insert=45,apps=93,**{f'f{i}':111+i for i in range(1,13)})
    def key(s,combo):
        v=[s.VK.get(x) or ord(x.upper()) for x in combo.split('+')]
        for x in v: r=s.ev(f'kd {s.id} {x}')
        for x in v[::-1]: r=s.ev(f'ku {s.id} {x}')
        return r
    def state(s): return s.p(f'state {s.id}')
def shot(box): return ImageGrab.grab(box,all_screens=True)
class Watch(threading.Thread):
    def __init__(s): super().__init__(daemon=True); s.fg=[]; s.go=True; s.n=0; s.hits=0; s.hands=[]; s.why=[]; s.moves=0; s.lastp=None
    def run(s):
        while s.go:
            f=u.GetForegroundWindow(); p=W.POINT(); u.GetCursorPos(C.byref(p)); s.n+=1; s.moves+=s.lastp is not None and s.lastp!=(p.x,p.y); s.lastp=(p.x,p.y)
            if f and (not s.fg or s.fg[-1]!=f):
                s.fg.append(f); q=u.WindowFromPoint(p); s.why.append((cls(f),'real mouse over it' if pid_of(q)==pid_of(f) else 'real mouse elsewhere','button' if any(u.GetAsyncKeyState(v)&0x8001 for v in (1,2)) else 'no button'))
            s.hits+=any(h.pos==(p.x,p.y) for h in s.hands); time.sleep(.004)
    def end(s): s.go=False; s.join(); return s.n,[(cls(x),pid_of(x)) for x in s.fg],s.hits
