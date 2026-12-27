from c import *; import glob
w=subprocess.Popen([sys.executable,N+r'\win.py'],stdout=-1,text=True,env={**os.environ,'HANG':'7'}); pid,hw=map(int,w.stdout.readline().split()); time.sleep(.5)
exe=max(glob.glob(N+r'\target\debug\deps\hands-*.exe'),key=os.path.getmtime)
t=subprocess.Popen([exe,'live','--ignored','--nocapture'],stdin=-1,stdout=open("live.log","w"),stderr=subprocess.STDOUT,text=True,encoding='utf8',env={**os.environ,'HANDS_LIVE':f'{pid} {hw}'})
o=W.POINT(0,0); u.ClientToScreen(W.HWND(hw),C.byref(o)); B=(o.x-6,o.y-4,o.x+396,o.y+146); fg=u.GetForegroundWindow(); out=[]
def do(s): t.stdin.write(s+'\n'); t.stdin.flush()
def shot(n): out.append((n,grab(B)))
z=lambda i,y=95:f'{o.x+i*65+30} {o.y+y}'
try:
    for i,n in enumerate('link wait size own'.split()):
        do('go '+z(i)); time.sleep(.75); shot(n)
        if n=='wait': time.sleep(.45); shot('wait later')
        if n=='link': do('down'); time.sleep(.12); shot('press'); time.sleep(.5); shot('held'); do('up'); time.sleep(.5); shot('released')
    do('go '+z(5)); time.sleep(.6); shot('cross')
    do(f'go {o.x+150} {o.y+22}'); time.sleep(.6); shot('over text'); do('down'); do('up'); do('text hello cursor'); time.sleep(.5); shot('typed'); time.sleep(2); shot('typed +2 s')
    do('drag '+z(5)+' '+z(0)); 
    for k in range(5): time.sleep(.13); shot(f'drag {k}')
    do('go '+z(4)); time.sleep(.6); do('down'); do('up'); time.sleep(.25); shot('hang .25')
    for k in (.35,.5,1,3): time.sleep(k); shot('hang +%s'%k)
    time.sleep(3); shot('after hang'); time.sleep(3); shot('rest')
finally:
    w.kill() if t.poll() is not None else (t.stdin.close(),t.wait(20),w.kill())
print('foreground same',fg==u.GetForegroundWindow()); sheet(out,'live.png',5,1)
