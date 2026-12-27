# puts the layer into the one Altium process that was started for the test, with the empty HandsTest project
import hands as H,ctypes as C,ctypes.wintypes as W,sys
k=C.WinDLL('kernel32',use_last_error=True); P=C.c_void_p
def sig(f,r,*a): f.restype=r; f.argtypes=a
sig(k.OpenProcess,W.HANDLE,W.DWORD,W.BOOL,W.DWORD); sig(k.VirtualAllocEx,P,W.HANDLE,P,C.c_size_t,W.DWORD,W.DWORD); sig(k.WriteProcessMemory,W.BOOL,W.HANDLE,P,P,C.c_size_t,P); sig(k.CreateRemoteThread,W.HANDLE,W.HANDLE,P,C.c_size_t,P,P,W.DWORD,P); sig(k.GetModuleHandleW,W.HMODULE,W.LPCWSTR); sig(k.GetProcAddress,P,W.HMODULE,C.c_char_p); sig(k.WaitForSingleObject,W.DWORD,W.HANDLE,W.DWORD)
top=int(sys.argv[1],0); pid=H.pid_of(top)
assert H.cls(top)=='TDocumentForm' and 'HandsTest' in H.text(top) and pid!=H.pid_of(H.u.FindWindowW('Shell_TrayWnd',None)),'not my test window'
h=k.OpenProcess(0x43A,False,pid); s=C.create_unicode_buffer(r'U:\many-hands\layer\hands64.dll'); m=k.VirtualAllocEx(h,None,C.sizeof(s),0x3000,4); k.WriteProcessMemory(h,m,s,C.sizeof(s),None)
t=k.CreateRemoteThread(h,None,0,k.GetProcAddress(k.GetModuleHandleW('kernel32.dll'),b'LoadLibraryW'),m,0,None); k.WaitForSingleObject(t,10000)
a=H.Hand(1,pid); print('layer answers:',a.state())
