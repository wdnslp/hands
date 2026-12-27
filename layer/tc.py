# the agent's own clipboard: text, between programs, files, pictures; the human's clipboard must not move
import sys,os,time,subprocess,ctypes as C; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8'); import hands as H
exec(open(r'U:\many-hands\layer\mc.py',encoding='utf8').read().replace("[sys.executable,r'U:\\many-hands\\hands_mcp.py']","[r'U:\\many-hands\\hands.exe']"))
u=H.u;W=H.W; S=lambda a,**k:dict(action=a,**k); m=MC(); T=set(sys.argv[1:]) or set('tfp'); kill=[]
def ck(n,v,i=''): print('OK  ' if v else 'FAIL',n,i,flush=True)
def win(t): return [int(l.split()[1].rstrip(':')) for l in m.rq('tools/call',dict(name='list_windows',arguments={}))['content'][0]['text'].split('\n') if t in l and l.startswith('window')]
def xy(h,c): a,b=H.rect(h),H.rect(c); return dict(x=(b[0]+b[2])//2-a[0]-8,y=(b[1]+b[3])//2-a[1])
seq=u.GetClipboardSequenceNumber; s0=seq()
if 't' in T:
    print(m('open_program',program=r'U:\many-hands\layer\host.exe')); a=win('Hands test window')[0]; pa=H.pid_of(a); kill.append(pa); ch={u.GetDlgCtrlID(W.HWND(c)):c for c in H.children(a)}
    m('do_steps',steps=[S('click',**xy(a,ch[1])),S('type_text',text='агент один'),S('press_keys',keys='ctrl+a'),S('press_keys',keys='ctrl+c'),S('click',**xy(a,ch[2])),S('press_keys',keys='ctrl+v')]); ck('copy and paste in one program',H.text(ch[2])=='агент один',repr(H.text(ch[2]))); print(m('clipboard',action='read'))
    os.kill(pa,9); time.sleep(.3); print(m('open_program',program=r'C:\Windows\System32\charmap.exe')); b=win('Таблица символов')[0]; pb=H.pid_of(b); kill.append(pb); e=[c for c in H.children(b) if H.cls(c).upper().startswith('RICHEDIT')][0]; m('do_steps',steps=[S('click',**xy(b,e)),S('press_keys',keys='ctrl+v')]); ck('paste in another program after the first has closed','агент один' in H.text(e),repr(H.text(e)))
    print(m('clipboard',action='write',text='длинный текст '*3)); m('do_steps',steps=[S('press_keys',keys='ctrl+a'),S('press_keys',keys='ctrl+v')]); ck('text put in with the tool',H.text(e).strip()==('длинный текст '*3).strip(),repr(H.text(e)))
    ck('the human clipboard did not move',seq()==s0,(s0,seq()))
if 'f' in T:
    subprocess.run([sys.executable,'-c',"exec(open(r'U:\\many-hands\\layer\\ex_open.py',encoding='utf8').read().split('def cab')[0])"],cwd=r'U:\many-hands\layer'); D=r'U:\many-hands\explorer_test'; s1=seq()
    m('open_program',program='explorer',file=D); h=win('explorer_test')[0]; kill.append(H.pid_of(h)); m('do_steps',steps=[S('click',x=620,y=236),S('press_keys',keys='ctrl+c'),S('wait',seconds=.4),S('click',x=620,y=208,times=2),S('wait',seconds=.8),S('press_keys',keys='ctrl+v'),S('wait',seconds=1)],png='r1.png'); ck('a file copied to another folder',os.listdir(D+r'\Тексты')==['заметка1.txt'],os.listdir(D+r'\Тексты')); print(m('clipboard',action='read')); ck('the human clipboard did not move',seq()==s1,(s1,seq()))
if 'p' in T:
    s2=seq(); m('open_program',program='paint'); h=[w for w in win('Paint') if H.pid_of(w) not in (12892,14920)][0]; kill.append(H.pid_of(h)); r=H.rect(h); u.SetWindowPos(W.HWND(h),W.HWND(1),200,60,1500,900,0x10); time.sleep(1); m('look')
    m('do_steps',steps=[S('click',x=898,y=92),S('click',x=538,y=92),S('drag',x=300,y=300,to_x=420,to_y=400),S('press_keys',keys='ctrl+c'),S('wait',seconds=.5),S('click',x=1000,y=700),S('press_keys',keys='ctrl+v'),S('wait',seconds=.6)],png='r2.png'); print(m('clipboard',action='read')); ck('the human clipboard did not move',seq()==s2,(s2,seq()))
m.end(); [os.kill(p,9) for p in kill if p and u.IsWindow]if 0 else None
for p in kill:
    try: os.kill(p,9)
    except OSError: pass
