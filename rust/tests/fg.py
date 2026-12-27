# which action makes Explorer take the human's active window, old and new server
from client import *
kind=sys.argv[1]; gap=float(sys.argv[2]) if len(sys.argv)>2 else 0; refill(); m=MC(kind); f0=H.u.GetForegroundWindow(); h,p,r=explorer(m); time.sleep(1); c,hh=cover(H.rect(h)); print(kind,'gap',gap,'start',H.cls(H.u.GetForegroundWindow()),'same as before opening',f0==H.u.GetForegroundWindow())
w=H.Watch(); w.start(); time.sleep(.1); n=len(w.fg)
for t,a in [('click',dict(x=620,y=404)),('press_keys',dict(keys='f2')),('type_text',dict(text='Ябв')),('press_keys',dict(keys='enter')),('press_keys',dict(keys='f5')),('drag',dict(x=620,y=320,to_x=620,to_y=180)),('click',dict(x=620,y=180,times=2)),('press_keys',dict(keys='alt+left')),('click',dict(x=620,y=236)),('press_keys',dict(keys='alt+enter')),('press_keys',dict(keys='esc'))]:
    r=m(t,**a); time.sleep(gap)
    if len(w.fg)>n: print('  after',t,a,[(H.cls(x),H.pid_of(x)==p) for x in w.fg[n:]]); n=len(w.fg)
print('  end',H.cls(H.u.GetForegroundWindow()),w.end()[0],os.listdir(D)); c.kill(); m.end(); close(p)
