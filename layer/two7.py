# many quick pairs of carries in one window that stays open: one agent, then two at once
import sys,shutil; sys.path.insert(0,r'U:\many-hands\rust\tests'); sys.argv=['x','none']
exec(open(r'U:\many-hands\rust\tests\suite.py',encoding='utf8').read().split("if on('")[0])
import ctypes as C
def wins():
    o=[]
    @C.WINFUNCTYPE(C.c_bool,H.W.HWND,H.W.LPARAM)
    def f(x,l):
        x=int(x or 0); q=H.pid_of(x)
        if H.u.IsWindowVisible(H.W.HWND(x)) and (q==p or H.cls(x)=='OperationStatusWindow'): o.append((H.cls(x),H.text(x)[:30],q==p))
        return True
    H.u.EnumWindows(f,0); return o
off=[0]
def go(m,n,y,first): # what an agent does: called off -> look again -> repeat
    for i in range(4):
        r=m('drag',**(first if not i else at(n)),to_x=620,to_y=y,look=False)
        if 'not pressed' not in str(r): return
        off[0]+=1; time.sleep(.6)
P,Q=D+r'\Картинки\фото1.png',D+r'\Тексты\заметка1.txt'; refill(); a,b=MC(),MC(); h,p,r=explorer(a); b('use_window',window=h); T=time.time(); res={}
for mode in ('one after another','two agents in turn','two agents at once'):
    good=n=0; t1=time.time()
    while time.time()-t1<16:
        A,B=at('фото1.png'),at('заметка1.txt'); f=lambda:go(a,'фото1.png',180,A); g=lambda:go(a if mode[0]=='o' else b,'заметка1.txt',208,B)
        if mode.endswith('once'): k=[threading.Thread(target=x) for x in (f,g)]; [x.start() for x in k]; [x.join() for x in k]
        else: f(); g()
        ok=until(lambda:os.path.exists(P) and os.path.exists(Q),4); n+=1; good+=ok
        if not ok: print('  miss in',mode,n,ls(r'\Картинки'),ls(r'\Тексты'),wins(),flush=True)
        for s in (P,Q):
            for d in ('\\Картинки\\','\\Тексты\\'):
                x=D+d+os.path.basename(s)
                if os.path.exists(x): shutil.move(x,D+'\\'+os.path.basename(s))
        a('press_keys',keys='f5',look=False); time.sleep(1.2)
    print(mode,good,'of',n,'called off',off[0],flush=True); off[0]=0
a.end(); b.end(); time.sleep(2); close(p)
