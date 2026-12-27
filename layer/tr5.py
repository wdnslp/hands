import sys,os,time; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
src=open(r'U:\many-hands\layer\mc.py',encoding='utf8').read().replace("[sys.executable,r'U:\\many-hands\\hands_mcp.py']","[r'U:\\many-hands\\hands.exe']"); exec(src); import hands as H
S=lambda a,**k:dict(action=a,**k); h=int(open('sess.txt').read()); D=r'U:\many-hands\explorer_test'; ls=lambda p='':sorted(os.listdir(D+p)); w=H.Watch(); w.start(); m=MC(); m('use_window',window=h)
print('rename',m('do_steps',steps=[S('click',x=826,y=534),S('wait',seconds=.5),S('press_keys',keys='f2'),S('wait',seconds=.5),S('press_keys',keys='ctrl+a'),S('type_text',text='на ноуте.txt'),S('press_keys',keys='enter'),S('wait',seconds=.6)]),'на ноуте.txt' in ls())
print('drag',m('drag',x=818,y=424,to_x=815,to_y=239,png='r1.png'),ls(r'\Картинки')); time.sleep(.5); r=H.rect(h)
print('double',m('click',x=815,y=239,times=2,png='r2.png')); m('press_keys',keys='alt+left',look=False); time.sleep(.6); print('menu',m('click',x=824,y=313,button='right',hold='shift',png='r3.png')); H.shot((r[0],r[1],r[2],min(r[3],1440))).save('r4.png'); m('press_keys',keys='esc')
n,fg,_=w.end(); print('fg',fg,w.why,'real mouse moved',w.moves); m.end()
