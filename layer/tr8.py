import sys,os,time; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
src=open(r'U:\many-hands\layer\mc.py',encoding='utf8').read().replace("[sys.executable,r'U:\\many-hands\\hands_mcp.py']","[r'U:\\many-hands\\hands.exe']"); exec(src); import hands as H
S=lambda a,**k:dict(action=a,**k); h=int(open('sess.txt').read()); w=H.Watch(); w.start(); m=MC(); m('use_window',window=h)
print(m('do_steps',steps=[S('click',x=1405,y=56),S('wait_until',window='Preferences',timeout=15)],png='r1.png')); m('press_keys',keys='esc',look=False); time.sleep(1); m('look')
# File > New > Schematic: rows of the menus are 1.27 times lower than on the first screen
print(m('do_steps',steps=[S('click',x=34,y=56),S('move',x=70,y=81)],png='r2.png')); m.end(); print('fg',w.end()[1])
