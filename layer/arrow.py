"""The agent's cursor drawn over the screen: the owner's own cursor design in the agent's colour. Clicks fall through it."""
import threading, time, ctypes as C, ctypes.wintypes as W
from PIL import Image, ImageDraw, ImageFont
import cursors as K
from cursors import u,sig,P
SZ=K.SIZE; OX,OY=36,36; WW,HH=OX+SZ+150,OY+SZ+34
sig(u.CreateWindowExW,W.HWND,W.DWORD,W.LPCWSTR,W.LPCWSTR,W.DWORD,*[C.c_int]*4,W.HWND,W.HMENU,W.HINSTANCE,P); sig(u.UpdateLayeredWindow,W.BOOL,W.HWND,W.HDC,P,P,W.HDC,P,W.COLORREF,P,W.DWORD); sig(u.WindowFromPoint,W.HWND,W.POINT)
SHAPES={u.LoadCursorW(None,v):n for n,v in K.IDS.items()}
class Arrow(threading.Thread):
    def __init__(s,name,color=None,slot=1):
        super().__init__(daemon=True); s.nm=name; s.c=color or K.COLORS[(slot-1)%len(K.COLORS)][1]; s.pos=(-900,-900); s.press=False; s.shape=0; s.pid=None; s.live=True; s.fresh=True; s.used=time.time(); s.ready=threading.Event(); s.start(); s.ready.wait(5)
    def run(s):
        art={n:K.load(n) for n in K.IDS}; art={n:(K.tint(i,s.c),h) for n,(i,h) in art.items()}; f=ImageFont.truetype('segoeuib.ttf',36); w=int(f.getlength(s.nm)); lab=Image.new('RGBA',(w+44,60)); d=ImageDraw.Draw(lab); d.rounded_rectangle((0,0,w+43,59),22,fill=s.c+(235,)); d.text((22,4),s.nm,font=f,fill=(20,20,20,255) if sum(s.c)>430 else (255,255,255,255)); lab=lab.resize((lab.width//3,20),Image.LANCZOS)
        h=u.CreateWindowExW(0x080800A8,'Static',None,0x80000000,0,0,WW,HH,None,None,None,None); dc,bm,bits,_=K.dib(WW,HH); m=W.MSG(); key=None; tb=t=0; hit=-9; was=False; vis=False; s.ready.set()
        while s.live:
            while u.PeekMessageW(C.byref(m),None,0,0,1): u.DispatchMessageW(C.byref(m))
            now=time.perf_counter(); p=s.pos
            if s.press and not was: hit=now
            was=s.press; age=(now-hit)/.32; ring=int(age*12) if age<1 else -1; k=(SHAPES.get(s.shape,'Arrow'),s.press,ring)
            if now-tb>.06: # only over the program the agent works in: never over the human's game
                tb=now; q=C.c_ulong(); z=u.WindowFromPoint(W.POINT(*p)); u.GetWindowThreadProcessId(W.HWND(z or 0),C.byref(q)); vis=(s.pid is None or q.value==s.pid) and time.time()-s.used<60
            if k!=key or t!=(p,vis):
                if k!=key:
                    im=Image.new('RGBA',(WW,HH)); c,hs=art[k[0]]
                    if ring>=0: v=Image.new('RGBA',(144,144)); rr=int((6+20*(1-(1-age)**2))*2); ImageDraw.Draw(v).ellipse((72-rr,72-rr,72+rr,72+rr),outline=s.c+(int(230*(1-age)),),width=5); im.alpha_composite(v.resize((72,72),Image.LANCZOS),(0,0))
                    if s.press: n=int(SZ*.88); c=c.resize((n,n),Image.LANCZOS); hs=(int(hs[0]*.88),int(hs[1]*.88))
                    im.alpha_composite(c,(OX-hs[0],OY-hs[1])); im.alpha_composite(lab,(OX+SZ//2+2,OY+SZ-10)); C.memmove(bits,im.convert('RGBa').tobytes('raw','BGRa'),WW*HH*4); key=k
                if t==0 or t[0]!=p: s.used=time.time()
                u.UpdateLayeredWindow(h,None,C.byref(W.POINT(p[0]-OX,p[1]-OY)),C.byref(W.SIZE(WW,HH)),dc,C.byref(W.POINT(0,0)),0,(C.c_ubyte*4)(0,0,255 if vis else 0,1),2); u.SetWindowPos(W.HWND(h),W.HWND(-1),0,0,0,0,0x10|0x3|0x40); t=(p,vis)
            time.sleep(.004)
        u.DestroyWindow(W.HWND(h))
