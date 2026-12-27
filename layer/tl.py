import sys,os,time,threading; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8'); import hands as H
src=open(r'U:\many-hands\layer\mc.py',encoding='utf8').read().replace("[sys.executable,r'U:\\many-hands\\hands_mcp.py']","[r'U:\\many-hands\\hands.exe']"); exec(src)
S=lambda a,**k:dict(action=a,**k); W=H.W; w=H.Watch(); w.start(); m=MC(); print(m('open_program',program='altium',file=r'U:\many-hands\altium_test\HandsTest.PrjPcb')); h=int([l for l in m('list_windows')[0].split('\n') if 'altium' in l][0].split()[1].rstrip(':')); pid=H.pid_of(h)
H.u.ShowWindow(W.HWND(h),4); H.u.SetWindowPos(W.HWND(h),W.HWND(0),1940,20,1860,1000,0x10); time.sleep(4); m('look',png='r1.png'); r=H.rect(h); shots=[]
def film():
    for i in range(26): shots.append(H.shot(r)); time.sleep(.12)
t=threading.Thread(target=film); t.start(); t0=time.time()
k=1568/ (r[2]-r[0]-16) if (r[2]-r[0]-16)>1568 else 1
print(m('do_steps',steps=[S('move',x=int(110*k),y=int(134*k)),S('click',x=int(110*k),y=int(134*k)),S('type_text',text='Hands'),S('press_keys',keys='ctrl+a'),S('press_keys',keys='backspace'),S('click',x=int(18*k),y=int(43*k)),S('move',x=int(60*k),y=int(66*k))],png='r2.png'),round(time.time()-t0,1)); t.join(); m.end(); os.kill(pid,9); print('fg',w.end()[1])
from PIL import Image
i=Image.new('RGB',(5*360,5*190))
for n,s in enumerate(shots[:25]): i.paste(s.crop((0,30,360,220)),((n%5)*360,(n//5)*190))
i.save('r4.png')
