// My own test program. It loads the layer by itself; no other program is touched.
#include <windows.h>
#include <windowsx.h>
#include <shlobj.h>
#include <stdio.h>
#pragma comment(lib,"user32.lib")
#pragma comment(lib,"gdi32.lib")
#pragma comment(lib,"ole32.lib")
#pragma comment(lib,"shell32.lib")
#pragma comment(linker,"\"/manifestdependency:type='win32' name='Microsoft.Windows.Common-Controls' version='6.0.0.0' processorArchitecture='*' publicKeyToken='6595b64144ccf1df' language='*'\"")
static HWND g_e1,g_e2,g_btn,g_list,g_dlgb; static int g_sc=0; static IExplorerBrowser* g_eb=0;
static void P(const char*f,...){ va_list a; va_start(a,f); vprintf(f,a); va_end(a); printf("\n"); fflush(stdout); }
static INT_PTR CALLBACK DP(HWND w,UINT m,WPARAM a,LPARAM){ if(m==WM_COMMAND&&(LOWORD(a)==IDOK||LOWORD(a)==IDCANCEL)){ P("dialog closed %d",LOWORD(a)); EndDialog(w,LOWORD(a)); return 1; } return m==WM_INITDIALOG; }
static LRESULT CALLBACK WP(HWND w,UINT m,WPARAM a,LPARAM b){ switch(m){
  case WM_COMMAND: if(LOWORD(a)==100&&HIWORD(a)==BN_CLICKED)P("button"); else if(LOWORD(a)==101&&HIWORD(a)==BN_CLICKED){ P("dialog open"); struct{ DLGTEMPLATE t; WORD z[3]; }d{}; d.t.style=WS_POPUP|WS_CAPTION|WS_SYSMENU|WS_VISIBLE|DS_CENTER; d.t.cx=160; d.t.cy=60; DialogBoxIndirectW(GetModuleHandleW(0),&d.t,w,DP); } else if(LOWORD(a)>=200)P("menu %d",LOWORD(a)); return 0;
  case WM_CONTEXTMENU: { if((HWND)a!=w)break; HMENU h=CreatePopupMenu(); AppendMenuW(h,0,301,L"First"); AppendMenuW(h,0,302,L"Second"); AppendMenuW(h,0,303,L"Third"); int r=TrackPopupMenu(h,TPM_RETURNCMD,GET_X_LPARAM(b),GET_Y_LPARAM(b),0,w,0); P("context %d",r); DestroyMenu(h); return 0; }
  case WM_VSCROLL: { SCROLLINFO s{sizeof s,SIF_ALL}; GetScrollInfo(w,SB_VERT,&s); switch(LOWORD(a)){case SB_LINEDOWN:s.nPos++;break;case SB_LINEUP:s.nPos--;break;case SB_PAGEDOWN:s.nPos+=10;break;case SB_PAGEUP:s.nPos-=10;break;case SB_THUMBTRACK:case SB_THUMBPOSITION:s.nPos=HIWORD(a);break;case SB_ENDSCROLL:P("scroll at %d",s.nPos);return 0;} s.fMask=SIF_POS; SetScrollInfo(w,SB_VERT,&s,TRUE); return 0; }
  case WM_CLOSE: P("closed"); DestroyWindow(w); return 0; case WM_DESTROY: PostQuitMessage(0); return 0; } return DefWindowProcW(w,m,a,b); }
