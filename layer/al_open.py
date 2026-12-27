import hands as H,subprocess,time,sys
sys.stdout.reconfigure(encoding='utf8'); si=subprocess.STARTUPINFO(); si.dwFlags|=1; si.wShowWindow=4
p=subprocess.Popen([r'U:\progfiles\altium\X2.EXE',r'U:\many-hands\altium_test\HandsTest.PrjPcb'],cwd=r'U:\progfiles\altium',startupinfo=si); print('PID',p.pid); t=time.time(); last=None
import al_early; al_early.put(p); print('layer in at start')
while time.time()-t<55:
    w=[(hex(h),H.cls(h),H.rect(h)) for h in H.windows(p.pid)]
    if w!=last: 0 and print(round(time.time()-t,1),w,flush=True); last=w
    if p.poll() is not None: print('exited',p.returncode); break
    m=[h for h in H.windows(p.pid) if H.cls(h)=='TDocumentForm']
    if m: time.sleep(4); open('al_top.txt','w').write(hex(m[0])); print('READY',hex(m[0])); break
    time.sleep(.5)
