# two agents (two separate servers, as two Claude sessions) in one Explorer window that is fully covered by another window
import sys,os,time,threading,subprocess; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
from mc import MC; import hands as H
subprocess.run([sys.executable,'-c',"exec(open(r'U:\\many-hands\\layer\\ex_open.py',encoding='utf8').read().split('def cab')[0])"],cwd=r'U:\many-hands\layer')
D=r'U:\many-hands\explorer_test'; w=H.Watch(); w.start(); a,b=MC(),MC(); print(a('open_program',png='a.png',program='explorer',file=D)); n=[l for l in a('list_windows')[0].split('\n') if 'explorer_test' in l][0]; h=int(n.split()[1].rstrip(':')); print(b('use_window',window=h))
r=H.rect(h); c=subprocess.Popen([r'U:\many-hands\layer\host.exe'],stdout=subprocess.PIPE,text=True); hh=int(c.stdout.readline().split()[1]); H.u.SetWindowPos(H.W.HWND(hh),H.W.HWND(-1),r[0],r[1],r[2]-r[0],r[3]-r[1],0x10); time.sleep(.5); print('covered by',H.cls(H.u.WindowFromPoint(H.W.POINT((r[0]+r[2])//2,(r[1]+r[3])//2))))
ls=lambda p='':sorted(os.listdir(D+p)); print(ls()); t=time.time()
print(a('drag',x=620,y=320,to_x=620,to_y=180,look=False)); time.sleep(.6); print(b('drag',x=620,y=236,to_x=620,to_y=208,look=False)); time.sleep(.8); print(ls(),ls(r'\Картинки'),ls(r'\Тексты'),round(time.time()-t,1)); a('look',png='a.png'); H.shot(r).save('cov.png')
c.kill(); time.sleep(.4); ta=threading.Thread(target=lambda:a('move',x=900,y=400)); tb=threading.Thread(target=lambda:b('move',x=700,y=500)); ta.start(); tb.start(); ta.join(); tb.join(); H.shot(r).save('two.png')
print('fg',w.end()[1],w.why); a.end(); b.end(); os.kill(H.pid_of(h),9)
