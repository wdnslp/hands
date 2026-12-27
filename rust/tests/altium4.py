# cold start: first submenu; then timings; closes the instance that altium.py has opened
from client import *
import statistics as st
h,p=map(int,open(OUT+r'\altium.txt').read().split()); kind=sys.argv[1]; m=MC(kind); m('use_window',window=h); time.sleep(3); n=lambda:len(H.windows(p)); S=lambda a,**k:dict(action=a,**k)
m('click',x=16,y=30); a=n(); t=time.time(); r=m.start('move',x=42,y=49)
while n()==a and time.time()-t<5: time.sleep(.01)
print(kind,'first submenu after',round(time.time()-t,2),end=' '); m.wait(r); print('answer after',round(time.time()-t,2)); m('press_keys',keys='esc esc'); time.sleep(.5); T=[];K=[]
P=[(700,700),(800,740),(900,700)]
for i in range(9): x,y=P[i%3]; t=time.time(); m('click',x=x,y=y,button='middle'); T.append(time.time()-t); K.append(m.kb)
print('  click with picture',round(st.median(T),2),'s',round(st.median(K)),'KB'); s=time.time(); [m('click',x=x,y=y,button='middle') for x,y in P]; print('  three singly',round(time.time()-s,2))
if kind=='rust': s=time.time(); m('do_steps',steps=[S('click',x=x,y=y,button='middle') for x,y in P]); print('  three by do_steps',round(time.time()-s,2)); r=m('do_steps',steps=[S('click',x=1469,y=29),S('wait_until',window='Preferences',timeout=20),S('press_keys',keys='esc'),S('wait_until',window_closed='Preferences',timeout=5)]); print('  Preferences opened and closed:',r)
print('  ',m.mem()); m.end(); os.kill(p,9)
