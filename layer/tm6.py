import sys,os,time,subprocess; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
from mc import MC; import hands as H
c=subprocess.Popen([r'U:\many-hands\layer\host.exe'],stdout=subprocess.PIPE,text=True); hh=int(c.stdout.readline().split()[1]); H.u.SetWindowPos(H.W.HWND(hh),H.W.HWND(-2),0,0,1920,1040,0x10)
m=MC(); print(m('open_program',program='altium',file=r'U:\many-hands\altium_test\HandsTest.PrjPcb')); h=int([l for l in m('list_windows')[0].split('\n') if 'altium' in l][0].split()[1].rstrip(':')); open('sess.txt','w').write(str(h))
H.u.SetWindowPos(H.W.HWND(hh),H.W.HWND(0),0,0,0,0,0x13); time.sleep(3); top=lambda:H.cls(H.u.WindowFromPoint(H.W.POINT(960,300))); w=H.Watch(); w.start(); print('on top',top()); L=dict(look=False)
m("look"); m('click',x=1469,y=29,**L); time.sleep(3); print('preferences open, on top',top()); m('look',png='a.png'); m('press_keys',keys='esc',**L); time.sleep(.6)
m('click',x=16,y=30,**L); time.sleep(.5); print('menu open, on top',top()); m('look',png='b.png'); m('press_keys',keys='esc',**L); print('on top',top(),'fg',w.end()[1]); m.end(); c.kill(); os.kill(H.pid_of(h),9)
