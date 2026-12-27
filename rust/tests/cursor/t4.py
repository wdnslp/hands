from c import *
from PIL import ImageChops
def uniq(f):
    o=[]
    for t,i in f:
        if not o or ImageChops.difference(o[-1][1],i).getbbox(): o.append((t,i))
    return o
m=MC(); h,p=explorer(m); u.WindowFromPoint.argtypes=[W.POINT]; u.WindowFromPoint.restype=W.HWND
try:
    place(h,1100,560,800,460); m('look'); w=Image.open(__import__('io').BytesIO(m.img)); print(w.size,rect(h))
    R=rect(h); X=1100+560; B=(X,560+120,X+230,560+320); print('on top',pid_of(u.WindowFromPoint(W.POINT(X+60,800)))==p)
    def act(name,**a):
        t=a.pop('tool'); th=m.bg(t,**a); f=film(B,th,.005,4); th.join(); q=uniq(f); print(name,len(f),'frames',len(q),'different',f[-1][0],'s'); return q
    s=[]
    s+=act('click',tool='click',x=630,y=208); s+=act('click2',tool='click',x=630,y=236)
    sheet(s,'clicks.png',6,1)
    sheet(act('drag',tool='drag',x=600,y=236,to_x=740,to_y=290),'drag.png',6,1)
    sheet(act('open folder',tool='click',x=630,y=178,times=2),'folder.png',6,1)
    print('active window is mine',pid_of(u.GetForegroundWindow())==p)
finally: m.end(); close(p)
