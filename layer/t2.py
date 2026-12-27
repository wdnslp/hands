import hands as H,subprocess,time,threading,os,shutil,sys
sys.stdout.reconfigure(encoding='utf8')
D=rf'U:\many-hands\layer\tmp\f{time.time_ns()}'; shutil.rmtree(D,ignore_errors=True); os.makedirs(D+r'\Folder')
for i in range(1,6): open(D+rf'\file{i}.txt','w').write(str(i))
w=H.Watch(); w.start(); out=[]
p=subprocess.Popen([r'U:\many-hands\layer\host.exe',D],stdout=subprocess.PIPE,text=True,bufsize=1,encoding='utf8'); threading.Thread(target=lambda:[out.append(l.strip()) for l in p.stdout],daemon=True).start()
time.sleep(3); top=int(out[0].split()[1]); a,b=H.Hand(1,p.pid),H.Hand(2,p.pid); a.p('trace 2'); w.hands=[a,b]; x,y,r,bt=H.rect(top)
try:
    P=lambda n:(x+[80,156,232,308,384,460][n],y+240); L=lambda:sorted(os.listdir(D)); I=lambda:sorted(os.listdir(D+r'\Folder')); res=[]
    def wait(f,t=2.5):
        e=time.time()+t
        while time.time()<e:
            if f(): return True
            time.sleep(.03)
        return False
    def ck(n,v): res.append(bool(v)); print('OK  ' if v else 'FAIL',n,'' if v else (L(),I(),a.state(),b.state()),flush=True)
    T=set(sys.argv[1:]) or set('12345')
    if '1' in T:
        a.click(*P(1)); time.sleep(.3); a.key('f2'); time.sleep(.5); print([H.cls(c) for c in H.children(top) if H.cls(c)=='Edit'],a.state()[-90:]); a.key('ctrl+a'); a.type('by_agent.txt'); a.key('enter'); ck('rename with F2',wait(lambda:'by_agent.txt' in L()))
    if '2' in T:
        a.drag(*P(2),*P(0),600); ck('drag a file into the folder',wait(lambda:'file2.txt' in I())); time.sleep(.6)
    if '3' in T:
        n=5 if '2' not in T else 4; fx,fy=P(n); a.move(fx,fy); a.down(); time.sleep(.1); a.move(fx-12,fy); b.move(fx,fy); b.down(); time.sleep(.1); S=[]
        t0=x+80-fx+12
        ta=threading.Thread(target=a.move,args=(fx-12+t0,fy+150,900,0)); tb=threading.Thread(target=b.move,args=(fx,fy-150,900,0)); ta.start(); tb.start()
        for i in range(8): time.sleep(.1); S.append(a.state().split()[1])
        H.shot((x,y,r,bt)).save('e3.png'); ta.join(); tb.join(); time.sleep(.2); print('thing went',S,a.state()); a.up(0,0); time.sleep(.2); half=I(); b.up(0,0); ck('two hands carry one file, sum of movements',wait(lambda:'file5.txt' in I()) and 'file5.txt' not in half); time.sleep(.6)
    if '4' in T:
        a.move(x+600,y+600); a.down(); a.move(x+500,y+450); f=[q for q in L() if q!='Folder']; k=f.index('file3.txt')+1
        def job(): b.click(*P(k)); time.sleep(.3); b.key('f2'); time.sleep(.4); b.key('ctrl+a'); b.type('by_second.txt'); b.key('enter')
        w4=threading.Thread(target=job); w4.start(); time.sleep(.5); a.move(x+450,y+420); early='by_second.txt' in L(); a.up(); w4.join(20); ck('press into a pane being dragged waits, then works',wait(lambda:'by_second.txt' in L()) and not early)
    if '6' in T:
        a.click(x+600,y+600); time.sleep(.2); a.key('ctrl+a'); time.sleep(.3); f=[q for q in L() if q!='Folder']; k=f.index('file4.txt')+1; a.click(*P(k)); time.sleep(.6); a.key('f2'); time.sleep(.4); a.key('ctrl+a'); a.type('one.txt'); a.key('enter'); ck('click on one of many selected leaves one',wait(lambda:'one.txt' in L()) and 'file5.txt' in L()); print(L())
    if '5' in T:
        time.sleep(.5); f=[q for q in L() if q!='Folder']; k=f.index('file4.txt')+1; a.click(*P(k),1); time.sleep(1.2); m=[q for q in H.windows(p.pid) if H.cls(q)=='#32768']; H.shot((x,y,r,bt)).save('e5.png'); ck('context menu of a file opens',m)
        if m: mr=H.rect(m[0]); print(mr); b.click(x+450,y+86); time.sleep(.2); ck('second hand works beside the open menu','button' in out); a.key('esc'); time.sleep(.2); ck('menu closes',not [q for q in H.windows(p.pid) if H.cls(q)=='#32768'])
finally: p.kill(); print(w.end(),out)
