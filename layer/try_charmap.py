# starts its own copy of Character Map, puts the layer into that one process, clicks in it, closes it
import hands as H,ctypes as C,ctypes.wintypes as W,subprocess,time
k=C.WinDLL('kernel32',use_last_error=True); P=C.c_void_p
def sig(f,r,*a): f.restype=r; f.argtypes=a
sig(k.VirtualAllocEx,P,W.HANDLE,P,C.c_size_t,W.DWORD,W.DWORD); sig(k.WriteProcessMemory,W.BOOL,W.HANDLE,P,P,C.c_size_t,P); sig(k.CreateRemoteThread,W.HANDLE,W.HANDLE,P,C.c_size_t,P,P,W.DWORD,P); sig(k.GetModuleHandleW,W.HMODULE,W.LPCWSTR); sig(k.GetProcAddress,P,W.HMODULE,C.c_char_p); sig(k.WaitForSingleObject,W.DWORD,W.HANDLE,W.DWORD)
p=subprocess.Popen([r'C:\Windows\System32\charmap.exe']); time.sleep(1.5)
try:
    h=W.HANDLE(int(p._handle)); s=C.create_unicode_buffer(r'U:\many-hands\layer\hands64.dll'); m=k.VirtualAllocEx(h,None,C.sizeof(s),0x3000,4); k.WriteProcessMemory(h,m,s,C.sizeof(s),None)
    t=k.CreateRemoteThread(h,None,0,k.GetProcAddress(k.GetModuleHandleW('kernel32.dll'),b'LoadLibraryW'),m,0,None); k.WaitForSingleObject(t,10000)
    a=H.Hand(1,p.pid); top=H.windows(p.pid)[0]; x,y,r,b=H.rect(top); print(a.drag(x+150,y+15,x+250,y+65),H.rect(top)[0]-x); print(a.click(H.rect(top)[2]-20,H.rect(top)[1]+15)); time.sleep(.5); print('closed by the agent' if p.poll() is not None else 'still open')
finally:
    if p.poll() is None: p.kill()
