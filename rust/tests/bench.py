# old against new: memory, one click with a picture, three clicks singly and through do_steps, picture size
from client import *
import statistics as st
kind=sys.argv[1]; refill(); m=MC(kind); time.sleep(3); print(kind,'idle',m.mem()); a=m.mem()['cpu']; time.sleep(5); print('  cpu s spent in 5 s idle',round(m.mem()['cpu']-a,3))
h,p,r=explorer(m,f'open_{kind}.png'); print('  open_program s',m.t,'KB',round(m.kb)); time.sleep(1); print('  after opening',m.mem())
P=[(620,236),(620,292),(620,348)]; T=[]; K=[]
for i in range(4):
    for x,y in P: t=time.time(); m('click',x=x,y=y); T.append(time.time()-t); K.append(m.kb); time.sleep(.1)
print('  click with picture s: median',round(st.median(T),3),'min',round(min(T),3),'max',round(max(T),3),'KB',round(st.median(K)))
S=[]
for i in range(4):
    t=time.time(); [m('click',x=x,y=y) for x,y in P]; S.append(time.time()-t); time.sleep(.3)
print('  three clicks singly s',round(st.median(S),2))
if kind=='rust':
    S=[]
    for i in range(4): t=time.time(); r=m('do_steps',steps=[dict(action='click',x=x,y=y) for x,y in P]); S.append(time.time()-t); time.sleep(.3)
    print('  three clicks by do_steps s',round(st.median(S),2),r)
t=time.time(); m('press_keys',keys='f2'); time.sleep(.3); t=time.time(); m('type_text',text='двадцать букв кирилли',look=False); print('  typing 21 letters s',round(time.time()-t,2)); m('press_keys',keys='esc')
time.sleep(1); print('  after work',m.mem()); a=m.mem()['cpu']; time.sleep(5); print('  cpu s in 5 s with the arrow shown',round(m.mem()['cpu']-a,3))
if kind=='rust': time.sleep(60); a=m.mem()['cpu']; time.sleep(5); print('  cpu s in 5 s, a minute later',round(m.mem()['cpu']-a,3))
m.end(); close(p)
