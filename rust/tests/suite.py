# Tests of hands.exe through the real protocol. Only Explorer windows and test windows opened here are touched.
from client import *
from PIL import Image
only=set(sys.argv[1:]); res=[]
def ck(n,v,info=''): res.append((n,bool(v))); print('OK  ' if v else 'FAIL',n,info,flush=True)
def on(k): return not only or k in only
def rows(p=D): q=sorted(os.listdir(p),key=lambda n:n.lower().replace('ё','е')); return [n for n in q if os.path.isdir(p+'\\'+n)]+[n for n in q if not os.path.isdir(p+'\\'+n)]
def at(n): return dict(x=620,y=180+28*rows().index(n)) # row of a file in the picture of a fresh window
def ls(p=''): return os.listdir(D+p)
def until(f,t=4):
    e=time.time()+t
    while time.time()<e:
        if f(): return True
        time.sleep(.03)
    return False
S=lambda a,**k:dict(action=a,**k)
def SLOT(m): # the number of this server; the owner's own sessions may hold the first ones
    import re; h=[l for l in m('list_windows').split('\n') if 'explorer_test' in l][0].split()[1].rstrip(':'); return int(re.search(r'Клод (\d+)',m('use_window',window=int(h))).group(1))
class Fg: # the human's window: every foreground change goes to one of ours?
    def __enter__(s): s.w=H.Watch(); s.w.start(); time.sleep(.05); return s
    def __exit__(s,*a): s.n,s.fg,_=s.w.end(); s.why=s.w.why

