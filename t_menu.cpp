// Runs on its own hidden desktop: can a popup menu be driven by a hand that is NOT the real mouse?
#include <windows.h>
#include <windowsx.h>
#include <stdio.h>
#include <string>
static HWND g_owner; static volatile LONG g_result; static volatile bool g_done;
static LRESULT CALLBACK WP(HWND h, UINT m, WPARAM w, LPARAM l){ return DefWindowProcW(h,m,w,l); }
static HWND FindMenuWnd(DWORD tid){ struct C{HWND h;}c{0}; EnumThreadWindows(tid,[](HWND h,LPARAM l)->BOOL{ wchar_t n[64]; GetClassNameW(h,n,64); if(!wcscmp(n,L"#32768")&&IsWindowVisible(h)){((C*)l)->h=h;return FALSE;} return TRUE;},(LPARAM)&c); return c.h; }
struct Args{ HMENU m; int x,y; };
static DWORD WINAPI MenuThread(void* p){ Args*a=(Args*)p; HWND o=CreateWindowExW(0,L"HWOwner",L"",WS_POPUP,0,0,0,0,0,0,GetModuleHandleW(0),0); g_result=-1; g_done=false;
  g_result=TrackPopupMenuEx(a->m,TPM_RETURNCMD|TPM_NONOTIFY,a->x,a->y,o,NULL); printf("   TrackPopupMenuEx returned %ld, err=%lu\n",g_result,GetLastError()); g_done=true; DestroyWindow(o); return 0; }
static int run(const char* how){
  HMENU m=CreatePopupMenu(); for(int i=1;i<=5;i++){ wchar_t t[32]; swprintf(t,32,L"Item number %d",i); AppendMenuW(m,MF_STRING,100+i,t);} 
  HMENU sub=CreatePopupMenu(); for(int i=1;i<=3;i++){ wchar_t t[32]; swprintf(t,32,L"Sub %d",i); AppendMenuW(sub,MF_STRING,200+i,t);} AppendMenuW(m,MF_POPUP,(UINT_PTR)sub,L"More");
  Args a{m,300,200}; DWORD tid; g_done=false; HANDLE t=CreateThread(0,0,MenuThread,&a,0,&tid); HWND mw=0; for(int i=0;i<100&&!mw;i++){Sleep(10); mw=FindMenuWnd(tid);} 
  POINT real; GetCursorPos(&real); RECT wr{}; if(mw)GetWindowRect(mw,&wr);
  printf("[%s] menu window=%p rect=(%ld,%ld,%ld,%ld) real cursor=(%ld,%ld)\n",how,mw,wr.left,wr.top,wr.right,wr.bottom,real.x,real.y);
  RECT ir{}; GetMenuItemRect(NULL,m,2,&ir); POINT c{(ir.left+ir.right)/2,(ir.top+ir.bottom)/2}; printf("   item 3 centre=(%ld,%ld) MenuItemFromPoint=%d\n",c.x,c.y,MenuItemFromPoint(NULL,m,c));
  Sleep(150);
  if(!strcmp(how,"screen-lparam")||!strcmp(how,"client-lparam")){ POINT q=c; if(!strcmp(how,"client-lparam"))ScreenToClient(mw,&q); LPARAM l=MAKELPARAM(q.x,q.y);
    PostMessageW(mw,WM_MOUSEMOVE,0,l); Sleep(60); PostMessageW(mw,WM_LBUTTONDOWN,MK_LBUTTON,l); Sleep(60); PostMessageW(mw,WM_LBUTTONUP,0,l); }
  else if(!strcmp(how,"mn-messages")){ SendMessageTimeoutW(mw,0x1E5,2,0,SMTO_ABORTIFHUNG,500,0); Sleep(40); PostMessageW(mw,0x1ED,2,0); Sleep(60); PostMessageW(mw,0x1EF,2,0);} 
  else if(!strcmp(how,"keys")){ for(int i=0;i<3;i++){PostMessageW(mw,WM_KEYDOWN,VK_DOWN,0);Sleep(30);} PostMessageW(mw,WM_KEYDOWN,VK_RETURN,0);} 
  for(int i=0;i<100&&!g_done;i++)Sleep(10);
  if(!g_done){ printf("   no reaction, cancel\n"); PostMessageW(mw,WM_KEYDOWN,VK_ESCAPE,0); for(int i=0;i<100&&!g_done;i++)Sleep(10); if(!g_done){ DWORD_PTR r; SendMessageTimeoutW(mw,0x1E6,0,0,SMTO_ABORTIFHUNG,500,&r); } }
  WaitForSingleObject(t,2000); CloseHandle(t); int r=g_result; DestroyMenu(m); printf("   => %s\n",r==103?"PICKED THE RIGHT ITEM":"not picked"); return r; }
int wmain(int c, wchar_t**v){
  setvbuf(stdout,0,_IONBF,0);
  if(c<2){ HDESK d=CreateDesktopW(L"HandsTest",0,0,0,GENERIC_ALL,0); if(!d){printf("CreateDesktop failed %lu\n",GetLastError());return 1;} wchar_t self[MAX_PATH]; GetModuleFileNameW(0,self,MAX_PATH); std::wstring cmd=L"\""+std::wstring(self)+L"\" child"; STARTUPINFOW si{sizeof si}; si.lpDesktop=(LPWSTR)L"winsta0\\HandsTest"; si.dwFlags=STARTF_USESTDHANDLES; si.hStdOutput=GetStdHandle(STD_OUTPUT_HANDLE); si.hStdError=si.hStdOutput; PROCESS_INFORMATION pi; if(!CreateProcessW(0,cmd.data(),0,0,TRUE,0,0,0,&si,&pi)){printf("CreateProcess %lu\n",GetLastError());return 1;} if(WaitForSingleObject(pi.hProcess,30000)==WAIT_TIMEOUT){printf("timeout, killing my child\n");TerminateProcess(pi.hProcess,9);} CloseDesktop(d); return 0; }
  SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
  WNDCLASSW wc{}; wc.lpfnWndProc=WP; wc.lpszClassName=L"HWOwner"; wc.hInstance=GetModuleHandleW(0); RegisterClassW(&wc);
  wchar_t dn[64]; GetUserObjectInformationW(GetThreadDesktop(GetCurrentThreadId()),UOI_NAME,dn,sizeof dn,0); printf("my desktop: %ls\n",dn);
  run("screen-lparam"); run("client-lparam"); run("mn-messages"); run("keys"); return 0; }
