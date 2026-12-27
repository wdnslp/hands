import sys,os,time,ctypes as C; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8'); import hands as H
src=open(r'U:\many-hands\layer\mc.py',encoding='utf8').read().replace("[sys.executable,r'U:\\many-hands\\hands_mcp.py']","[r'U:\\many-hands\\hands.exe']"); exec(src)
D=r'U:\many-hands\explorer_test'; m=MC(); m('open_program',program='explorer',file=D); h=int([l for l in m('list_windows')[0].split('\n') if 'explorer_test' in l][0].split()[1].rstrip(':')); pid=H.pid_of(h); m.end()
u=H.u;W=H.W; u.GetWindowLongPtrW.restype=C.c_longlong; u.FindWindowExW.restype=W.HWND; u.FindWindowExW.argtypes=[W.HWND,W.HWND,W.LPCWSTR,W.LPCWSTR]; w=None; n=[]
while True:
    w=u.FindWindowExW(-3,w,'MITMessageOnlyWindowClass',None)
    if not w: break
    n.append((hex(w),H.pid_of(w),u.GetWindowThreadProcessId(W.HWND(w),None)))
print('pid',pid,'MIT',[q for q in n if q[1]==pid],'others',len(n)); TOP='top' in sys.argv; u.SetWindowPos(W.HWND(h),W.HWND(-1 if TOP else 0),2020,60,1125,634,0x10); time.sleep(.6); r=H.rect(h); a=H.Hand(1,pid); a.p('trace 2'); x,y=r[0]+72,r[1]+114
print('under',[H.cls(c) for c in H.children(h) if H.rect(c)[0]<=x<H.rect(c)[2] and H.rect(c)[1]<=y<H.rect(c)[3]])
def props(w):
    o=[]; EP=C.WINFUNCTYPE(W.BOOL,W.HWND,C.c_void_p,C.c_void_p,C.c_void_p)
    def f(h,n,d,l):
        s=C.cast(n,C.c_wchar_p).value if n and n>0xffff else hex(n or 0); o.append((s,hex(d or 0))); return True
    u.EnumPropsExW.argtypes=[W.HWND,EP,C.c_void_p]; u.EnumPropsExW(w,EP(f),None); return o
if 'props' in sys.argv:
    a.p(f'move 1 {r[0]+628} {r[1]+404} 0'); a.p('sync 1 500'); a.p(f'down 1 {r[0]+628} {r[1]+404} 1'); a.p(f'up 1 {r[0]+628} {r[1]+404} 1'); time.sleep(1.5); w=None
    while True:
        w=u.FindWindowExW(-3,w,'MITMessageOnlyWindowClass',None)
        if not w: break
        if H.pid_of(w)==pid: print('MIT',hex(w),H.rect(w),hex(u.GetWindowLongPtrW(W.HWND(w),-21)&0xffffffffffff),props(w))
    for z in H.windows(pid):
        for q in [z]+H.children(z):
            if 'InputSite' in H.cls(q) or 'Microsoft.UI.Content' in H.cls(q): print(H.cls(q),hex(q),H.rect(q),props(q))
    import struct; k=C.WinDLL('kernel32'); k.OpenProcess.restype=C.c_void_p; k.ReadProcessMemory.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p]; ph=k.OpenProcess(0x410,False,pid)
    def rd(ad,n):
        b=C.create_string_buffer(n); return b.raw if k.ReadProcessMemory(ph,ad,b,n,None) else b''
    sites=[q for z in H.windows(pid) for q in H.children(z) if H.cls(q)=='InputSiteWindowClass']; bridges=[u.GetParent(W.HWND(q)) for q in sites]; want={int(q):('site',hex(q)) for q in sites}; want.update({int(b):('bridge',hex(b)) for b in bridges if b})
    w=None
    while True:
        w=u.FindWindowExW(-3,w,'MITMessageOnlyWindowClass',None)
        if not w: break
        if H.pid_of(w)!=pid: continue
        base=u.GetWindowLongPtrW(W.HWND(w),-21); seen={base}; level=[(base,'')]; found=[]
        for dep in range(4):
            nxt=[]
            for ad,path in level:
                d=rd(ad,0x200)
                for o in range(0,len(d)-7,8):
                    v=struct.unpack_from('<Q',d,o)[0]
                    if v in want: found.append((path+f'+{o:x}',want[v]))
                    elif 0x10000<v<0x7fffffffffff and v%8==0 and v not in seen and len(nxt)<4000: seen.add(v); nxt.append((v,path+f'+{o:x}->'))
            level=nxt
            if found and dep>=1: break
        print('MIT',hex(w),found[:8])
    os.kill(pid,9); sys.exit()
