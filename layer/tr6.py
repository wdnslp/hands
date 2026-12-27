# is the picture after an action finished? compare it with a look a second later, on whichever screen the window is
import sys,os,time; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
from PIL import Image,ImageChops
src=open(r'U:\many-hands\layer\mc.py',encoding='utf8').read().replace("[sys.executable,r'U:\\many-hands\\hands_mcp.py']","[r'U:\\many-hands\\hands.exe']"); exec(src); import hands as H
h=int(open('sess.txt').read()); D=r'U:\many-hands\explorer_test'; m=MC(); m('use_window',window=h); bad=0
def check(n,**k):
    global bad
    t=time.time(); r=m(n,png='r1.png',**k); t=time.time()-t; time.sleep(1); m('look',png='r2.png'); a,b=Image.open('r1.png').convert('L'),Image.open('r2.png').convert('L'); d=100.0 if a.size!=b.size else 100*sum(ImageChops.difference(a,b).point(lambda v:255 if v>40 else 0).histogram()[255:])/(a.width*a.height); ok=d<1.5; bad+=not ok; print('OK  ' if ok else 'BAD ',n,k,r,'changed later %.2f%%'%d,round(t,2),'s',flush=True)
for y in (313,313,313): check('drag',x=824,y=y,to_x=805,to_y=276)
for i in range(3): check('click',x=824,y=313,button='right',hold='shift'); r=H.rect(h); i==2 and H.shot((r[0]+1000,r[1]+250,r[0]+2200,min(r[3],1440))).save('r4.png'); m('press_keys',keys='esc',look=False)
check('click',x=805,y=276,times=2); check('press_keys',keys='alt+left'); print('bad',bad,sorted(os.listdir(D+r'\Тексты'))); m.end()
