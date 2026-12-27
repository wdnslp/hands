import hands as H,time,sys
w=int(sys.argv[1],0); u=H.u; W=H.W
if u.IsZoomed(W.HWND(w)) or u.IsIconic(W.HWND(w)): u.ShowWindow(W.HWND(w),4)
u.SetWindowPos(W.HWND(w),W.HWND(-1),420,60,1480,940,0x10|0x40); time.sleep(1.5); print(H.rect(w),u.IsZoomed(W.HWND(w))); H.shot(H.rect(w)).save('al0.png')