if 'real' in sys.argv:
    s=open(r'U:\many-hands\layer\px.py',encoding='utf8').read(); g={'C':C,'W':W,'P':C.c_void_p,'k':C.WinDLL('kernel32',use_last_error=True)}; exec(s[s.index('def put'):s.index('HAND_ONLY')],g); g['put'](pid,r'U:\many-hands\layer\trace64.dll'); time.sleep(.6)
    vx,vy,vw,vh=[u.GetSystemMetrics(q) for q in (76,77,78,79)]; old=W.POINT(); u.GetCursorPos(C.byref(old)); fg=u.GetForegroundWindow(); k=g['k']; L=rf'U:\many-hands\layer\log\trace_{pid}.txt'
    def mv(x,y): u.mouse_event(0xC001,int((x-vx+.5)*65536/vw),int((y-vy+.5)*65536/vh),0,0); time.sleep(.04)
    fx,fy=r[0]+628,r[1]+404; mv(fx,fy-2); mv(fx,fy); assert H.pid_of(u.WindowFromPoint(W.POINT(fx,fy)))==pid; u.mouse_event(8,0,0,0,0); time.sleep(.05); u.mouse_event(16,0,0,0,0); time.sleep(1.2); open(r'U:\many-hands\layer\log\all','w').close(); time.sleep(.3); t0=k.GetTickCount()
    q=min((H.rect(z) for z in H.windows(pid) if 'Popup' in H.cls(z)),key=lambda v:v[1]); x,y=q[0]+174,q[1]+34
    mv(q[0]+174,q[1]+110); mv(x,y+3); mv(x,y); time.sleep(.2); u.mouse_event(2,0,0,0,0); time.sleep(.05); u.mouse_event(4,0,0,0,0); time.sleep(.8); os.remove(r'U:\many-hands\layer\log\all'); print('EDITS',[H.cls(c) for c in H.children(h)].count('Edit')); u.SetCursorPos(old.x,old.y); u.SetForegroundWindow(W.HWND(fg)); os.kill(pid,9)
    print(t0,L); sys.exit()
def go(l):
    for t in l: print(t,a.p(t),a.p('sync 1 500')); time.sleep(.12)
fx,fy=r[0]+628,r[1]+404; go([f'move 1 {fx} {fy-2} 0',f'move 1 {fx} {fy} 0',f'down 1 {fx} {fy} 1',f'up 1 {fx} {fy} 1']); time.sleep(1.2)
pp=[(H.rect(z),hex(z),hex(u.GetWindowLongW(W.HWND(z),-20)&0xffffffff)) for z in H.windows(pid) if 'Popup' in H.cls(z)]; print(pp); q=min(pp,key=lambda v:v[0][1])[0]; x,y=q[0]+174,q[1]+34; open(rf'U:\many-hands\layer\log\{pid}.txt','a') ; mark=len(open(rf'U:\many-hands\layer\log\{pid}.txt','rb').read())
go([f'move 1 {x} {y-3} 0',f'move 1 {x} {y} 0']); time.sleep(.3); H.shot((q[0],q[1],q[2]+100,q[1]+200)).save('r1.png'); go([f'down 1 {x} {y} 0',f'up 1 {x} {y} 0'])
time.sleep(.6); H.shot((r[0],r[1],r[2]+100,r[3])).save('r2.png'); print('popups',[H.cls(z) for z in H.windows(pid)]); ED=[H.cls(c) for c in H.children(h)].count('Edit'); os.kill(pid,9); print('edits',ED); print(open(rf'U:\many-hands\layer\log\{pid}.txt','rb').read()[mark:].decode('utf8','replace'))
