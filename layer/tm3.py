import sys,os,time; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
from mc import MC; import hands as H
w=H.Watch(); w.start(); m=MC(); t=time.time(); print(m('open_program',png='a.png',program='altium',file=r'U:\many-hands\altium_test\HandsTest.PrjPcb'),round(time.time()-t,1)); print(m('list_windows'))
print('fg',w.end()[1],w.why); open('sess.txt','w').write(m('list_windows')[0].split()[1].rstrip(':')); m.end()
