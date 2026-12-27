# the troubles of the first test with real subagents: moved window, keys right after use_window, slow page and ctrl+c, questions of the browser
import sys,time; sys.path.insert(0,r'U:\many-hands\rust\tests'); sys.argv=['x','none']
exec(open(r'U:\many-hands\layer\tb.py',encoding='utf8').read().split("def diag")[0]); U=U.replace('br.html','slow.html')
m=MC(); f=lambda t,p=None,**a:m(t,p,agent='a',**a); g=lambda t,p=None,**a:m(t,p,agent='b',**a); f('open_program','f0.png',program='chrome',url=U)
h=[int(l.split()[1].rstrip(':')) for l in m('list_windows').split('\n') if ': chrome' in l and '"S b' in l][0]; T=lambda:H.text(h); W_=H.W
try:
    time.sleep(1); ck('the browser asks nothing',"geo=no" in T(),T()); f('look','f1.png'); im=Image.open(OUT+r'\f1.png').convert('RGB'); px=im.load(); q=next((x,y) for y in range(60,im.size[1]) for x in range(im.size[0]) if px[x,y][0]>240 and 140<px[x,y][1]<190 and px[x,y][2]<40); ox,oy=q[0]-40,q[1]-260
    H.u.SetWindowPos(W_.HWND(h),None,330,60,0,0,0x15); time.sleep(.5); f('click',x=ox+360,y=oy+40,look=False); time.sleep(.4); ck('a click after the human moved the window','S b1' in T(),T())
    f('look'); H.u.SetWindowPos(W_.HWND(h),None,700,20,0,0,0x15); time.sleep(.4); r=f('look','f2.png',x=0,y=0,width=300,height=80); ck('a part of the moved window','outside' not in r,r)
    f('do_steps',steps=[S('click',x=ox+500,y=oy+500),S('press_keys',keys='ctrl+l ctrl+c esc esc')]); r=f('clipboard',action='read'); ck('address copied on a slow page','slow.html' in r,r)
    r=f('do_steps',steps=[S('click',x=ox+500,y=oy+500),S('press_keys',keys='ctrl+c')]); ck('told that nothing was copied','nothing' in r.lower(),r[-160:]); r=f('clipboard',action='read'); print('   read again:',r)
    g('use_window',window=h); r=g('do_steps',steps=[S('press_keys',keys='ctrl+t'),S('wait',seconds=.8)]); ck('keys right after use_window',not T().startswith('S b'),(T(),r[:90]))
    t=time.time(); r=f('look',wait_seconds=33); ck('waits as long as asked',time.time()-t>32,round(time.time()-t,1))
finally: m.end(); close(H.pid_of(h))
print('failed:',[n for n,v in res if not v])
