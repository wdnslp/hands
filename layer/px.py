import sys,os,time,ctypes as C,ctypes.wintypes as W; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
src=open(r'U:\many-hands\layer\mc.py',encoding='utf8').read().replace("[sys.executable,r'U:\\many-hands\\hands_mcp.py']","[r'U:\\many-hands\\hands.exe']"); exec(src); import hands as H
u=H.u; P=C.c_void_p; k=C.WinDLL('kernel32',use_last_error=True)
def put(pid,dll):
    def sig(f,r,*a): f.restype=r; f.argtypes=a
    sig(k.OpenProcess,W.HANDLE,W.DWORD,W.BOOL,W.DWORD); sig(k.VirtualAllocEx,P,W.HANDLE,P,C.c_size_t,W.DWORD,W.DWORD); sig(k.WriteProcessMemory,W.BOOL,W.HANDLE,P,P,C.c_size_t,P); sig(k.CreateRemoteThread,W.HANDLE,W.HANDLE,P,C.c_size_t,P,P,W.DWORD,P); sig(k.GetModuleHandleW,W.HMODULE,W.LPCWSTR); sig(k.GetProcAddress,P,W.HMODULE,C.c_char_p); sig(k.WaitForSingleObject,W.DWORD,W.HANDLE,W.DWORD)
    h=k.OpenProcess(0x43A,False,pid); s=C.create_unicode_buffer(dll); m=k.VirtualAllocEx(h,None,C.sizeof(s),0x3000,4); k.WriteProcessMemory(h,m,s,C.sizeof(s),None); t=k.CreateRemoteThread(h,None,0,k.GetProcAddress(k.GetModuleHandleW('kernel32.dll'),b'LoadLibraryW'),m,0,None); k.WaitForSingleObject(t,10000)
HAND_ONLY='real' not in sys.argv
m=MC(); print(m('open_program',program='paint',look=True) if 1 else 0); h=[z for z in (lambda o:(u.EnumWindows(H.ENUM(lambda x,l:(o.append(x) if H.cls(x)=='MSPaintApp' else 0,True)[1]),0),o)[1])([])][0]; pid=H.pid_of(h)
u.SetWindowPos(W.HWND(h),W.HWND(-1),2020,60,1500,900,0x10); time.sleep(1); HAND_ONLY or put(pid,r'U:\many-hands\layer\trace64.dll'); time.sleep(1); m('look'); X,Y,_,_=H.rect(h); log=rf'U:\many-hands\layer\log\trace_{pid}.txt'
def mark(t): HAND_ONLY or open(log+'.marks','a').write(f'{k.GetTickCount()} {t}\n')
if HAND_ONLY:
    m.end(); a=H.Hand(1,pid); a.p('trace 2'); a.pos=(X+898,Y+90)
    for t in ['move 1 %d %d 0'%(X+898,Y+91),'move 1 %d %d 0'%(X+898,Y+92),'down 1 %d %d 0'%(X+898,Y+92),'up 1 %d %d 0'%(X+898,Y+92)]+(['move 1 %d %d 0'%(X+516,Y+92),'down 1 %d %d 0'%(X+516,Y+92),'up 1 %d %d 0'%(X+516,Y+92),'move 1 %d %d 0'%(X+560,Y+310),'down 1 %d %d 0'%(X+560,Y+310)]+['move 1 %d %d 0'%(X+560+i*30,Y+310+i*30) for i in range(1,11)]+['up 1 %d %d 0'%(X+860,Y+610)]):
        try: print(t,a.p(t),a.p('sync 1 300')); time.sleep(.1); print('alive',u.IsWindow(W.HWND(h)))
        except OSError as e: print('gone',e); break
    H.shot(H.rect(h)).save('r2.png') if u.IsWindow(W.HWND(h)) else 0; os.kill(pid,9); sys.exit()
old=W.POINT(); u.GetCursorPos(C.byref(old)); fg=u.GetForegroundWindow(); open(r'U:\many-hands\layer\log\all','w').close(); time.sleep(.4); H.Hand(1,pid).p('trace 2'); mark('REAL'); 
vx,vy,vw,vh=[u.GetSystemMetrics(q) for q in (76,77,78,79)]
def mv(x,y): u.mouse_event(0xC001,int((X+x-vx+.5)*65536/vw),int((Y+y-vy+.5)*65536/vh),0,0); time.sleep(.03)
mv(520,92); mv(522,92)
if H.pid_of(u.WindowFromPoint(W.POINT(X+525,Y+92)))==pid:
    u.mouse_event(2,0,0,0,0); time.sleep(.06); u.mouse_event(4,0,0,0,0); time.sleep(.5); mark('CANVAS'); mv(560,310); mv(562,312); u.mouse_event(2,0,0,0,0); time.sleep(.06); [mv(560+q*30,310+q*30) for q in range(1,9)]; u.mouse_event(4,0,0,0,0); time.sleep(.3); mark('WHEEL'); u.mouse_event(0x800,0,0,C.c_ulong(-120).value,0); time.sleep(.3); mark('RIGHT'); u.mouse_event(8,0,0,0,0); time.sleep(.05); u.mouse_event(16,0,0,0,0); time.sleep(.3); mark('ENDREAL'); 

os.remove(r'U:\many-hands\layer\log\all'); u.SetCursorPos(old.x,old.y); u.SetForegroundWindow(W.HWND(fg)); time.sleep(.5); m('look',png='r1.png'); mark('HAND'); m('click',x=898,y=92,png='r2.png'); time.sleep(.3); mark('END'); print(log); m.end(); os.kill(pid,9)
