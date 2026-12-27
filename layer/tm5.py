import sys,os,time; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
from mc import MC; import hands as H
h=int(open('sess.txt').read()); w=H.Watch(); w.start(); m=MC(); m('use_window',window=h); L=dict(look=False)
m('press_keys',keys='esc esc',**L); m('click',x=16,y=30,**L); time.sleep(.5); m('move',x=42,y=49,**L); time.sleep(.5); m('move',x=230,y=49,**L); m('click',x=258,y=73,**L); time.sleep(6); m('look',png='a.png')
t=time.time(); m('click',x=900,y=600,**L); m('press_keys',keys='ctrl+w',**L); time.sleep(.4)
for x,y in [(560,250),(800,250),(800,420),(560,420),(560,250)]: print(m('click',x=x,y=y,**L),end=' ')
m('click',x=560,y=250,button='right',**L); m('press_keys',keys='esc',**L); print(m('click',x=1000,y=600,png='b.png'),'drawn in',round(time.time()-t,1)); 
print('altium covered:',H.pid_of(H.u.WindowFromPoint(H.W.POINT(960,500)))!=H.pid_of(h),'fg',w.end()[1]); m.end()
