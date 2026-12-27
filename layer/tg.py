import sys,os,time; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
from mc import MC; import hands as H
f=H.u.GetForegroundWindow(); m=MC(); print(m('open_program',program='explorer',file=r'U:\many-hands\explorer_test')); time.sleep(.5); print('active window given back:',H.u.GetForegroundWindow()==f)
h=int([l for l in m('list_windows')[0].split('\n') if 'explorer_test' in l][0].split()[1].rstrip(':')); p=[(300+i*7,200) for i in range(3)]; t=time.time(); m('move',x=200,y=650,look=False); a=time.time(); m('move',x=1150,y=200,look=False); print('long move',round(time.time()-a,2)); m.end(); os.kill(H.pid_of(h),9)
