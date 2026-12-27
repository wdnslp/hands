import hands as H,subprocess,time,threading,sys
sys.stdout.reconfigure(encoding='utf8'); kind=sys.argv[1]; out=[]; w=H.Watch(); w.start()
p=subprocess.Popen(['powershell','-NoProfile','-STA','-ExecutionPolicy','Bypass','-File',r'U:\many-hands\layer\net.ps1',kind],stdout=subprocess.PIPE,text=True); threading.Thread(target=lambda:[out.append(l.strip()) for l in p.stdout],daemon=True).start()
def wait(f,t=2):
    e=time.time()+t
    while time.time()<e:
        if f(): return True
        time.sleep(.02)
    return False
res=[]
def ck(n,v): res.append(bool(v)); print('OK  ' if v else 'FAIL',kind,n,'' if v else (out[-4:],a.state()),flush=True)
try:
    if not wait(lambda:any(o.startswith('hwnd') for o in out),15): raise SystemExit(out)
    time.sleep(.4); top=int([o for o in out if o.startswith('hwnd')][0].split()[1]); a=H.Hand(1,p.pid); a.p('trace 2'); w.hands=[a]; q=H.W.POINT(0,0); H.u.ClientToScreen(H.W.HWND(top),H.C.byref(q)); x,y=q.x,q.y; print('dpi',H.u.GetDpiForWindow(H.W.HWND(top)))
    a.click(x+95,y+60); ck('button',wait(lambda:'button' in out))
    a.click(x+300,y+60); a.type('привет abc'); ck('typing',wait(lambda:any(o.startswith('text') and o.endswith(' abc') for o in out)))
    a.click(x+18,y+11); time.sleep(.5); H.shot(H.rect(top)).save(f'net_{kind}.png'); m=[H.rect(z) for z in H.windows(p.pid) if z!=top and H.rect(z)[1]>y and H.rect(z)[2]-H.rect(z)[0]>20]; a.click((m[0][0]+m[0][2])//2,(m[0][1]+m[0][3])//2) if m else 0; ck('menu',wait(lambda:'menu open' in out))
    a.click(x+95,y+120); ok=wait(lambda:'dialog' in out); time.sleep(.4); a.key('esc'); ck('dialog opens and closes',ok and wait(lambda:'dialog Cancel' in out))
    x0=H.rect(top); a.drag(x0[0]+300,x0[1]+12,x0[0]+260,x0[1]+42); ck('window moves',H.rect(top)[0]==x0[0]-40)
finally: p.kill(); print(sum(res),'of',len(res),w.end())
