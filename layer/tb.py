# two subagents of ONE server, each in its own browser, at the same time
import sys,time; sys.path.insert(0,r'U:\many-hands\rust\tests'); K=sys.argv[1:] or ['chrome','edge']; sys.argv=['x','none']
exec(open(r'U:\many-hands\rust\tests\suite.py',encoding='utf8').read().split("if on('")[0])
import http.server,functools
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
sv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=r'U:\many-hands\layer')); threading.Thread(target=sv.serve_forever,daemon=True).start(); U=f'http://127.0.0.1:{sv.server_address[1]}/br.html'
def diag():
    print('HANGS',trail[-6:],flush=True)
    for h in wins:
        p=H.pid_of(h); r=[]
        def ask():
            try: z=H.Pipe(p); r.append([z(f'state {i}')[:170] for i in (2,3,4)])
            except Exception as e: r.append(e)
        q=threading.Thread(target=ask,daemon=True); q.start(); q.join(3); print(h,p,'hung',bool(H.u.IsHungAppWindow(H.W.HWND(h))),r or 'the layer does not answer')
    print('KEEP',m.p.pid,[H.pid_of(h) for h in wins],flush=True); os._exit(1)
m=MC(); out={}; trail=[]; T0=time.time(); pass
def run(i,k):
    n=f'агент{i+1}'; t=time.time(); r=m('open_program',f'b{i}_0.png',program=k,url=U,agent=n); out[i]=[r[:140],round(time.time()-t,1)]
T=[threading.Thread(target=run,args=x) for x in enumerate(K)]; [x.start() for x in T]; [x.join() for x in T]; print(out)

L=m('list_windows').split('\n'); wins=[]
for k in K: wins.append([x for x in (int(l.split()[1].rstrip(':')) for l in L if '"P ' in l and (': '+k in l)) if x not in wins][0])
def work(i):
    n=f'агент{i+1}'; h=wins[i]; f=lambda t,p=None,**a:(trail.append((n,t,round(time.time()-T0,1))),m(t,p,agent=n,**a))[1]; T=lambda:H.text(h); t=time.time(); f('look',f'b{i}_0.png'); im=Image.open(OUT+rf'\b{i}_0.png').convert('RGB'); w,hh=im.size
    # the orange square shows where the page begins
    px=im.load(); q=next((x,y) for y in range(60,hh) for x in range(w) if px[x,y][0]>240 and 140<px[x,y][1]<190 and px[x,y][2]<40); ox,oy=q[0]-40,q[1]-260; P=lambda x,y:dict(x=ox+x,y=oy+y); r=[]
    f('click',**P(120,34),look=False); f('type_text',text='привет '+str(i),look=False); time.sleep(.4); r.append(('typed',f'привет {i}' in T()))
    f('click',**P(370,34),look=False); time.sleep(.3); r.append(('button',' b1 ' in T().replace('|',' ')))
    f('drag',**P(80,290),to_x=ox+380,to_y=oy+290,look=False); time.sleep(.3); r.append(('drag','|d340' in T()))
    f('do_steps',steps=[S('click',**P(120,34)),S('press_keys',keys='ctrl+a'),S('press_keys',keys='ctrl+c'),S('press_keys',keys='end'),S('press_keys',keys='ctrl+v')]); time.sleep(.3); r.append(('copy, paste',T().count(f'привет {i}')==2)); r.append(('own clipboard',f'привет {i}' in f('clipboard',action='read')))
    f('click',**P(425,34),look=False); time.sleep(.5); f('look',f'b{i}_1.png'); f('press_keys',keys='down',look=False); f('press_keys',keys='enter',look=False); time.sleep(.3); r.append(('list','two' in T()))
    f('scroll',**P(300,500),clicks=-5,look=False); time.sleep(.8); f('look',f'b{i}_2.png'); r.append(('scroll','|y0' not in T(),T()[:60]))
    out[i]=(K[i],round(time.time()-t,1),T(),r)
c0=H.u.GetClipboardSequenceNumber(); T=[threading.Thread(target=work,args=(i,)) for i in range(len(K))]; [x.start() for x in T]; [x.join(30) for x in T]
for x in T:
    if x.is_alive(): diag()
for i in out: print(out[i])
print('human clipboard untouched',H.u.GetClipboardSequenceNumber()==c0); m.end()
for h in wins: close(H.pid_of(h))
