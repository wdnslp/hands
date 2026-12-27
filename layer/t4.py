# the human's REAL mouse (driven through SendInput, with the owner's leave) next to an agent's hand, in my own window
import hands as H,subprocess,time,os,shutil,ctypes as C,sys,threading
sys.stdout.reconfigure(encoding='utf8'); u=H.u; D=rf'U:\many-hands\layer\tmp\h{time.time_ns()}'; shutil.rmtree(D,ignore_errors=True); os.makedirs(D+r'\Folder'); [open(D+rf'\file{i}.txt','w').write('x') for i in range(1,6)]
old=H.W.POINT(); u.GetCursorPos(C.byref(old)); fg=u.GetForegroundWindow(); out=[]; res=[]
p=subprocess.Popen([r'U:\many-hands\layer\host.exe',D],stdout=subprocess.PIPE,text=True,encoding='utf8'); threading.Thread(target=lambda:[out.append(l.strip()) for l in p.stdout],daemon=True).start(); time.sleep(2.5)
top=int(out[0].split()[1]); a=H.Hand(1,p.pid); a.p('trace 2'); x,y,r,b=H.rect(top); P=lambda n:(x+[80,156,232,308,384,460][n],y+240); ch={u.GetDlgCtrlID(H.W.HWND(c)):c for c in H.children(top)}; mid=lambda c:((H.rect(c)[0]+H.rect(c)[2])//2,(H.rect(c)[1]+H.rect(c)[3])//2)
def cur(): q=H.W.POINT(); u.GetCursorPos(C.byref(q)); return q.x,q.y
def go(X,Y,n=10):
    s=cur()
    if go.last and max(abs(s[0]-go.last[0]),abs(s[1]-go.last[1]))>3: raise SystemExit('the owner moved the mouse himself, stop')
    for i in range(1,n+1): u.SetCursorPos(s[0]+(X-s[0])*i//n,s[1]+(Y-s[1])*i//n); u.mouse_event(1,0,0,0,0); time.sleep(.01)
    go.last=(X,Y)
go.last=None
def hd():
    if H.pid_of(u.WindowFromPoint(H.W.POINT(*cur())))!=p.pid: raise SystemExit('not over my window, stop')
    u.mouse_event(2,0,0,0,0)
def hu(): u.mouse_event(4,0,0,0,0)
def key(v): 
    if u.GetForegroundWindow()!=top: raise SystemExit('my window is not in front, stop')
    u.keybd_event(v,0,0,0); u.keybd_event(v,0,2,0); time.sleep(.02)
def ck(n,v): res.append(bool(v)); print('OK  ' if v else 'FAIL',n,'' if v else (os.listdir(D),a.state(),out[-3:]),flush=True)
def wait(f,t=2):
    e=time.time()+t
    while time.time()<e:
        if f(): return True
        time.sleep(.02)
    return False
try:
    # 1 the human holds a frame, the agent renames
    go(x+650,y+620); hd(); go(x+600,y+500); time.sleep(.1); H.shot((x,y,r,b)).save('h1.png'); c0=cur()
    def job(): a.click(*P(3)); time.sleep(.3); a.key('f2'); time.sleep(.4); a.key('ctrl+a'); a.type('by_agent.txt'); a.key('enter')
    n=out.count('button'); a.click(*mid(ch[100])); ck('agent works in the window while the human holds a frame',wait(lambda:out.count('button')>n,1))
    w=threading.Thread(target=job); w.start(); time.sleep(.6); go(x+520,y+430,12); H.shot((x,y,r,b)).save('h2.png'); early=os.path.exists(D+r'\by_agent.txt'); hu(); w.join(20); time.sleep(.3); ck('agent waits for the frame, then renames',wait(lambda:os.path.exists(D+r'\by_agent.txt')) and not early); time.sleep(.3)
    # 2 both type at once
    go(*mid(ch[1])); hd(); hu(); time.sleep(.1); a.click(*mid(ch[2])); t=threading.Thread(target=a.type,args=('agent text here',)); t.start(); [key(ord(q)) for q in 'HUMAN']; t.join(); time.sleep(.2); A,B=H.text(ch[2]),H.text(ch[1]); ck('both type at the same time',A=='agent text here' and len(B)==5); print('   ',repr(B),repr(A))
    # 3 agent keeps a menu open, human clicks the button
    a.click(x+300,y+800,1); time.sleep(.4); go(*mid(ch[100])); hd(); time.sleep(.03); hu(); ck('human clicks while the agent keeps a menu open',wait(lambda:'button' in out,1)); a.key('esc')
    # 4 human drags the window by its title, agent works in it
    time.sleep(.2); go(x+300,y+15); hd(); go(x+280,y+25); n=out.count('button'); X,Y,_,_=H.rect(top); a.click(*mid(ch[100])); ck('agent clicks while the human drags the whole window',wait(lambda:out.count('button')>n,1)); print('    window moved by',X-x,Y-y); go(x+300,y+15); hu(); time.sleep(.2)
    # 5 human has his own menu open, agent works
    go(x+300,y+800); u.mouse_event(8,0,0,0,0); u.mouse_event(16,0,0,0,0); time.sleep(.4); n=out.count('button'); a.click(*mid(ch[100])); ck('agent clicks while the human keeps a menu open',wait(lambda:out.count('button')>n,1)); mm=[q for q in H.windows(p.pid) if H.cls(q)=='#32768']; ck('the human menu is still open',mm); key(27) if mm else 0
finally:
    hu(); time.sleep(.1); p.kill(); u.SetCursorPos(old.x,old.y); u.SetForegroundWindow(H.W.HWND(fg)); print(sum(res),'of',len(res))
