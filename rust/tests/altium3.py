from client import *
h,p=map(int,open(OUT+r'\altium.txt').read().split()); w=H.Watch(); w.start(); S=lambda a,**k:dict(action=a,**k)
def q(n,t,**a): s=time.time(); r=m(t,n+'.png',**a); print(n,r[:200],round(time.time()-s,2),'s',round(m.kb),'KB')
for kind in ('python','rust'):
    m=MC(kind); m('use_window',window=h); n=lambda:len(H.windows(p))
    for k in range(2):
        m('click',x=16,y=30,look=False); time.sleep(.6); a=n(); t=time.time(); r=m.start('move',x=42,y=49)
        while n()==a and time.time()-t<3: time.sleep(.01)
        print(kind,'submenu window after',round(time.time()-t,2),'s'); m.wait(r); print('   answer after',round(time.time()-t,2)); m('press_keys',keys='esc esc',look=False); time.sleep(.5)
    if kind=='python': m.end()
q('b1','do_steps',steps=[S('click',x=1469,y=29),S('wait_until',window='Preferences',timeout=20),S('wait_until',still=True)]) 
q('b2','do_steps',steps=[S('press_keys',keys='esc'),S('wait_until',window_closed='Preferences',timeout=5)])
q('b3','do_steps',steps=[S('click',x=1300,y=600),S('press_keys',keys='ctrl+w')]+[S('click',x=x,y=y) for x,y in [(700,250),(1000,250),(1000,450),(700,450),(700,250)]]+[S('click',x=700,y=250,button='right'),S('press_keys',keys='esc'),S('click',x=1300,y=600)])
print('fg',[(H.cls(x),H.pid_of(x)==p) for x in w.fg],w.why,w.end()[0]); m.end()
