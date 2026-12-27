# new Windows 11 interface through hands.exe: short menu and toolbar of Explorer, Paint covered by another window
import sys,os,time,subprocess; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
src=open(r'U:\many-hands\layer\mc.py',encoding='utf8').read().replace("[sys.executable,r'U:\\many-hands\\hands_mcp.py']","[r'U:\\many-hands\\hands.exe']"); exec(src); import hands as H
from PIL import Image
subprocess.run([sys.executable,'-c',"exec(open(r'U:\\many-hands\\layer\\ex_open.py',encoding='utf8').read().split('def cab')[0])"],cwd=r'U:\many-hands\layer')
S=lambda a,**k:dict(action=a,**k); D=r'U:\many-hands\explorer_test'; ls=lambda:sorted(os.listdir(D)); w=H.Watch(); w.start(); m=MC()
def ck(n,v,*i): print('OK  ' if v else 'FAIL',n,*i,flush=True)
def cover(h): c=subprocess.Popen([r'U:\many-hands\layer\host.exe'],stdout=subprocess.PIPE,text=True); hh=int(c.stdout.readline().split()[1]); r=H.rect(h); H.u.SetWindowPos(H.W.HWND(hh),H.W.HWND(-1),r[0],r[1],r[2]-r[0],r[3]-r[1],0x10); time.sleep(.4); return c
if 'e' in sys.argv:
    m('open_program',program='explorer',file=D); h=int([l for l in m('list_windows')[0].split('\n') if 'explorer_test' in l][0].split()[1].rstrip(':')); pid=H.pid_of(h); c=cover(h) if 'c' in sys.argv else None
    m('click',x=620,y=404,button='right',png='r1.png'); pp=[H.rect(z) for z in H.windows(pid) if 'Popup' in H.cls(z)]; mr=H.rect(h); fx,fy=min([mr[0]+8]+[q[0] for q in pp]),min([mr[1]]+[q[1] for q in pp]); sm=min(pp,key=lambda q:q[3]-q[1]); print(m('click',x=sm[0]+174-fx,y=sm[1]+(34 if sm[1]<max(pp,key=lambda q:q[3]-q[1])[1] else 46)-fy,png='r2.png')); time.sleep(.3); m('do_steps',steps=[S('press_keys',keys='ctrl+a'),S('type_text',text='через меню.txt'),S('press_keys',keys='enter'),S('wait',seconds=.6)]); ck('rename from the short menu','через меню.txt' in ls(),ls())
    m('click',x=65,y=114,png='r3.png'); 
    if c: c.kill()
    m.end(); os.kill(pid,9)
print('fg',w.end()[1])
if 'p' in sys.argv:
    m=MC(); m('open_program',program='paint'); h=[z for z in (lambda o:(H.u.EnumWindows(H.ENUM(lambda x,l:(o.append(x) if H.cls(x)=='MSPaintApp' else 0,True)[1]),0),o)[1])([])][0]; pid=H.pid_of(h); H.u.SetWindowPos(H.W.HWND(h),None,2020,60,1500,900,0x14); time.sleep(1); c=cover(h); m('look'); t=time.time()
    print(m('do_steps',steps=[S('click',x=970,y=92),S('click',x=538,y=92),S('drag',x=300,y=300,to_x=600,to_y=500),S('click',x=898,y=92),S('click',x=354,y=96),S('click',x=750,y=350),S('wait',seconds=.5),S('type_text',text='Привет от Клода'),S('wait',seconds=.5)],png='r1.png'),round(time.time()-t,1)); m('scroll',x=740,y=500,clicks=1,hold='ctrl',png='r2.png'); c.kill(); m.end(); os.kill(pid,9)
