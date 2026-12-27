# The arrow on the screen, old above, new below: at rest, pressing (ring), over text; then under a foreign window.
# The target is my own test window host.exe; hands.exe runs from a copy with its own programs.txt.
from client import *
import client,shutil
from PIL import Image
B=OUT+r'\box'; os.makedirs(B+r'\layer',exist_ok=True); shutil.copy(ROOT+r'\hands.exe',B); shutil.copy(ROOT+r'\layer\hands64.dll',B+r'\layer'); open(B+r'\programs.txt','w').write('host = '+ROOT+r'\layer\host.exe')
class New(MC):
    def __init__(s): client.ROOT=B; MC.__init__(s,'rust'); client.ROOT=ROOT
class Old: # hands.py + arrow.py without the server, which refuses host.exe
    def __init__(s): from arrow import Arrow; s.A=Arrow
    def __call__(s,t,window=None,x=0,y=0,button='',look=0):
        if t=='use_window': r=H.rect(window); s.o=r; s.a=s.A('Клод 1',slot=1); s.h=H.Hand(1,H.pid_of(window),s.a); s.a.pid=H.pid_of(window); s.h.pos=(r[0]+300,r[1]+300)
        elif t=='move': s.h.move(s.o[0]+7+x,s.o[1]+y)
        else: s.h.click(s.o[0]+7+x,s.o[1]+y,2)
    def end(s): s.a.live=False
o=Image.new('RGB',(1500,840)); cnt=lambda i:sum(1 for q in i.getdata() if q[0]>230 and 100<q[1]<140 and q[2]<25)
for row,kind in enumerate(('python','rust')):
    c,hh=cover((1000,80,1860,940)); m=New() if kind=='rust' else Old(); r=m('use_window',window=hh); X,Y=H.rect(hh)[0]+7,H.rect(hh)[1]; print(r)
    def g(i,x,y): o.paste(H.shot((X+x-40,Y+y-40,X+x+85,Y+y+65)).resize((500,420),Image.NEAREST),(i*500,row*420))
    m('move',x=500,y=500,look=False); time.sleep(.3); g(0,500,500)
    t=threading.Thread(target=lambda:m('click',x=500,y=500,button='middle',look=False)); t.start(); time.sleep(.02 if kind=='rust' else .03); g(1,500,500); t.join()
    m('move',x=200,y=85,look=False); time.sleep(.3); g(2,200,85); m('move',x=500,y=500,look=False); time.sleep(.3)
    a=H.shot((X+460,Y+460,X+590,Y+570)); c2,h2=cover((1000,80,1860,940)); time.sleep(.6); b=H.shot((X+460,Y+460,X+590,Y+570)); c2.kill(); time.sleep(.6); d=H.shot((X+460,Y+460,X+590,Y+570)); print(kind,'arrow pixels: over its program',cnt(a),', under a foreign window',cnt(b),', after it left',cnt(d))
    if kind=='rust':
        time.sleep(60); e=H.shot((X+460,Y+460,X+590,Y+570)); print('  a minute later',cnt(e)); m('move',x=505,y=500,look=False); time.sleep(.2); print('  after the next move',cnt(H.shot((X+460,Y+460,X+590,Y+570))))
    m.end(); c.kill()
o.save(OUT+r'\looks.png')
