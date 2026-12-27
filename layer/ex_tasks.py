import hands as H,time,os,sys,threading
sys.stdout.reconfigure(encoding='utf8'); top=int(sys.argv[1]); T=set(sys.argv[2:]); D=r'U:\many-hands\explorer_test'; pid=H.pid_of(top)
from arrow import Arrow
H.u.ShowWindow(H.W.HWND(top),4); H.u.SetWindowPos(H.W.HWND(top),H.W.HWND(-1),500,120,1200,760,0x10); time.sleep(.8)
a,b=H.Hand(1,pid,Arrow('Агент 1')),H.Hand(2,pid,Arrow('Агент 2')); a.pos=(1300,700); b.pos=(1400,760); time.sleep(.5); a.p('trace 2'); w=H.Watch(); w.hands=[a,b]; w.start(); X,Y,R,B=H.rect(top); res=[]
def ls(p=D): return sorted(os.listdir(p),key=str.lower)
def rows(p=D): q=ls(p); return [n for n in q if os.path.isdir(p+'\\'+n)]+[n for n in q if not os.path.isdir(p+'\\'+n)]
def at(n,p=D): return X+620,Y+180+28*rows(p).index(n)
def wait(f,t=3):
    e=time.time()+t
    while time.time()<e:
        if f(): return True
        time.sleep(.03)
    return False
def ck(n,v):
    if H.u.IsIconic(H.W.HWND(top)): raise SystemExit('window was minimized')
    res.append(bool(v)); print('OK  ' if v else 'FAIL',n,'' if v else (rows(),a.state()),flush=True)
def snap(n): H.shot((X,Y,R,B)).save(n)
def rename(h,old,new): h.click(*at(old)); time.sleep(.4); h.key('f2'); time.sleep(.5); h.key('ctrl+a'); h.type(new); h.key('enter'); return wait(lambda:new in ls() and old not in ls())
try:
    if '1' in T: ck('F2: черновик -> план',rename(a,'черновик.txt','план.txt')); time.sleep(.5)
    if '2' in T:
        a.click(X+800,Y+600); time.sleep(.3); a.key('ctrl+shift+n'); time.sleep(1); snap('ex2.png'); a.type('Разное'); a.key('enter'); ck('new folder by keys',wait(lambda:'Разное' in ls())); time.sleep(.6)
    if '3' in T:
        a.key('f5') if a.p('state 1').find('focus=0000000000000000')<0 else 0; time.sleep(.8)
        for h,f,d in [(a,'фото1.png','Картинки'),(b,'заметка1.txt','Тексты'),(a,'фото2.png','Картинки'),(b,'заметка2.txt','Тексты')]:
            h.drag(*at(f),*at(d),500); ck(f'agent {h.id} drags {f} to {d}',wait(lambda:f in ls(D+'\\'+d))); time.sleep(.6)
    if '4' in T:
        f='фото3.png'; a.click(X+800,Y+600); a.key('f5'); time.sleep(.8); fx,fy=at(f); tx,ty=at('Картинки'); a.move(fx,fy); a.down(); time.sleep(.1); a.move(fx+12,fy); b.move(fx,fy); b.down(); time.sleep(.1)
        t1=threading.Thread(target=a.move,args=(fx+12+100,fy,800,0)); t2=threading.Thread(target=b.move,args=(fx-0,fy+(ty-fy),800,0)); t1.start(); t2.start(); time.sleep(.45); mid=a.state().split()[1]; snap('ex4.png'); t1.join(); t2.join(); time.sleep(.2); print('   start',(fx,fy),'middle',mid,'end',a.state().split()[1]); a.up(0,0); time.sleep(.2); half=f in ls(D+r'\Картинки'); b.up(0,0); ck('two agents carry one file: right + up = diagonal',wait(lambda:f in ls(D+r'\Картинки')) and not half); time.sleep(.6)
    if '5' in T:
        a.click(*at('Картинки'),0,2); ck('double click opens the folder',wait(lambda:'Картинки' in H.text(top))); time.sleep(.6); snap('ex5.png'); a.key('alt+left'); ck('back by Alt+Left',wait(lambda:'explorer_test' in H.text(top))); time.sleep(.5)
    if '6' in T:
        f=[q for q in rows() if q.endswith('.txt')][0]; a.click(*at(f)); a.p('kd 1 16'); a.click(*at(f),1); a.p('ku 1 16'); time.sleep(1.5); m=[z for z in H.windows(pid) if H.cls(z)=='#32768']; snap('ex6.png'); ck('full right-click menu opens',m); print(m and H.rect(m[0]))
        b.click(X+25,Y+640); time.sleep(.5); ck('agent 2 works in the tree while agent 1 keeps the menu open',[z for z in H.windows(pid) if H.cls(z)=='#32768']); snap('ex6b.png')
        r=H.rect(m[0]); a.move(r[0]+120,r[3]-48); time.sleep(.3); snap('ex6c.png'); a.click(r[0]+120,r[3]-48); time.sleep(.6); a.key('ctrl+a'); a.type('важное.txt'); a.key('enter'); ck('agent 1 picks Rename in the menu',wait(lambda:'важное.txt' in ls() and f not in ls()))
    if '7' in T:
        f=[q for q in rows() if q.endswith('.txt')][0]; a.click(*at(f),1); time.sleep(1.2); m=[z for z in H.windows(pid) if 'PopupWindowSite' in H.cls(z)]; ck('new Windows 11 menu opens',m)
        for z in m: print('  ',H.rect(z),[H.cls(c) for c in H.children(z)])
        mr=max((H.rect(z) for z in m),key=lambda q:q[3]-q[1]); q=min((H.rect(z) for z in m),key=lambda q:q[1]); print(a.move(mr[0]+174,q[1]+34)); time.sleep(.3); snap('ex7.png'); print(a.click(mr[0]+174,q[1]+34)); time.sleep(.6); snap('ex7b.png'); 
        if [z for z in H.windows(pid) if 'PopupWindowSite' in H.cls(z)]: a.key('esc'); print('menu still open')
        else: a.key('ctrl+a'); a.type('через_меню.txt'); a.key('enter')
        ck('rename picked in the new menu',wait(lambda:'через_меню.txt' in ls()))
finally: n,fg,hit=w.end(); print(sum(res),'of',len(res),'| human: samples',n,'foreground',fg,'cursor at an agent',hit); print(rows(),{d:ls(D+'\\'+d) for d in ls() if os.path.isdir(D+'\\'+d)}); print(w.why)
