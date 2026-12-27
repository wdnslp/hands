import sys,os,time; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
from mc import MC; import hands as H
h=int(open('sess.txt').read()); w=H.Watch(); w.start(); m=MC(); t0=time.time(); print(m('use_window',png='a.png',window=h))
r=H.rect(h); print('on top at centre:',H.pid_of(H.u.WindowFromPoint(H.W.POINT(960,500))),'altium',H.pid_of(h))
m('click',x=16,y=30,look=False); time.sleep(.6); m('move',x=42,y=49,png='b.png'); 
n,fg,_=w.end(); print('fg',fg,'time',round(time.time()-t0,1)); m.end()
