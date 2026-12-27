"""MCP server: an agent's own mouse and keyboard in allowed Windows programs. The human's mouse, keyboard and active window stay his."""
import os, sys, time, io, threading, subprocess, ctypes as C, ctypes.wintypes as W
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,'layer'))
import hands as H, cursors as K; from arrow import Arrow
from PIL import Image as PI
from mcp.server.mcpserver import MCPServer, Image
DLL=os.path.join(HERE,'layer','hands64.dll'); k=C.WinDLL('kernel32',use_last_error=True); u=H.u; P=C.c_void_p; sig=K.sig
sig(k.OpenProcess,W.HANDLE,W.DWORD,W.BOOL,W.DWORD); sig(k.CloseHandle,W.BOOL,W.HANDLE); sig(k.QueryFullProcessImageNameW,W.BOOL,W.HANDLE,W.DWORD,W.LPWSTR,P); sig(k.IsWow64Process,W.BOOL,W.HANDLE,P)
sig(k.VirtualAllocEx,P,W.HANDLE,P,C.c_size_t,W.DWORD,W.DWORD); sig(k.WriteProcessMemory,W.BOOL,W.HANDLE,P,P,C.c_size_t,P); sig(k.CreateRemoteThread,W.HANDLE,W.HANDLE,P,C.c_size_t,P,P,W.DWORD,P); sig(k.GetModuleHandleW,W.HMODULE,W.LPCWSTR); sig(k.GetProcAddress,P,W.HMODULE,C.c_char_p); sig(k.WaitForSingleObject,W.DWORD,W.HANDLE,W.DWORD); sig(k.CreateMutexW,W.HANDLE,P,W.BOOL,W.LPCWSTR)
sig(u.PrintWindow,W.BOOL,W.HWND,W.HDC,W.UINT); sig(u.GetWindow,W.HWND,W.HWND,W.UINT); sig(u.InternalGetWindowText,C.c_int,W.HWND,W.LPWSTR,C.c_int); u.GetWindowLongW.argtypes=[W.HWND,C.c_int]
def allowed():
    d={}
    for l in open(os.path.join(HERE,'programs.txt'),encoding='utf-8-sig'):
        l=l.strip()
        if l and l[0]!='#' and '=' in l: a,b=l.split('=',1); d[a.strip().lower()]=os.path.normcase(b.strip())
    return d
def exe(pid):
    h=k.OpenProcess(0x1000,False,pid)
    if not h: return ''
    b=C.create_unicode_buffer(1024); n=W.DWORD(1024); k.QueryFullProcessImageNameW(h,0,b,C.byref(n)); k.CloseHandle(h); return os.path.normcase(b.value)
def shell(): return H.pid_of(u.FindWindowW('Shell_TrayWnd',None))
def name(h): b=C.create_unicode_buffer(300); u.InternalGetWindowText(h,b,300); return b.value
def layer(pid):
    if os.path.exists(rf'\\.\pipe\hands-{pid}'): return
    if exe(pid) not in allowed().values(): raise ValueError('this program is not in programs.txt; only the owner adds programs there')
    if pid==shell(): raise ValueError('this Explorer process is the Windows shell itself (taskbar, desktop); open a separate one with open_program("explorer", folder)')
    h=k.OpenProcess(0x43A,False,pid)
    if not h: raise ValueError('Windows does not let the layer in: the program runs as administrator or is protected')
    try:
        w=W.BOOL(); k.IsWow64Process(h,C.byref(w))
        if w.value: raise ValueError('32-bit programs are not supported yet')
        s=C.create_unicode_buffer(DLL); m=k.VirtualAllocEx(h,None,C.sizeof(s),0x3000,4); k.WriteProcessMemory(h,m,s,C.sizeof(s),None)
        t=k.CreateRemoteThread(h,None,0,k.GetProcAddress(k.GetModuleHandleW('kernel32.dll'),b'LoadLibraryW'),m,0,None); k.WaitForSingleObject(t,15000)
    finally: k.CloseHandle(h)
