import sys,time,subprocess,os; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8'); import hands as H,ctypes as C
A=list(sys.argv); u=H.u;W=H.W; P=[l.split('=')[1].strip() for l in open(r'U:\many-hands\programs.txt',encoding='utf8') if l.startswith('paint')][0]
p=subprocess.Popen([P]); time.sleep(3); h=[z for z in H.windows(p.pid) if H.cls(z)=='MSPaintApp'][0]; u.SetWindowPos(W.HWND(h),W.HWND(-1),2020,60,1500,900,0x10); time.sleep(1); X,Y,_,_=H.rect(h); old=W.POINT(); u.GetCursorPos(C.byref(old)); fg=u.GetForegroundWindow()
if 'layer' in sys.argv:
    sys.argv=['x','real']; src=open('px.py',encoding='utf8').read(); i=src.index('def put'); j=src.index('HAND_ONLY'); k=C.WinDLL('kernel32',use_last_error=True); PV=C.c_void_p; exec(src[i:j].replace('P,','PV,').replace('P)','PV)')); put(p.pid,r'U:\many-hands\layer\hands64.dll'); time.sleep(.5)
vx,vy,vw,vh=[u.GetSystemMetrics(i) for i in (76,77,78,79)]
def mv(x,y): u.mouse_event(0xC001,int((X+x-vx+.5)*65536/vw),int((Y+y-vy+.5)*65536/vh),0,0); time.sleep(.03)
def ck(x,y): mv(x,y); mv(x+1,y); u.mouse_event(2,0,0,0,0); time.sleep(.06); u.mouse_event(4,0,0,0,0); time.sleep(.4)
if H.pid_of(u.WindowFromPoint(W.POINT(X+524,Y+92)))==p.pid:
    'brush' in A or ck(524,92); time.sleep(.5); mv(560,310); time.sleep(.3); u.mouse_event(2,0,0,0,0); time.sleep(.08); [mv(560+i*20,310+i*20) for i in range(1,16)]; time.sleep(.08); u.mouse_event(4,0,0,0,0); time.sleep(.5); H.shot(H.rect(h)).save('r1.png')
u.SetCursorPos(old.x,old.y); u.SetForegroundWindow(W.HWND(fg)); p.kill()
