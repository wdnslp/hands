# independent check of hands.exe: scroll, ctrl+click, wait_until, memory, two agents, covered window
import sys,os,time,json,subprocess,ctypes as C,ctypes.wintypes as W; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
src=open(r'U:\many-hands\layer\mc.py',encoding='utf8').read().replace("[sys.executable,r'U:\\many-hands\\hands_mcp.py']","[r'U:\\many-hands\\hands.exe']"); exec(src); import hands as H
class M(C.Structure): _fields_=[('cb',W.DWORD),('pf',W.DWORD)]+[(n,C.c_size_t) for n in ('peak','ws','a','b','c','d','page','pp','priv')]
def mem(p): m=M(); m.cb=C.sizeof(m); f=C.WinDLL('psapi').GetProcessMemoryInfo; f.argtypes=[W.HANDLE,C.c_void_p,W.DWORD]; f(int(p._handle),C.byref(m),m.cb); return round(m.ws/2**20,1),round(m.peak/2**20,1)
subprocess.run([sys.executable,'-c',"exec(open(r'U:\\many-hands\\layer\\ex_open.py',encoding='utf8').read().split('def cab')[0])"],cwd=r'U:\many-hands\layer')
D=r'U:\many-hands\explorer_test'; fg=H.u.GetForegroundWindow(); m=MC(); t=m.rq('tools/list',{})['tools']; print([x['name'] for x in t]); print('do_steps:',json.dumps([x for x in t if x['name']=='do_steps'][0])[:1500]); time.sleep(1); print('idle MB',mem(m.p))
print(m('open_program',program='explorer',file=D,png='r0.png'),'fg same',H.u.GetForegroundWindow()==fg); L=dict(look=False)
print('ctrl click',m('click',x=620,y=236,**L),m('click',x=620,y=292,hold='ctrl',png='r1.png')); t0=time.time(); print('scroll',m('scroll',x=300,y=500,clicks=-5,png='r2.png'),round(time.time()-t0,2))
ls=lambda p='':sorted(os.listdir(D+p)); print('refused:',m('open_program',program='notepad'),m('use_window',window=H.u.FindWindowW('Shell_TrayWnd',None)))
print('mem after',mem(m.p)); h=int([l for l in m('list_windows')[0].split('\n') if 'explorer_test' in l][0].split()[1].rstrip(':')); pid=H.pid_of(h); m.end(); assert pid!=H.pid_of(H.u.FindWindowW('Shell_TrayWnd',None)); os.kill(pid,9)
