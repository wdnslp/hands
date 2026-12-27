# Altium, my own instance only: opening, menu, submenu, new sheet, Preferences, wires by do_steps
from client import *
if any(H.windows(int(l.split(',')[1].strip('"'))) or 1 for l in subprocess.run(['tasklist','/FI','IMAGENAME eq X2.EXE','/FO','CSV','/NH'],capture_output=True,text=True,errors='replace').stdout.splitlines() if l.lower().startswith('"x2.exe"')): raise SystemExit('Altium is already running: it is the owner\'s, test skipped')
kind=sys.argv[1]; m=MC(kind); w=H.Watch(); w.start(); t=time.time(); r=m('open_program','a0.png',program='altium',file=ROOT+r'\altium_test\HandsTest.PrjPcb'); print(kind,r,round(time.time()-t,1),'s',round(m.kb),'KB',m.mem())
l=[l for l in m('list_windows').split('\n') if 'altium' in l]; print(l); h=int(l[0].split()[1].rstrip(':')); p=H.pid_of(h); open(OUT+r'\altium.txt','w').write(f'{h} {p}'); print('rect',H.rect(h),'fg',[(H.cls(x),H.pid_of(x)==p) for x in w.fg],w.why); w.end(); m.end()
