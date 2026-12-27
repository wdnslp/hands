import ctypes as C,ctypes.wintypes as W,time,sys,os
u=C.WinDLL('user32'); g=C.WinDLL('gdi32'); u.SetProcessDpiAwarenessContext.argtypes=[C.c_void_p]; u.SetProcessDpiAwarenessContext(C.c_void_p(-4))
P=C.WINFUNCTYPE(C.c_ssize_t,W.HWND,W.UINT,W.WPARAM,W.LPARAM)
class WC(C.Structure): _fields_=[('s',W.UINT),('p',P),('a',C.c_int),('b',C.c_int),('i',W.HINSTANCE),('ic',W.HANDLE),('cu',W.HANDLE),('br',W.HANDLE),('m',W.LPCWSTR),('n',W.LPCWSTR)]
u.DefWindowProcW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM]; u.DefWindowProcW.restype=C.c_ssize_t
for f in (u.LoadCursorW,u.CreateWindowExW,u.CreateCursor,u.BeginPaint): f.restype=C.c_void_p
u.LoadCursorW.argtypes=[C.c_void_p,C.c_void_p]; u.SetCursor.argtypes=[C.c_void_p]; g.TextOutW.argtypes=[C.c_void_p,C.c_int,C.c_int,W.LPCWSTR,C.c_int]
u.CreateWindowExW.argtypes=[W.DWORD,W.LPCWSTR,W.LPCWSTR,W.DWORD]+[C.c_int]*4+[C.c_void_p]*4
L=lambda i:u.LoadCursorW(None,i)
AND=bytearray(b'\xff'*128); XOR=bytes(128)
for y in range(32):
    for x in range(32):
        if abs(x-16)<2 or abs(y-16)<2: AND[y*4+x//8]&=~(0x80>>x%8)
own=u.CreateCursor(None,16,16,32,32,bytes(AND),XOR)
Z=[('link',32649),('wait',32514),('size',32642),('own',0),('hang',32512),('cross',32515)] # 65 px wide each, y 50..130
def zone():
    p=W.POINT(); u.GetCursorPos(C.byref(p)); u.ScreenToClient(hw,C.byref(p)); return p.x//65 if 50<=p.y<130 and 0<=p.x<390 else -1
def proc(h,m,a,b):
    if m==0x20 and (b&0xffff)==1 and a==h:
        z=zone(); u.SetCursor(own if z==3 else L(Z[z][1] if z>=0 else 32512)); return 1
    if m==0x202 and zone()==4: time.sleep(float(os.environ.get('HANG','2'))); return 0
    if m==0xF:
        ps=C.create_string_buffer(80); d=u.BeginPaint(h,ps)
        for i,(n,_) in enumerate(Z): g.TextOutW(d,i*65+8,52,n,len(n))
        u.EndPaint(h,ps); return 0
    if m==2: u.PostQuitMessage(0)
    return u.DefWindowProcW(h,m,a,b)
pp=P(proc); wc=WC(p=pp,n='HandsCursorTest',br=6); u.RegisterClassW(C.byref(wc))
hw=u.CreateWindowExW(0x08000008,'HandsCursorTest','cursor test',0x00CF0000,1480,760,410,190,None,None,None,None)
ed=u.CreateWindowExW(0x200,'EDIT','',0x50010080,10,10,370,26,hw,None,None,None)
u.ShowWindow(hw,4); C.WinDLL(r'U:\many-hands\next\layer\hands64.dll'); print(os.getpid(),hw,flush=True)
m=W.MSG()
while u.GetMessageW(C.byref(m),None,0,0)>0: u.TranslateMessage(C.byref(m)); u.DispatchMessageW(C.byref(m))
