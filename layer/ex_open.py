import hands as H,subprocess,time,os,sys
from PIL import Image
sys.stdout.reconfigure(encoding='utf8')
D=r'U:\many-hands\explorer_test'; os.makedirs(D,exist_ok=True)
for r_,d_,f_ in os.walk(D,topdown=False):
    [os.remove(r_+'\\'+x) for x in f_]; [os.rmdir(r_+'\\'+x) for x in d_]
for f in ['Картинки','Тексты']: os.makedirs(D+'\\'+f,exist_ok=True)
for i in range(1,4): Image.new('RGB',(320,200),(60*i,120,220-50*i)).save(D+rf'\фото{i}.png'); open(D+rf'\заметка{i}.txt','w',encoding='utf8').write(f'тест {i}')
open(D+r'\черновик.txt','w',encoding='utf8').write('переименуй меня')
def cab(): 
    o=[]; H.u.EnumWindows(H.ENUM(lambda h,l:(o.append((h,H.pid_of(h))) if H.cls(h)=='CabinetWClass' else 0,True)[1]),0); return o
shell=H.pid_of(H.u.FindWindowW('Shell_TrayWnd',None)); before=cab(); print('shell pid',shell,'open windows before',before)
subprocess.Popen(f'explorer.exe /separate,"{D}"'); 
for i in range(40):
    time.sleep(.15); n=[c for c in cab() if c not in before]
    if n: break
time.sleep(1.5); print('new',n)
h,p=n[0]; assert p!=shell; print('TOP',h); H.u.ShowWindow(H.W.HWND(h),4); H.u.SetWindowPos(H.W.HWND(h),H.W.HWND(-1),500,120,1200,760,0x10)
