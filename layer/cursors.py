"""The owner's own Windows cursors, repainted in the agent's colour."""
import ctypes as C, ctypes.wintypes as W, os, winreg
from PIL import Image
u=C.WinDLL('user32',use_last_error=True); g=C.WinDLL('gdi32'); P=C.c_void_p
def sig(f,r,*a): f.restype=r; f.argtypes=a
sig(u.LoadImageW,W.HANDLE,W.HINSTANCE,W.LPCWSTR,W.UINT,C.c_int,C.c_int,W.UINT); sig(u.DrawIconEx,W.BOOL,W.HDC,C.c_int,C.c_int,W.HANDLE,C.c_int,C.c_int,W.UINT,W.HBRUSH,W.UINT)
sig(g.CreateCompatibleDC,W.HDC,W.HDC); sig(g.SelectObject,W.HGDIOBJ,W.HDC,W.HGDIOBJ); sig(g.DeleteObject,W.BOOL,W.HGDIOBJ); sig(g.DeleteDC,W.BOOL,W.HDC); sig(u.LoadCursorW,W.HANDLE,W.HINSTANCE,P)
class BI(C.Structure): _fields_=[('s',W.DWORD),('w',C.c_long),('h',C.c_long),('p',W.WORD),('b',W.WORD),('c',W.DWORD),('i',W.DWORD),('x',C.c_long),('y',C.c_long),('u',W.DWORD),('m',W.DWORD)]
sig(g.CreateDIBSection,W.HBITMAP,W.HDC,P,W.UINT,C.POINTER(P),W.HANDLE,W.DWORD)
class II(C.Structure): _fields_=[('icon',W.BOOL),('x',W.DWORD),('y',W.DWORD),('m',W.HBITMAP),('c',W.HBITMAP)]
sig(u.GetIconInfo,W.BOOL,W.HANDLE,C.POINTER(II))
IDS={'Arrow':32512,'IBeam':32513,'Wait':32514,'Crosshair':32515,'SizeNWSE':32642,'SizeNESW':32643,'SizeWE':32644,'SizeNS':32645,'SizeAll':32646,'No':32648,'Hand':32649,'AppStarting':32650}
def dib(w,h):
    dc=g.CreateCompatibleDC(None); bits=P(); bm=g.CreateDIBSection(dc,C.byref(BI(40,w,-h,1,32,0,0,0,0,0,0)),0,C.byref(bits),None,0); old=g.SelectObject(dc,bm); return dc,bm,bits,old
def regval(n,path=r'Control Panel\Cursors'):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,path) as k: return winreg.QueryValueEx(k,n)[0]
    except OSError: return None
SIZE=int(regval('CursorBaseSize') or 32)
def load(name,size=SIZE):
    f=os.path.expandvars(regval(name) or ''); h=u.LoadImageW(None,f,2,size,size,0x10) if f and os.path.exists(f) else None
    h=h or u.LoadCursorW(None,IDS[name]); i=II(); u.GetIconInfo(h,C.byref(i)); [g.DeleteObject(b) for b in (i.m,i.c) if b]
    dc,bm,bits,old=dib(size,size); u.DrawIconEx(dc,0,0,h,size,size,0,None,3); raw=C.string_at(bits,size*size*4); g.SelectObject(dc,old); g.DeleteObject(bm); g.DeleteDC(dc)
    im=Image.frombytes('RGBA',(size,size),raw,'raw','BGRa'); 
    if not im.getextrema()[3][1]: im=Image.frombytes('RGBA',(size,size),raw,'raw','BGRA'); im.putdata([(r,gg,b,255 if r+gg+b else 0) for r,gg,b,a in im.get_flattened_data()])
    return im,(i.x,i.y)
def tint(im,color):
    out=[]
    for r,gg,b,a in im.get_flattened_data():
        l=(r*.3+gg*.59+b*.11)/255; out.append(tuple(int(c*l+255*max(0,l-1)) for c in color)+(a,))
    q=Image.new('RGBA',im.size); q.putdata(out); return q
COLORS=[('оранжевый',(255,122,0)),('голубой',(0,170,255)),('зелёный',(40,205,90)),('розовый',(255,70,160)),('фиолетовый',(150,95,255)),('жёлтый',(255,205,0)),('красный',(245,60,60)),('бирюзовый',(0,205,190))]
if __name__=='__main__':
    o=Image.new('RGBA',(12*70,9*70),(70,70,70,255))
    for i,n in enumerate(IDS):
        im,h=load(n); print(n,h,im.getextrema()); o.alpha_composite(im.resize((64,64),Image.NEAREST),(i*70,0))
        for j,(cn,c) in enumerate(COLORS): o.alpha_composite(tint(im,c).resize((64,64),Image.NEAREST),(i*70,(j+1)*70))
    o.save('cur.png')
