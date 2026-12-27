# the real mouse and keyboard work in my own small window on the left, the agent draws in Altium at the same time
import hands as H,subprocess,time,ctypes as C,threading,sys
from arrow import Arrow
sys.stdout.reconfigure(encoding='utf8'); u=H.u; W=H.W; top=int(open('al_top.txt').read(),0); pid=H.pid_of(top); X,Y,R,B=H.rect(top)
a=H.Hand(1,pid,Arrow('Агент')); a.pos=(X+700,Y+500); old=W.POINT(); u.GetCursorPos(C.byref(old)); fg=u.GetForegroundWindow(); out=[]
p=subprocess.Popen([r'U:\many-hands\layer\host.exe'],stdout=subprocess.PIPE,text=True); threading.Thread(target=lambda:[out.append(l.strip()) for l in p.stdout],daemon=True).start(); time.sleep(1)
hw=int(out[0].split()[1]); u.SetWindowPos(W.HWND(hw),W.HWND(-1),0,80,415,420,0x10); time.sleep(.4); e=[c for c in H.children(hw) if u.GetDlgCtrlID(W.HWND(c))==1][0]; r=H.rect(e); done=[False]; st=dict(dev=0,n=0,lost=0); typed=''
def human():
    global typed
    u.SetCursorPos(r[0]+50,r[1]+12); time.sleep(.05)
    if H.pid_of(u.WindowFromPoint(W.POINT(r[0]+50,r[1]+12)))!=p.pid: st['lost']=-1; return
    u.mouse_event(2,0,0,0,0); u.mouse_event(4,0,0,0,0); time.sleep(.2); i=0
    while not done[0]:
        x,y=60+(i*7)%250,250+(i*5)%120; u.SetCursorPos(x,y); time.sleep(.02); q=W.POINT(); u.GetCursorPos(C.byref(q)); st['n']+=1
        if (q.x,q.y)!=(x,y): st['dev']+=1
        if u.GetForegroundWindow()!=hw: st['lost']+=1
        elif i%25==0: v=0x30+(i//25)%10; u.keybd_event(v,0,0,0); u.keybd_event(v,0,2,0); typed+=chr(v)
        i+=1
t=threading.Thread(target=human); t.start(); time.sleep(.4)
try: exec(open('al_work.txt',encoding='utf8').read())
finally:
    done[0]=True; t.join(); time.sleep(.3); got=H.text(e); p.kill(); u.SetCursorPos(old.x,old.y); u.SetForegroundWindow(W.HWND(fg)); H.shot((X,Y,R,B)).save('al.png')
    print('human: steps',st['n'],'cursor pushed',st['dev'],'window lost',st['lost'],'typed',len(typed),'arrived',len(got),'same',typed==got,'prefix',typed.startswith(got))
