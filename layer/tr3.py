import sys,os,time; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
src=open(r'U:\many-hands\layer\mc.py',encoding='utf8').read().replace("[sys.executable,r'U:\\many-hands\\hands_mcp.py']","[r'U:\\many-hands\\hands.exe']"); exec(src); import hands as H
S=lambda a,**k:dict(action=a,**k); h=int(open('sess.txt').read()); m=MC(); m('use_window',window=h)
print(m('do_steps',steps=[S('click',x=1000,y=700),S('press_keys',keys='ctrl+w'),S('wait',seconds=.6),S('click',x=560,y=250),S('wait',seconds=.3),S('click',x=800,y=250),S('wait',seconds=.3),S('click',x=800,y=250),S('wait',seconds=.3),S('click',x=800,y=450),S('wait',seconds=.3),S('click',x=800,y=450),S('wait',seconds=.3),S('click',x=1100,y=450),S('wait',seconds=.3),S('click',x=1100,y=450),S('wait',seconds=.3),S('click',x=1100,y=450,button='right'),S('wait',seconds=.3),S('press_keys',keys='esc'),S('click',x=1250,y=700)],png='r1.png'))
print(m('scroll',x=800,y=350,clicks=2,hold='ctrl',png='r2.png')); m.end()
