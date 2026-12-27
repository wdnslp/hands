import hands as H,subprocess,time,threading,os
w=H.Watch(); w.start(); out=[]
p=subprocess.Popen([r'U:\many-hands\layer\host.exe'],stdout=subprocess.PIPE,text=True,bufsize=1,encoding='utf8'); threading.Thread(target=lambda:[out.append(l.strip()) for l in p.stdout],daemon=True).start()
time.sleep(1.5); top=int(out[0].split()[1]); a,b=H.Hand(1,p.pid),H.Hand(2,p.pid); a.p('trace 2'); w.hands=[a,b]
ch={u:c for c in H.children(top) for u in [H.u.GetDlgCtrlID(H.W.HWND(c))]}; mid=lambda c:((H.rect(c)[0]+H.rect(c)[2])//2,(H.rect(c)[1]+H.rect(c)[3])//2)
res=[]
def ck(n,v): res.append((n,bool(v))); print('OK  ' if v else 'FAIL',n,'' if v else (out[-4:],a.state()),flush=True)
def said(s,t=1.5):
    e=time.time()+t
    while time.time()<e:
        if s in out: return True
        time.sleep(.02)
try:
    a.click(*mid(ch[100])); ck('button',said('button'))
    a.click(*mid(ch[1])); b.click(*mid(ch[2]))
    ta=threading.Thread(target=a.type,args=('hello one ',)); tb=threading.Thread(target=b.type,args=('привет два',)); ta.start(); tb.start(); ta.join(); tb.join(); ck('two hands type in two fields at once',H.text(ch[1])=='hello one ' and H.text(ch[2])=='привет два'); print(repr(H.text(ch[1])),repr(H.text(ch[2])))
    a.key('ctrl+s'); ck('shortcut',said('Ctrl+S'))
    x,y,r,bt=H.rect(top); a.click(x+25,y+45); time.sleep(.4); H.shot((x,y,r,y+300)).save('menu.png'); a.click(x+50,y+75); ck('menu bar',any(q.startswith('menu 2') for q in out))
    a.click(x+300,y+500,1); time.sleep(.4); b.click(*mid(ch[100])); time.sleep(.1); ck('second hand clicks while first has a menu open',out.count('button')==2); a.click(x+330,y+537); ck('context menu',any(o.startswith('context 30') for o in out)); print([o for o in out if 'context' in o])
    a.drag(x+300,y+15,x+200,y+45); ck('move window',H.rect(top)[0]==x-100 and H.rect(top)[1]==y+30); a.drag(x+200,y+45,x+300,y+15)
    x,y,r,bt=H.rect(top); a.drag(r-4,y+400,r-64,y+400); ck('resize window',H.rect(top)[2] in range(r-62,r-57)); print(r,H.rect(top)[2])
    a.move(H.rect(top)[2]-18,y+400); a.down(); time.sleep(.05); a.up(); ck('scroll bar',any('scroll at' in o for o in out))
    a.click(*mid(ch[101])); time.sleep(.4); ck('dialog opens',said('dialog open')); d=[q for q in H.windows(p.pid) if H.cls(q)=='#32770']; a.key('esc'); ck('dialog closes by Esc',said('dialog closed 2'))
    lb=H.rect(ch[103]); a.click(lb[0]+30,lb[1]+8+3*13); ck('list',H.u.SendMessageW(ch[103],0x188,0,None)>=2)
    a.move(*mid(ch[1])); a.down(); b.click(*mid(ch[100])); ck('second hand clicks while first holds a button',out.count('button')==3); a.up()
    x,y,r,bt=H.rect(top); a.click(r-25,y+15); ck('close window',said('closed'))
finally:
    time.sleep(.3)
    if p.poll() is None: p.kill()
    else: print('exit',p.returncode)
    print('human:',w.end(),'host pid',p.pid); print(sum(v for _,v in res),'of',len(res)); print(out)
