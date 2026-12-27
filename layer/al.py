# al.py "<python using a (the agent), X,Y (window corner), snap()>"
import hands as H,time,sys; from arrow import Arrow
sys.stdout.reconfigure(encoding='utf8'); top=int(open('al_top.txt').read(),0); pid=H.pid_of(top); X,Y,R,B=H.rect(top); w=H.Watch(); a=H.Hand(1,pid,Arrow('Агент')); a.p('trace 2'); w.hands=[a]; w.start(); a.pos=(X+700,Y+500)
def snap(n='al.png',box=None): time.sleep(.2); H.shot((X,Y,R,B) if not box else (X+box[0],Y+box[1],X+box[2],Y+box[3])).save(n)
def c(x,y,b=0,n=1): return a.click(X+x,Y+y,b,n)
def wins(): return [(hex(z),H.cls(z),H.text(z)[:40],H.rect(z)) for z in H.windows(pid)]
s=time.sleep
try: exec(sys.argv[1])
finally: print('human:',w.end(),'real mouse moved in',w.moves,'samples',[q for q in w.why][1:])