if on('proto'):
    p=subprocess.Popen([ROOT+r'\hands.exe'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf8'); t=time.time(); p.stdin.write('{"jsonrpc":"2.0","id":"a","method":"server/discover","params":{}}\n'); p.stdin.flush(); r=json.loads(p.stdout.readline()); ck('server/discover before initialize -> -32601 at once',r['error']['code']==-32601 and r['id']=='a' and time.time()-t<1,(r,round(time.time()-t,3)))
    p.stdin.write('garbage\n'); p.stdin.flush(); ck('bad JSON -> -32700',json.loads(p.stdout.readline())['error']['code']==-32700); p.stdin.close(); ck('exit code 0 on closed stdin',p.wait(5)==0)
    m=MC(); ck('initialize',m.init['protocolVersion']=='2025-06-18' and m.init['serverInfo']['name']=='hands' and 'do_steps' in m.init['instructions'])
    names=[t['name'] for t in m.rq('tools/list',{})['tools']]; ck('tool list',names=='list_windows open_program use_window look name_points click move drag scroll type_text press_keys clipboard do_steps'.split(),names)
    r=m('click',x=1,y=1); ck('click without a program is an error',m.isError and 'open_program' in r,r); r=m('nope'); ck('unknown tool is an error',m.isError,r); m.end()
if on('refuse'):
    m=MC(); c,hh=cover((100,100,500,500),-2)
    r=m('use_window',window=hh); ck('program outside programs.txt refused, also with a layer inside',m.isError and 'programs.txt' in r,r); c.kill()
    n=subprocess.Popen([r'C:\Windows\System32\charmap.exe']); ok=until(lambda:H.windows(n.pid)); w=H.windows(n.pid)
    if ok: r=m('use_window',window=w[0]); ck('ordinary program outside the list refused, nothing put in',m.isError and 'programs.txt' in r and not os.path.exists(rf'\\.\pipe\hands-{n.pid}'),r)
    n.kill()
    for a in ('notepad',r'C:\Windows\System32\notepad.exe',r'C:\Windows\explorer.exe'): r=m('open_program',program=a); ck(f'open_program {a} refused',m.isError,r)
    for f in (r'C:\Windows\System32\notepad.exe',r'C:\Windows" "C:\Windows\System32\notepad.exe','relative',r'U:\no\such'): r=m('open_program',program='explorer',file=f); ck(f'explorer with {f!r} refused',m.isError,r)
    r=m('use_window',window=H.u.FindWindowW('Shell_TrayWnd',None)); ck('shell Explorer refused',m.isError and 'shell' in r,r); ck('no layer in the shell',not os.path.exists(rf'\\.\pipe\hands-{SHELL}')); m.end()
if on('files'):
    refill(); m=MC(); h,p,r=explorer(m); L=dict(look=False); r=H.rect(h); c,hh=cover(r)
    with Fg() as f:
        m('click',**at('черновик.txt')); m('press_keys',keys='f2'); m('type_text',text='План работ',png='f1.png'); m('press_keys',keys='enter'); ck('rename by F2, single calls, Cyrillic',until(lambda:'План работ.txt' in ls()),ls())
        t=time.time(); r=m('do_steps','f2.png',steps=[S('click',**at('заметка3.txt')),S('press_keys',keys='f2'),S('type_text',text='Ёжик №3 – «кавычки» абв'),S('press_keys',keys='enter')]); ck('rename by one do_steps',until(lambda:'Ёжик №3 – «кавычки» абв.txt' in ls()),(r,round(time.time()-t,2),'s'))
        m('press_keys',keys='f5'); m('drag',png='f3.png',**at('фото1.png'),to_x=620,to_y=180); ck('drag a file to a folder',until(lambda:'фото1.png' in ls(r'\Картинки')) and 'фото1.png' not in ls()); time.sleep(.5)
        r=m('click','f4.png',**at('Картинки'),times=2); ck('double click into a folder',until(lambda:'Картинки' in H.text(h)),r); m('press_keys',keys='alt+left'); until(lambda:'explorer_test' in H.text(h)); time.sleep(.3)
        b=set(ls()); r=m('do_steps','f5.png',steps=[S('click',**at('заметка1.txt')),S('press_keys',keys='ctrl+nokey'),S('press_keys',keys='delete')]); ck('failing step stops the row and is named',r.startswith('STOPPED at step 2 of 3 (press_keys)') and m.kb>5 and set(ls())==b,r)
        r=m('do_steps',steps=[S('click',**at('заметка1.txt')),S('fly'),S('press_keys',keys='delete')]); ck('unknown action stops the row',r.startswith('STOPPED at step 2') and set(ls())==b,r)
        r=m('do_steps',steps=[S('click',x=620)]); ck('missing argument named','y is missing' in r,r)
        t=time.time(); r=m('do_steps',steps=[S('wait_until',window='нет такого',timeout=1),S('press_keys',keys='delete')]); ck('wait_until times out, names the step, gives a picture','STOPPED at step 1' in r and m.kb>5 and 1<time.time()-t<3,(r,round(time.time()-t,2)))
        r=m('do_steps',steps=[S('wait_until',still=True)]); ck('wait_until still',r.startswith('ok'),r); r=m('do_steps',steps=[S('wait_until')]); ck('wait_until without a condition refused','exactly one' in r,r)
    ck('all this in a window covered by another one',H.cls(H.u.WindowFromPoint(H.W.POINT((r_:=H.rect(h))[0]+400,r_[1]+300)))=='HandsHost'); ck('human foreground unchanged',len(f.fg)==1,(f.fg,f.why)); c.kill(); m.end(); close(p)
if on('frame'):
    refill(); m=MC(); h,p,r=explorer(m); H.u.SetWindowPos(H.W.HWND(h),None,450,150,0,0,0x15); m('look'); y0=at('заметка2.txt')
    def shift(): # moves the Properties dialog out past the top left corner of the main window, in the middle of the batch
        d=None
        for _ in range(200):
            d=[q for q in H.windows(p) if q!=h and 'войства' in H.text(q)]
            if d: break
            time.sleep(.02)
        time.sleep(.2); d and H.u.SetWindowPos(H.W.HWND(d[0]),None,250,20,0,0,0x15); shift.d=d
    t=threading.Thread(target=shift); t.start()
    r=m('do_steps','d1.png',steps=[S('click',**at('заметка1.txt')),S('press_keys',keys='alt+enter'),S('wait_until',window='свойства'),S('wait',seconds=1),S('wait_until',still=True),S('click',**y0),S('press_keys',keys='f2'),S('type_text',text='верный файл'),S('press_keys',keys='enter')]); t.join()
    ck('wait_until: the dialog appeared',r.startswith('ok'),r); ck('clicks stay right with a dialog sticking out left and up',until(lambda:'верный файл.txt' in ls()) and 'заметка1.txt' in ls() and 'заметка2.txt' not in ls(),ls())
    im=Image.open(OUT+r'\d1.png'); R=H.rect(h); ck('the returned picture is wider than the window',im.width>R[2]-R[0],im.size)
    dr=H.rect(shift.d[0]); ax=min(dr[0]+7,R[0]+7); ay=dr[1]; m2=threading.Timer(.6,lambda:None); r=m('do_steps','d2.png',steps=[S('press_keys',keys='esc')]) if False else m('click','d2.png',x=dr[2]-7-ax-22,y=16); ck('after the picture, coordinates follow the new picture (dialog closed by its cross)',until(lambda:not H.u.IsWindow(H.W.HWND(shift.d[0]))),r)
    r=m('do_steps',steps=[S('click',**at('заметка1.txt')),S('press_keys',keys='alt+enter'),S('wait_until',window='свойства'),S('press_keys',keys='esc'),S('wait_until',window_closed='свойства')]); ck('wait_until window_closed',r.startswith('ok'),r)
    # a menu that opens past the right and lower edge
    H.u.SetWindowPos(H.W.HWND(h),None,300,40,1000,560,0x14); time.sleep(.5); m('look','e0.png'); a=rows()
    r=m('do_steps','e1.png',steps=[S('click',x=900,y=500,button='right',hold='shift'),S('wait_until',still=True),S('press_keys',keys='esc'),S('click',**at('черновик.txt')),S('press_keys',keys='f2'),S('type_text',text='после меню'),S('press_keys',keys='enter')]); ck('clicks stay right after a menu past the edge',until(lambda:'после меню.txt' in ls()),(r,ls()))
    r=m('click','e2.png',x=900,y=500,button='right',hold='shift'); im=Image.open(OUT+r'\e2.png'); ck('that menu really reached past the window',im.height>570 or im.width>1000,im.size); m('press_keys',keys='esc'); m.end(); close(p)
if on('stop'):
    refill(); m=MC(); h,p,r=explorer(m); q=H.Pipe(p); slot=next(i for i in range(1,33) if q(f'state {i}').split()[1]!='pos=-1,-1') if 0 else SLOT(m); st=lambda:q(f'state {slot}'); f=at('фото1.png'); X,Y=H.rect(h)[:2]
    def mid(): # until the hand has carried the file away from its row
        e=time.time()+5
        while time.time()<e:
            s=st().split(); x,y=map(int,s[1][4:].split(','))
            if s[4]!='capture=0000000000000000' and abs(x-(X+627))>25: return s
            time.sleep(.003)
    drag=dict(x=f['x'],y=f['y'],to_x=300,to_y=900)
    i=m.start('do_steps',steps=[S('drag',**drag),S('click',**at('черновик.txt')),S('press_keys',keys='f2'),S('type_text',text='не должно'),S('press_keys',keys='enter')]); s=mid(); t=time.time(); j=m.post('ping',{}); m.wait(j,5); dt=time.time()-t; u=m.post('server/discover',{}); e=m.wait(u,5)
    m.w(dict(jsonrpc='2.0',method='notifications/cancelled',params=dict(requestId=i))); ck('stdin is read while a call runs: ping and unknown method answered',dt<.2 and e['error']['code']==-32601,round(dt,3)); print('   state in the middle',s)
    ck('cancel releases the held button',until(lambda:'capture=0000000000000000' in st(),2),st()); time.sleep(1.5); ck('cancelled: no answer, later steps not run, file in place',i not in m.raw and 'черновик.txt' in ls() and 'фото1.png' in ls() and not ls(r'\Картинки'),ls()); r=m('look','s1.png'); ck('the server works on after a cancel',m.kb>5)
    r=m('click',**at('фото2.png')); ck('click after a cancel',r=='ok',r)
    i=m.start('drag',**drag); s=mid(); t=time.time(); m.p.stdin.close(); code=m.p.wait(5); print('   state in the middle',s,'exit',code,'after',round(time.time()-t,3)); a=st(); time.sleep(.5)
    ck('stdin closed in mid-drag: button released, server gone, file in place',s and 'capture=0000000000000000' in a and code==0 and 'фото1.png' in ls() and set(rows()[:2])=={'Картинки','Тексты'} and not ls(r'\Картинки')+ls(r'\Тексты'),a)
    n=MC(); n('use_window',window=h); n('move',x=700,y=700,look=False); time.sleep(.3); r=n('look','s2.png'); n('click',**at('фото2.png')); n('press_keys',keys='f2'); n('type_text',text='жив'); n('press_keys',keys='enter'); ck('a new server works in the same window',until(lambda:'жив.png' in ls()),ls()); n.end(); close(p)
if on('two'):
    refill(); 
    with Fg() as f:
        a,b=MC(),MC(); h,p,r=explorer(a); r2=b('use_window',window=h); print('  ',r,'|',r2); R=H.rect(h); c,hh=cover(R); time.sleep(.4); f.w.fg[:]=f.w.fg[-1:]
        ck('covered',H.cls(H.u.WindowFromPoint(H.W.POINT((R[0]+R[2])//2,(R[1]+R[3])//2)))=='HandsHost'); A=at('фото1.png'); B=at('заметка1.txt')
        ta=threading.Thread(target=lambda:a('drag',**A,to_x=620,to_y=180,look=False)); ta.start(); ta.join(); time.sleep(.5); B=at('заметка1.txt'); r3=b('drag',**B,to_x=620,to_y=208,look=False); print('   second:',r3[:60])
        if 'not pressed' in r3: time.sleep(.6); b('drag',**at('заметка1.txt'),to_x=620,to_y=208,look=False)
        ck('two servers, one covered window: each carries its file',until(lambda:'фото1.png' in ls(r'\Картинки') and 'заметка1.txt' in ls(r'\Тексты')),(ls(),ls(r'\Картинки'),ls(r'\Тексты'))); H.shot(R).save(OUT+r'\covered.png')
        c.kill(); time.sleep(.6); ts=[threading.Thread(target=q,args=('move',),kwargs=k) for q,k in ((a,dict(x=900,y=400)),(b,dict(x=700,y=500)))]; [t.start() for t in ts]; [t.join() for t in ts]; H.shot(R).save(OUT+r'\two.png')
        H.shot(R).crop((680,380,1119,620)).resize((1317,720)).save(OUT+r'\two_big.png')
    py=MC('python'); r3=py('use_window',window=h); py('move',x=800,y=600,look=False); time.sleep(.1); H.shot(R).crop((680,380,1119,680)).resize((1317,900)).save(OUT+r'\three_big.png'); ck('the Python server beside them takes the next colour','Клод' in r3,r3); py.end()
    ck('human foreground unchanged while covered',len(f.fg)<=1,(f.fg,f.why)); a.end(); b.end(); close(p)
if on('kill'): # not a requirement: what a hard kill leaves behind, and whether the next server copes
    refill(); m=MC(); h,p,r=explorer(m); q=H.Pipe(p); I=SLOT(m); f=at('фото1.png'); X=H.rect(h)[0]; m.start('drag',x=f['x'],y=f['y'],to_x=300,to_y=900)
    while 'capture=0000000000000000' in q(f'state {I}') or abs(int(q(f'state {I}').split()[1][4:].split(',')[0])-(X+627))<25: time.sleep(.003)
    m.p.kill(); time.sleep(.5); print('   after TerminateProcess in mid-drag:',q(f'state {I}')); n=MC(); n('use_window',window=h); n('click','k1.png',**at('фото2.png')); n('press_keys',keys='f2'); n('type_text',text='жив'); n('press_keys',keys='enter'); ck('after a hard kill in mid-drag the next server works on the right file',until(lambda:'жив.png' in ls()) and 'фото1.png' in ls() and 'фото2.png' not in ls(),(ls(),ls(r'\Картинки'))); print('  ',q(f'state {I}')); n.end(); close(p)
print(sum(v for _,v in res),'of',len(res)); print('failed:',[n for n,v in res if not v])
