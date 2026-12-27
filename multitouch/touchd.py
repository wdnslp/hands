from mch import *; from touch import *
import re,http.server,socketserver
w=int(open('win.txt').read()); hand=Hand(); print(hand('use_window',window=w,my_name='пульт'),flush=True)
F=Fingers(w); IDS={}; col=threading.Lock(); cur=[None]; lookmx=threading.Lock(); EV=[]
X=[802,826,850,874,898,922,946,970,994,1018]
PAL={n:(X[i],92) for i,n in enumerate('black gray darkred red orange yellow green blue indigo purple'.split())}|{n:(X[i],116) for i,n in enumerate('white lightgray brown pink gold cream lime lightblue steelblue lavender'.split())}
def scr(p): r=F.org(); return (r.left+7+p[0],r.top+p[1])
def fid(a): return IDS.setdefault(a,len(IDS))
def draw(a,color,pts,speed):
    f=fid(a); pts=[tuple(map(float,p)) for p in pts]
    if len(pts)==1: pts=[pts[0],(pts[0][0]+1,pts[0][1]+1)]
    for x,y in pts:
        if not(170<=x<=1316 and 184<=y<=826): raise RuntimeError(f'point {x},{y} is outside the canvas (x 170..1316, y 184..826)')
    if color not in PAL: raise RuntimeError('colours: '+' '.join(PAL))
    out=[]; 
    def run():
        try: out.append(F.stroke(f,[scr(p) for p in pts],speed))
        except Exception as e: out.append(e)
    with col:
        if cur[0]!=color: F.stroke(f,[scr(PAL[color])]*4,500); time.sleep(.12); cur[0]=color
        t=threading.Thread(target=run); t.start(); time.sleep(.06)
    t.join()
    if isinstance(out[0],Exception): raise out[0]
    EV.append((a,color,*out[0]))
class R(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def do_POST(s):
        q=json.loads(s.rfile.read(int(s.headers['Content-Length'])))
        try:
            if q['do']=='draw':
                t=time.time()
                for i,k in enumerate(q['strokes']):
                    try: draw(q['agent'],k['color'],k['points'],k.get('speed',500))
                    except Exception as e: raise RuntimeError(f'stroke {i}: {e}; the ones before it are drawn')
                r=f"ok, {len(q['strokes'])} strokes in {time.time()-t:.1f} s"
            elif q['do']=='look':
                with lookmx: r=hand('look',png=q['png'])
            elif q['do']=='stats': json.dump(dict(ev=EV,frames=F.log),open('stats.json','w')); r=f'max fingers {F.maxdown}'
        except Exception as e: r='ERROR '+str(e)
        b=r.encode(); s.send_response(200); s.end_headers(); s.wfile.write(b)
class T(socketserver.ThreadingMixIn,http.server.HTTPServer): daemon_threads=True
hand('press_keys',keys=' '.join(['ctrl+z']*16)); F.stroke(0,[scr((33,486)),scr((33,480)),scr((33,474))],60); time.sleep(.4)
print('ready',flush=True); T(('127.0.0.1',47811),R).serve_forever()