int wmain(int c,wchar_t**v){ setvbuf(stdout,0,_IONBF,0); SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2); OleInitialize(0); if(!LoadLibraryW(L"hands64.dll")){ P("no layer %lu",GetLastError()); return 1; }
  WNDCLASSW k{}; k.lpfnWndProc=WP; k.hInstance=GetModuleHandleW(0); k.lpszClassName=L"HandsHost"; k.hbrBackground=(HBRUSH)(COLOR_WINDOW+1); k.hCursor=LoadCursorW(0,IDC_ARROW); RegisterClassW(&k); HMENU bar=CreateMenu(),f=CreatePopupMenu(),e=CreatePopupMenu(); AppendMenuW(f,0,201,L"&New"); AppendMenuW(f,0,202,L"&Open"); AppendMenuW(e,0,211,L"&Copy"); AppendMenuW(e,0,212,L"&Paste"); AppendMenuW(bar,MF_POPUP,(UINT_PTR)f,L"&File"); AppendMenuW(bar,MF_POPUP,(UINT_PTR)e,L"&Edit");
  HWND w=CreateWindowExW(0,L"HandsHost",L"Hands test window",WS_OVERLAPPEDWINDOW|WS_VSCROLL|WS_CLIPCHILDREN,1000,80,860,860,0,bar,k.hInstance,0); auto mk=[&](const wchar_t*cl,const wchar_t*t,DWORD s,int x,int y,int cx,int cy,int id){ HWND h=CreateWindowExW(0,cl,t,WS_CHILD|WS_VISIBLE|s,x,y,cx,cy,w,(HMENU)(INT_PTR)id,k.hInstance,0); SendMessageW(h,WM_SETFONT,(WPARAM)GetStockObject(DEFAULT_GUI_FONT),0); return h; };
  g_e1=mk(L"EDIT",L"",WS_BORDER|WS_TABSTOP,20,20,360,28,1); g_e2=mk(L"EDIT",L"",WS_BORDER|WS_TABSTOP,20,60,360,28,2); g_btn=mk(L"BUTTON",L"Button",WS_TABSTOP,400,20,120,30,100); g_dlgb=mk(L"BUTTON",L"Dialog",WS_TABSTOP,400,60,120,30,101); g_list=mk(L"LISTBOX",L"",WS_BORDER|WS_VSCROLL,540,20,200,90,103); for(int i=0;i<30;i++){ wchar_t s[20]; swprintf(s,20,L"row %d",i); SendMessageW(g_list,LB_ADDSTRING,0,(LPARAM)s); }
  SCROLLINFO s{sizeof s,SIF_ALL,0,100,10,0}; SetScrollInfo(w,SB_VERT,&s,FALSE);
  if(c>1){ RECT r{20,130,800,680}; FOLDERSETTINGS fs{FVM_ICON,0}; if(SUCCEEDED(CoCreateInstance(CLSID_ExplorerBrowser,0,CLSCTX_INPROC,IID_PPV_ARGS(&g_eb)))){ g_eb->Initialize(w,&r,&fs); PIDLIST_ABSOLUTE id; if(SUCCEEDED(SHParseDisplayName(v[1],0,&id,0,0)))g_eb->BrowseToIDList(id,SBSP_ABSOLUTE); } }
  SetWindowPos(w,HWND_TOPMOST,0,0,0,0,SWP_NOMOVE|SWP_NOSIZE|SWP_NOACTIVATE); ShowWindow(w,SW_SHOWNOACTIVATE); P("hwnd %llu",(unsigned long long)w); MSG m; while(GetMessageW(&m,0,0,0)){ if(m.message==WM_KEYDOWN&&m.wParam=='S'&&GetKeyState(VK_CONTROL)<0)P("Ctrl+S"); if(m.message==WM_KEYDOWN&&g_eb){ IInputObject*io; if(SUCCEEDED(g_eb->QueryInterface(IID_PPV_ARGS(&io)))){ HRESULT hr=io->HasFocusIO()==S_OK?io->TranslateAcceleratorIO(&m):S_FALSE; if(m.wParam==VK_F2)P("F2 to explorer focus=%d hr=%lx",io->HasFocusIO()==S_OK,hr); io->Release(); if(hr==S_OK)continue; } } if(!IsDialogMessageW(w,&m)){ TranslateMessage(&m); DispatchMessageW(&m); } } if(g_eb)g_eb->Destroy(); return 0; }
