import sys,os,time; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
from mc import MC; import hands as H
D=r'U:\many-hands\explorer_test'; m=MC(); w=H.Watch(); w.start(); print([t['name'] for t in m.rq('tools/list',{})['tools']]); print(m('list_windows'))
t=time.time(); print(m('open_program',png='a.png',program='explorer',file=D),round(time.time()-t,1)); print(w.why)
t=time.time(); print(m('click',png='b.png',x=300,y=300),round(time.time()-t,2)); print(m('list_windows')); print('fg',w.end()[1]); m.end()
