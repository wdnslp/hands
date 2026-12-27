# the six improvements, in Paint on screen 2
import sys,os,time,threading,json,base64,ctypes as C; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8'); import hands as H
exec(open(r'U:\many-hands\layer\mc.py',encoding='utf8').read().replace("[sys.executable,r'U:\\many-hands\\hands_mcp.py']","[r'U:\\many-hands\\hands.exe']"))
u=H.u;W=H.W; S=lambda a,**k:dict(action=a,**k); m=MC(); N=[0]
def call(t,tag=None,**a):
    r=m.rq('tools/call',dict(name=t,arguments=a)); o=[]
    for c in r.get('content',[]):
        if c['type']=='text': o.append(c['text'][:330])
        else:
            N[0]+=1; o.append(f'<picture {N[0]}>')
            if tag: open(f'n{N[0]}.png','wb').write(base64.b64decode(c['data']))
    print(t,'->',o,flush=True); return o
import math
def paints(): o=[]; u.EnumWindows(H.ENUM(lambda x,l:(o.append(x) if H.cls(x)=='MSPaintApp' else 0,True)[1]),0); return o
OTHER=10557584; h=[z for z in paints() if z!=OTHER][0]; pid=H.pid_of(h); assert pid!=H.pid_of(OTHER); r=H.rect(h)
def click(x,y): # the human
    old=W.POINT(); u.GetCursorPos(C.byref(old)); vx,vy,vw,vh=[u.GetSystemMetrics(q) for q in (76,77,78,79)]
    for d in (3,0): u.mouse_event(0xC001,int((r[0]+x+d-vx+.5)*65536/vw),int((r[1]+y-vy+.5)*65536/vh),0,0); time.sleep(.02)
    if H.pid_of(u.WindowFromPoint(W.POINT(r[0]+x,r[1]+y)))==pid: u.mouse_event(2,0,0,0,0); time.sleep(.04); u.mouse_event(4,0,0,0,0)
    time.sleep(.02); u.SetCursorPos(old.x,old.y)
call('use_window',window=h); u.SetWindowPos(W.HWND(h),W.HWND(-1),0,0,0,0,0x13)
call('name_points',points=dict(orange=[898,92],blue=[970,92],brush=[416,106],rect=[538,92],a=[260,260],b=[420,380]))
t=time.time(); heart=[[1050+16*13*math.sin(q)**3,470-13*(13*math.cos(q)-5*math.cos(2*q)-2*math.cos(3*q)-math.cos(4*q))] for q in [i*2*math.pi/24 for i in range(25)]]
call('do_steps','x',steps=[S('click',at='orange'),S('click',at='brush'),S('drag',points=heart,smooth=True),S('look',x=880,y=240,width=340,height=260),S('click',at='blue'),S('click',at='rect'),S('drag',at='a',to='b')]); print('time',round(time.time()-t,1))
call('look','x',x=790,y=80,width=240,height=70); print('click red in the enlarged picture:'); call('click','x',x=250,y=36)
if 'human' in sys.argv:
    threading.Timer(1.6,lambda:click(700,760)).start(); call('do_steps','x',steps=[S('click',at='blue')]+[S('wait',seconds=.5)]*5+[S('click',at='orange')])
    threading.Timer(1.6,lambda:click(720,760)).start(); call('do_steps','x',steps=[S('click',at='blue',figure='w')]+[S('wait',seconds=.4,figure='w')]*8+[S('click',at='orange')])
    threading.Timer(1.0,lambda:click(740,760)).start(); time.sleep(1.5); call('look')
call('click',at='nothing'); m.end(); os.kill(pid,9)
