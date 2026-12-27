# the real mouse wanders over the very canvas where the agent is drawing
import sys,os,time,threading,ctypes as C; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8'); import hands as H
src=open(r'U:\many-hands\layer\mc.py',encoding='utf8').read().replace("[sys.executable,r'U:\\many-hands\\hands_mcp.py']","[r'U:\\many-hands\\hands.exe']"); exec(src)
u=H.u;W=H.W; S=lambda a,**k:dict(action=a,**k); m=MC(); m('open_program',program='paint'); h=[z for z in (lambda o:(u.EnumWindows(H.ENUM(lambda x,l:(o.append(x) if H.cls(x)=='MSPaintApp' else 0,True)[1]),0),o)[1])([])][0]; pid=H.pid_of(h); u.SetWindowPos(W.HWND(h),W.HWND(-1),2020,60,1500,900,0x10); time.sleep(1); m('look'); X,Y,_,_=H.rect(h)
old=W.POINT(); u.GetCursorPos(C.byref(old)); go=[True]; vx,vy,vw,vh=[u.GetSystemMetrics(q) for q in (76,77,78,79)]; n=[0]
def human():
    i=0
    while go[0]: x,y=X+900+(i*37)%300,Y+250+(i*53)%450; u.mouse_event(0xC001,int((x-vx+.5)*65536/vw),int((y-vy+.5)*65536/vh),0,0); i+=1; n[0]=i; time.sleep(.012)
t=threading.Thread(target=human); t.start(); time.sleep(.3)
print(m('do_steps',steps=[S('click',x=898,y=92),S('click',x=538,y=92),S('drag',x=250,y=260,to_x=500,to_y=420),S('click',x=1000,y=760),S('click',x=970,y=92),S('click',x=516,y=92),S('drag',x=250,y=480,to_x=500,to_y=730)])); go[0]=False; t.join(); u.SetCursorPos(old.x,old.y); print('real moves',n[0]); m('look',png='r1.png'); m.end(); os.kill(pid,9)