class S: slot=0; mutex=None; name=''; arrow=None; hand=None; top=0; pid=0; frame=(0,0,0,0); scale=1.0; pos=None
LOCK=threading.RLock()
def agent():
    if not S.slot:
        for i in range(1,33):
            m=k.CreateMutexW(None,False,f'Local\\HandsAgent{i}')
            if C.get_last_error()!=183: S.slot,S.mutex=i,m; break
            k.CloseHandle(m)
    if not S.arrow: S.name=S.name or f'Клод {S.slot}'; S.arrow=Arrow(S.name,slot=S.slot)
def main_of(pid):
    w=[h for h in H.windows(pid) if name(h) and not u.GetWindow(h,4) and (lambda r:r[2]-r[0]>150 and r[3]-r[1]>100 or u.IsIconic(W.HWND(h)))(H.rect(h))]
    return max(w,key=lambda h:(H.rect(h)[2]-H.rect(h)[0])*(H.rect(h)[3]-H.rect(h)[1])) if w else 0
def use(top):
    pid=H.pid_of(top); layer(pid); agent(); old=S.arrow.pos if S.hand else None; S.arrow.pid=pid; S.hand=H.Hand(S.slot,pid); S.top,S.pid=top,pid
    if u.IsIconic(W.HWND(top)): u.ShowWindow(W.HWND(top),4); time.sleep(.3)
    r=H.rect(top); S.hand.pos=old if old and old[0]>-800 else ((r[0]+r[2])//2,(r[1]+r[3])//2); S.hand.arrow=S.arrow; S.arrow.pos=S.hand.pos
def grab(h):
    x,y,r,b=H.rect(h); w,hh=r-x,b-y
    if w<=0 or hh<=0 or w>8000 or hh>8000: return None
    dc,bm,bits,old=K.dib(w,hh); ok=u.PrintWindow(h,dc,2); raw=C.string_at(bits,w*hh*4); K.g.SelectObject(dc,old); K.g.DeleteObject(bm); K.g.DeleteDC(dc); return PI.frombytes('RGB',(w,hh),raw,'raw','BGRX') if ok else None
def parts():
    if not u.IsWindow(W.HWND(S.top)): S.top=main_of(S.pid)
    if not S.top: raise ValueError('the program has no window any more')
    out=[]
    for h in H.windows(S.pid): # from the top down to the main window: menus, dialogs, hints lie above it
        out.append(h)
        if h==S.top: break
    out=[h for h in out if h==S.top or (not (u.GetWindowLongW(h,-20)&0x20) and min(H.rect(h)[2]-H.rect(h)[0],H.rect(h)[3]-H.rect(h)[1])>8)]
    dlg=[h for h in H.windows(S.pid) if h not in out and name(h) and u.IsWindowEnabled(W.HWND(h)) and not u.IsWindowEnabled(W.HWND(S.top))]; return dlg+out
def solid(h): # without the invisible frame Windows keeps around a window
    e=H.rect(h); r=W.RECT()
    if C.windll.dwmapi.DwmGetWindowAttribute(W.HWND(h),9,C.byref(r),16): return e
    q=(max(e[0],r.left),max(e[1],r.top),min(e[2],r.right),min(e[3],r.bottom)); return q if q[2]>q[0] and q[3]>q[1] else e
def view():
    w=parts(); rs=[solid(h) for h in w]; f=(min(r[0] for r in rs),min(r[1] for r in rs),max(r[2] for r in rs),max(r[3] for r in rs)); im=PI.new('RGB',(f[2]-f[0],f[3]-f[1]),(60,60,60))
    for h,r in list(zip(w,rs))[::-1]:
        q=grab(h)
        if q: e=H.rect(h); im.paste(q.crop((r[0]-e[0],r[1]-e[1],r[2]-e[0],r[3]-e[1])),(r[0]-f[0],r[1]-f[1]))
    a=S.arrow; c,hs=K.load('Arrow'); c=K.tint(c,a.c); p=S.hand.pos
    if f[0]<=p[0]<f[2] and f[1]<=p[1]<f[3]: im.paste(c,(p[0]-f[0]-hs[0],p[1]-f[1]-hs[1]),c)
    S.frame=f; S.scale=max(1.0,max(im.width/1568,im.height/1200)); 
    if S.scale>1: im=im.resize((round(im.width/S.scale),round(im.height/S.scale)),PI.LANCZOS)
    o=io.BytesIO(); im.save(o,'PNG'); return Image(data=o.getvalue(),format='png'),im
def pt(x,y): return round(S.frame[0]+x*S.scale),round(S.frame[1]+y*S.scale)
def need():
    if not S.hand: raise ValueError('no program yet: call open_program or use_window first')
def done(r,look,wait=.35):
    t={'ok':'ok','busy':'the program has not answered yet: it is busy, or a person is dragging something in this very pane'}.get(r,r)
    if not look: return t
    time.sleep(wait); return [t,view()[0]]
mcp=MCPServer('hands',instructions='''Your OWN mouse and keyboard in a Windows program, next to the human: his cursor, keys and active window are never taken, and he may play or work at the same time, also with another window on top of yours.
Start with open_program or use_window; both return a picture. x, y are always pixels of the LAST picture you got. Every action returns a fresh picture (look=false skips it).
Programs with their own MCP (Altium): use that for data and bulk edits, and this for dialogs, panels and checking what the screen shows.
Shared with the human: clipboard, undo history, selection inside a file list. Ask him before ctrl+c / ctrl+v if it matters. In Explorer use shift+right click for the full menu: the short Windows 11 menu ignores your clicks.''')
@mcp.tool()
def list_windows() -> str:
    """Open windows of the allowed programs, plus the names that open_program accepts."""
    al=allowed(); inv={v:n for n,v in al.items()}; out=[]; seen=set()
    def f(h,l):
        if u.IsWindowVisible(W.HWND(h)):
            p=H.pid_of(h)
            if p not in seen:
                seen.add(p); e=exe(p)
                if e in inv and p!=shell(): m=main_of(p); m and out.append(f'window {m}: {inv[e]}, "{name(m)}"')
        return True
    u.EnumWindows(H.ENUM(f),0); return '\n'.join(out+['open_program names: '+', '.join(al)])
@mcp.tool()
def open_program(program: str, file: str = '', my_name: str = ''):
    """Start an allowed program for yourself, optionally with a file or folder. It opens without taking the human's active window. my_name: short label on your cursor."""
    with LOCK:
        al=allowed(); p=al.get(program.lower()); fg=u.GetForegroundWindow()
        if not p: raise ValueError(f'not in programs.txt: {program}. Allowed: {", ".join(al)}')
        if my_name and not S.arrow: S.name=my_name[:16]
        si=subprocess.STARTUPINFO(); si.dwFlags|=1; si.wShowWindow=4; env=dict(os.environ,HANDS_QUIET='1')
        if program.lower()=='explorer':
            cab=lambda:{h for h in all_top() if H.cls(h)=='CabinetWClass' and H.pid_of(h)!=shell()}
            b=cab(); subprocess.Popen(f'explorer.exe /separate,"{file or os.path.expanduser("~")}"',startupinfo=si); end=time.time()+15; n=set()
            while not n and time.time()<end: time.sleep(.2); n=cab()-b
            if not n: raise ValueError('Explorer did not open a separate window')
            time.sleep(1); use(n.pop())
        else:
            q=subprocess.Popen([p]+([file] if file else []),cwd=os.path.dirname(p),env=env,startupinfo=si,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(.4)
            if q.poll() is not None: raise ValueError('the program closed at once; perhaps it is already open: see list_windows')
            layer(q.pid); end=time.time()+90; t=0; same=0
            while time.time()<end and same<6:
                time.sleep(.5); m=main_of(q.pid); same=same+1 if m and m==t and H.rect(m)[2]-H.rect(m)[0]>800 else 0; t=m
                if q.poll() is not None: raise ValueError('the program closed while starting')
            if not t: raise ValueError('no window appeared in 90 s')
            use(t)
        if fg and H.pid_of(u.GetForegroundWindow() or 0)==S.pid: S.hand.p(f'giveback 0 {fg}') # the human keeps his window
        return [f'open: "{name(S.top)}", you are "{S.name}"',view()[0]]
def all_top(): o=[]; u.EnumWindows(H.ENUM(lambda h,l:(o.append(h) if u.IsWindowVisible(W.HWND(h)) else 0,True)[1]),0); return o
@mcp.tool()
def use_window(window: int, my_name: str = ''):
    """Work in a window that is already open (number from list_windows). The human may be using it too."""
    with LOCK:
        if my_name and not S.arrow: S.name=my_name[:16]
        use(window); return [f'working in "{name(S.top)}", you are "{S.name}"',view()[0]]
@mcp.tool()
def look(wait_seconds: float = 0):
    """Fresh picture of your program with its open menus and dialogs, also when the human's windows cover it."""
    with LOCK: need(); time.sleep(min(wait_seconds,30)); return view()[0]
@mcp.tool()
def click(x: int, y: int, button: str = 'left', times: int = 1, hold: str = '', look: bool = True):
    """Click. button: left, right, middle. times=2 for a double click. hold: keys kept down, such as 'ctrl' or 'shift'."""
    with LOCK:
        need(); b={'left':0,'right':1,'middle':2}[button]; q=pt(x,y); ks=[S.hand.VK[i] for i in hold.lower().split('+') if i]; S.hand.move(*q); [S.hand.p(f'kd {S.slot} {i}') for i in ks]
        try: r=S.hand.click(*q,b,max(1,min(times,3)))
        finally: [S.hand.p(f'ku {S.slot} {i}') for i in ks[::-1]]
        return done(r,look)
@mcp.tool()
def move(x: int, y: int, look: bool = True):
    """Move without pressing: opens submenus, shows hints."""
    with LOCK: need(); return done(S.hand.move(*pt(x,y)),look,.6)
@mcp.tool()
def drag(x: int, y: int, to_x: int, to_y: int, look: bool = True):
    """Press the left button at x, y, carry to to_x, to_y and let go."""
    with LOCK: need(); return done(S.hand.drag(*pt(x,y),*pt(to_x,to_y)),look)
@mcp.tool()
def scroll(x: int, y: int, clicks: int, hold: str = '', look: bool = True):
    """Mouse wheel at x, y: positive is up, negative is down. hold='ctrl' to zoom."""
    with LOCK:
        need(); ks=[S.hand.VK[i] for i in hold.lower().split('+') if i]; S.hand.move(*pt(x,y)); [S.hand.p(f'kd {S.slot} {i}') for i in ks]; r=S.hand.wheel(*pt(x,y),max(-30,min(clicks,30))); [S.hand.p(f'ku {S.slot} {i}') for i in ks[::-1]]; return done(r,look)
@mcp.tool()
def type_text(text: str, look: bool = True):
    """Type text where you clicked last. A line break presses Enter."""
    with LOCK:
        need(); r='ok'
        for i,l in enumerate(text.split('\n')):
            if i: S.hand.key('enter')
            if l: r=S.hand.type(l)
        return done(r,look)
@mcp.tool()
def press_keys(keys: str, look: bool = True):
    """Press a key or a combination: 'enter', 'esc', 'ctrl+s', 'alt+f'. Several in a row: separate with spaces."""
    with LOCK:
        need(); r='ok'
        for q in keys.lower().split():
            bad=[i for i in q.split('+') if i not in S.hand.VK and len(i)!=1]
            if bad: raise ValueError(f'unknown key: {bad[0]}. Known: {", ".join(S.hand.VK)} and single characters')
            r=S.hand.key(q)
        return done(r,look)
if __name__=='__main__': mcp.run()
