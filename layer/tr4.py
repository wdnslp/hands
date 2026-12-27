# hands.exe on the second screen: my own Explorer window
import sys,os,time,subprocess,ctypes as C,ctypes.wintypes as W; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8')
src=open(r'U:\many-hands\layer\mc.py',encoding='utf8').read().replace("[sys.executable,r'U:\\many-hands\\hands_mcp.py']","[r'U:\\many-hands\\hands.exe']"); exec(src); import hands as H
mons=[]; CB=C.WINFUNCTYPE(W.BOOL,W.HANDLE,W.HDC,C.POINTER(W.RECT),W.LPARAM)
def f(h,d,r,l): x=C.c_uint(); y=C.c_uint(); C.windll.shcore.GetDpiForMonitor(W.HANDLE(h),0,C.byref(x),C.byref(y)); q=r.contents; mons.append((q.left,q.top,q.right,q.bottom,x.value)); return True
H.u.EnumDisplayMonitors(None,None,CB(f),0); print('monitors',mons); two=[q for q in mons if (q[0],q[1])!=(0,0)]
if not two: raise SystemExit('no second screen')
q=two[0]; S=lambda a,**k:dict(action=a,**k)
subprocess.run([sys.executable,'-c',"exec(open(r'U:\\many-hands\\layer\\ex_open.py',encoding='utf8').read().split('def cab')[0])"],cwd=r'U:\many-hands\layer')
D=r'U:\many-hands\explorer_test'; w=H.Watch(); w.start(); m=MC(); m('open_program',program='explorer',file=D); h=int([l for l in m('list_windows')[0].split('\n') if 'explorer_test' in l][0].split()[1].rstrip(':'))
H.u.SetWindowPos(H.W.HWND(h),H.W.HWND(0),q[0]+80,q[1]+60,min(1200,q[2]-q[0]-160),min(760,q[3]-q[1]-120),0x10); time.sleep(1.2); m('look',png='r0.png'); print('window',H.rect(h),'dpi',H.u.GetDpiForWindow(H.W.HWND(h))); open('sess.txt','w').write(str(h)); print('fg',w.end()[1]); m.end()
