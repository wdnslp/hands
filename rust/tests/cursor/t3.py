from c import *; import glob
w=subprocess.Popen([sys.executable,N+r'\win.py'],stdout=-1,text=True,env={**os.environ,'HANG':'7'}); pid,hw=map(int,w.stdout.readline().split()); time.sleep(.5)
exe=max(glob.glob(N+r'\target\debug\deps\hands-*.exe'),key=os.path.getmtime)
t=subprocess.Popen([exe,'live','--ignored','--nocapture'],stdin=-1,stdout=open("live.log","w"),stderr=subprocess.STDOUT,text=True,encoding='utf8',env={**os.environ,'HANDS_LIVE':f'{pid} {hw}'})
o=W.POINT(0,0); u.ClientToScreen(W.HWND(hw),C.byref(o)); B=(o.x-6,o.y-4,o.x+396,o.y+146); fg=u.GetForegroundWindow(); out=[]
def do(s): t.stdin.write(s+'\n'); t.stdin.flush()
u.WindowFromPoint.argtypes=[W.POINT]; u.WindowFromPoint.restype=W.HWND
def clear(): return all(pid_of(u.WindowFromPoint(W.POINT(x,y)))==pid for x in range(B[0]+20,B[2]-10,40) for y in (B[1]+12,B[1]+60,B[3]-8))
def shot(n):
    if clear(): out.append((n,grab(B)))
    else: print('covered by somebody:',n)
z=lambda i,y=95:f'{o.x+i*65+30} {o.y+y}'
try:
    for i,n in enumerate('link wait size own'.split()):
        do('go '+z(i)); time.sleep(.75); shot(n)
        if n=='wait': time.sleep(.45); shot('wait later')
        if n=='link': do('down'); time.sleep(.12); shot('press'); time.sleep(.5); shot('held'); do('up'); time.sleep(.5); shot('released')
    do('go '+z(5)); time.sleep(.6); shot('cross')
    do('go %d %d'%(o.x+393,o.y+100)); time.sleep(.6); shot('window edge'); do(f'go {o.x+150} {o.y+22}'); time.sleep(.6); shot('over text')
    do('key ctrl+a'); do('text ab'); time.sleep(.4); shot('typed ab'); do('down'); time.sleep(.2); shot('press in text'); do('up')
finally:
    w.kill() if t.poll() is not None else (t.stdin.close(),t.wait(20),w.kill())
print('foreground same',fg==u.GetForegroundWindow()); sheet(out,'live2.png',5,1)
