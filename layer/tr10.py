import sys,os,time; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
src=open(r'U:\many-hands\layer\mc.py',encoding='utf8').read().replace("[sys.executable,r'U:\\many-hands\\hands_mcp.py']","[r'U:\\many-hands\\hands.exe']"); exec(src); import hands as H
S=lambda a,**k:dict(action=a,**k); h=int(open('sess.txt').read()); w=H.Watch(); w.start(); m=MC(); m('use_window',window=h)
print(m('do_steps',steps=[S('click',x=1000,y=650),S('press_keys',keys='ctrl+w'),S('wait',seconds=.5)]+[S('click',x=x,y=y) for x,y in [(626,243),(882,243),(882,413),(626,413),(626,243)]]+[S('click',x=626,y=243,button='right'),S('press_keys',keys='esc'),S('click',x=1050,y=600)],png='r1.png')); r=H.rect(h); H.shot(r).save('altium_na_noute.png')
m('drag',x=754,y=413,to_x=1010,to_y=498,png='r2.png'); m.end(); print('fg',w.end()[1]); os.kill(H.pid_of(h),9)
