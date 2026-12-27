import sys,os,time; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
src=open(r'U:\many-hands\layer\mc.py',encoding='utf8').read().replace("[sys.executable,r'U:\\many-hands\\hands_mcp.py']","[r'U:\\many-hands\\hands.exe']"); exec(src); import hands as H
S=lambda a,**k:dict(action=a,**k); fg=H.Watch(); fg.start(); m=MC(); t=time.time(); print(m('open_program',program='altium',file=r'U:\many-hands\altium_test\HandsTest.PrjPcb'),round(time.time()-t,1)); h=int([l for l in m('list_windows')[0].split('\n') if 'altium' in l][0].split()[1].rstrip(':')); open('sess.txt','w').write(str(h))
m('do_steps',steps=[S('wait',seconds=4)]); t=time.time()
print(m('do_steps',steps=[S('click',x=1469,y=29),S('wait_until',window='Preferences',timeout=15),S('press_keys',keys='esc'),S('wait_until',window_closed='Preferences'),S('click',x=16,y=30),S('move',x=42,y=49),S('move',x=230,y=49),S('click',x=245,y=92),S('wait_until',window='PCB1',timeout=20)],png='r1.png'),round(time.time()-t,1))
print(fg.end()[1]); m.end()
