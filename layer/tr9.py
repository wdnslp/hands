import sys,os,time; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
src=open(r'U:\many-hands\layer\mc.py',encoding='utf8').read().replace("[sys.executable,r'U:\\many-hands\\hands_mcp.py']","[r'U:\\many-hands\\hands.exe']"); exec(src); import hands as H
S=lambda a,**k:dict(action=a,**k); h=int(open('sess.txt').read()); w=H.Watch(); w.start(); m=MC(); m('press_keys',keys='esc') ; m('use_window',window=h); m('press_keys',keys='esc esc',look=False); m('look')
print(m('do_steps',steps=[S('click',x=1405,y=56),S('wait_until',window='Preferences',timeout=15)],png='r1.png')); print([(H.cls(z),H.rect(z)) for z in H.windows(H.pid_of(h)) if 'Options' in H.cls(z)]); m('press_keys',keys='esc',look=False); time.sleep(1); m('look')
print(m('do_steps',steps=[S('click',x=34,y=56),S('move',x=70,y=81),S('move',x=385,y=81),S('click',x=410,y=118),S('wait_until',window='Sheet1',timeout=20),S('wait',seconds=1)],png='r2.png')); m.end(); print('fg',w.end()[1])
