from c import *
import statistics as st
R={}
for tag,exe in (('old',N+r'\old\hands.exe'),('new',N+r'\hands.exe'))*3:
    m=MC(exe); h,p=explorer(m)
    try:
        place(h,1100,560,800,460); m('look'); d=R.setdefault(tag,dict(pic=[],nopic=[],type=[],cpu=[]))
        for i in range(8):
            y=[208,236][i%2]; t=time.time(); m('click',x=630,y=y); d['pic'].append(time.time()-t); t=time.time(); m('click',x=640,y=y+4,look=False); d['nopic'].append(time.time()-t); time.sleep(.6)
        m('press_keys',keys='f2'); t=time.time(); m('type_text',text='abcdefghij'*4,look=False); d['type'].append(time.time()-t); m('press_keys',keys='esc'); m('move',x=600,y=300)
        time.sleep(3); a=m.cpu(); time.sleep(5); d['cpu'].append(round(m.cpu()-a,3))
    finally: m.end(); close(p)
for k,d in R.items(): print(k,{a:(round(st.median(v),3),round(min(v),3),round(max(v),3)) for a,v in d.items()})
m=MC(); print(m('open_program',program='charmap')); h=[int(l.split()[1].rstrip(':')) for l in m('list_windows').split('\n') if 'charmap' in l][0]; p=pid_of(h)
try:
    place(h,1300,480,500,520); m('look'); open('shots/cm.png','wb').write(m.img); r=rect(h); ed=[]
    E=C.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM); u.EnumChildWindows(W.HWND(h),E(lambda c,l:(ed.append((c,rect(c))) ,True)[1]),0)
    b=C.create_unicode_buffer(99); e=[(c,q) for c,q in ed if (u.GetClassNameW(W.HWND(c),b,99),b.value)[1].lower().find('edit')>=0]; print([(q) for c,q in e])
    q=e[0][1]; x,y=q[0]-r[0]+30-8,q[1]-r[1]+10; m('click',x=x,y=y); m('type_text',text='abc'); grab((r[0]+8,q[1]-60,r[2]-8,q[3]+40)).save('shots/cm2.png')
finally: m.end(); close(p)
