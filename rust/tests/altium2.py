# works in the Altium instance that altium.py has just opened
from client import *
h,p=map(int,open(OUT+r'\altium.txt').read().split()); kind=sys.argv[1]; m=MC(kind); w=H.Watch(); w.start(); print(m('use_window',window=h)); time.sleep(8); S=lambda a,**k:dict(action=a,**k)
def q(n,t,**a): s=time.time(); r=m(t,n+'.png',**a); print(n,r[:200],round(time.time()-s,2),'s',round(m.kb),'KB',m.p.poll())
q('a1','click',x=16,y=30); q('a2','move',x=42,y=49); q('a3','press_keys',keys='esc esc')
q('a4','do_steps',steps=[S('click',x=1469,y=29),S('wait_until',window='Preferences',timeout=20),S('wait_until',still=True)]); q('a5','do_steps',steps=[S('press_keys',keys='esc'),S('wait_until',window_closed='Preferences',timeout=5)])
q('a6','do_steps',steps=[S('click',x=16,y=30),S('move',x=42,y=49),S('move',x=230,y=49),S('click',x=258,y=73),S('wait_until',window='Sheet',timeout=20),S('wait_until',still=True)])
q('a7','do_steps',steps=[S('click',x=1300,y=600),S('press_keys',keys='ctrl+w')]+[S('click',x=x,y=y) for x,y in [(700,250),(1000,250),(1000,450),(700,450),(700,250)]]+[S('click',x=700,y=250,button='right'),S('press_keys',keys='esc'),S('click',x=1300,y=600)])
print('fg',[(H.cls(x),H.pid_of(x)==p) for x in w.fg],w.why,w.end()[0],m.mem()); m.end(); os.kill(p,9)
