"""hands, film A: "swarm of light". Blender 5.2, Cycles. Frames 0..N-1 at 30 fps, frame N is frame 0 again.
python U:/many-hands-studio/render.py U:/many-hands-studio/anim_a/scene.py OUT_DIR [first last [step]] [--spp N] [--scale PCT] [--frames 12,40,96]
Everything that moves is a pure function of the frame number (numpy only), so previs.py can draw the same film without Blender."""
import math, os, sys
import numpy as np
try: import bpy
except ImportError: bpy = None

HERE = os.path.dirname(os.path.abspath(__file__))
N = 330
CLICK, LAUNCH, SYNC, FLASH = 30, 46, 210, 300          # the white click, agents leave, all click together, all light is back
W_SIZE, A_SIZE = 1.5, 1.2                               # pointer heights
NEAR = (.88, 1., 1.06, 1., .88)                         # working size of the five, evens out the distance

# ---------------------------------------------------------------- small maths
def V(*a): return np.array(a, float)
def cl(x, a=0., b=1.): return np.clip(x, a, b)
def sm(a, b, x): t = np.clip((np.asarray(x, float) - a)/(b - a), 0, 1); return t*t*t*(t*(6*t - 15) + 10)
def mix(a, b, k): return a + (b - a)*k
def unit(v): v = np.asarray(v, float); return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def lin(c): c = np.asarray(c, float)/255; return np.where(c <= .04045, c/12.92, ((c + .055)/1.055)**2.4)
def rot(axis, a):
    c, s = math.cos(a), math.sin(a)
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])
def since(f, t): return (f - t) % N                      # frames since an event, around the loop
def rng(*seed): return np.random.default_rng(list(seed))

def loop_spline(ts, ps, period=N):
    """C2 periodic cubic spline through ps at times ts"""
    t = np.array(ts, float); p = np.array(ps, float); n = len(t); h = np.roll(t, -1) - t; h[-1] += period
    A = np.zeros((n, n)); b = np.zeros_like(p)
    for i in range(n):
        j, k = (i - 1) % n, (i + 1) % n; A[i, j] += h[j]; A[i, i] += 2*(h[j] + h[i]); A[i, k] += h[i]
        b[i] = 6*((p[k] - p[i])/h[i] - (p[i] - p[j])/h[j])
    M = np.linalg.solve(A, b)
    def at(x):
        x = (np.atleast_1d(np.asarray(x, float)) - t[0]) % period + t[0]; i = np.clip(np.searchsorted(t, x, 'right') - 1, 0, n - 1); k = (i + 1) % n
        u = (x - t[i])[:, None]; H = h[i][:, None]
        r = M[i]*(H - u)**3/(6*H) + M[k]*u**3/(6*H) + (p[i]/H - M[i]*H/6)*(H - u) + (p[k]/H - M[k]*H/6)*u
        return r
    return at

# ---------------------------------------------------------------- the plain arrow, tip at 0,0, height about 1
def round_poly(pts, r, n=7):
    out = []; k = len(pts); r = r if hasattr(r, '__len__') else [r]*k
    for i in range(k):
        a, b, c = (V(*pts[(i + j) % k]) for j in (-1, 0, 1)); u, v = unit(a - b), unit(c - b)
        ang = math.acos(float(cl(u @ v, -1, 1))); d = min(r[i]/math.tan(ang/2), np.linalg.norm(a - b)*.45, np.linalg.norm(c - b)*.45); p, q = b + u*d, b + v*d
        for j in range(n + 1): t = j/n; out.append((1 - t)**2*p + 2*t*(1 - t)*b + t*t*q)
    return np.array(out)
def rrect(w, h, r, n=7): return round_poly([(w/2, h/2), (-w/2, h/2), (-w/2, -h/2), (w/2, -h/2)], r, n)
ARROW = round_poly([(0, 0), (.665, -.655), (.365, -.655), (.485, -.93), (.335, -.995), (.215, -.70), (0, -.90)], [.035, .035, .015, .04, .04, .015, .035])
BODY = V(.25, 0, -.52)                                    # middle of the arrow seen from its tip

# ---------------------------------------------------------------- the cast
COL = [(255, 122, 0), (0, 150, 255), (40, 225, 90), (255, 50, 150), (145, 85, 255)]
LIN = [lin(c) for c in COL]; WHITE = V(1, 1, 1)*.95
LABEL = [('subagent 1', 'modeling in Blender'), ('subagent 2', 'retouching in Photoshop'), ('subagent 3', 'fixing totals in Excel'), ('subagent 4', 'testing your app'), ('subagent 5', 'routing a PCB'), ('you', 'your mouse stays yours')]
# stations: a crown around the human's arrow, given by their place in the picture seen from EYE: across, down, distance, size
EYE = V(0, -12.6, 2.05)
SPOT = [(-.380, .606, 11.4, .84), (-.205, .300, 14.2, 1.0), (.0, .280, 16.6, 1.08), (.188, .300, 14.2, 1.0), (.366, .606, 11.4, .84)]
PLACE = [(EYE[0] + sx*d*36/35, EYE[1] + d, EYE[2] + (.47 - sy)*.5625*d*36/35, k) for sx, sy, d, k in SPOT]
YAW = [-math.atan2(x, y + 14)*.8 for x, y, _, _ in PLACE]
CLICKS = [[90, 136, 176], [98, 143, 187], [105, 150, 172], [113, 158, 194], [120, 165, 183]]
AIM = [[(.62, .02), (.30, .46), (.66, .22)], [(.92, -.42), (.10, -.08), (.52, .36)], [(.95, -.60), (.45, -.18), (.95, .42)], [(.50, .02), (.30, -.60), (.26, .02)], [(.42, .10), (.70, .34), (.56, .02)]]
SYNC_AIM = [(.60, .10), (.60, -.10), (.75, -.05), (.50, -.05), (.58, .16)]
HOME = V(-.38, 0, 1.66)                                   # tip of the white arrow at rest

def st_mat(i): return rot('z', YAW[i])
def st_world(i, p):                                       # local x right, y away from the viewer, z up
    x, y, z, k = PLACE[i]; return (np.asarray(p, float)*k) @ st_mat(i).T + V(x, y, z)

# ---------------------------------------------------------------- camera: one move, closed on itself
CAM = [  # frame, eye, target, roll in degrees, lens
    (0,   (1.25, -6.0, .74), (.05, 0, .78), 0, 35),
    (28,  (.95, -5.2, .64), (.02, 0, .86), 0, 35),
    (46,  (1.55, -8.0, .98), (.0, 0, 1.58), -1.6, 32),
    (66,  (-1.1, -10.9, 1.55), (-.05, .3, 1.75), 2.6, 31),
    (84,  (-2.5, -12.4, 2.0), (-.10, .4, 2.0), 1.6, 34),
    (108, (-2.1, -13.3, 1.95), (-.14, .5, 2.05), 0, 35),
    (150, (-.4, -13.5, 1.85), (.0, .5, 2.05), 0, 35),
    (200, (2.1, -13.3, 2.25), (.10, .5, 2.10), 0, 35),
    (230, (1.9, -14.4, 4.3), (.1, 5.0, 1.5), -1.5, 32),
    (256, (.4, -15.4, 5.7), (.0, 8.0, 1.2), -.5, 30),
    (282, (-.3, -10.6, 2.9), (.0, 1.5, 1.2), 3.2, 27),
    (304, (1.2, -6.7, .98), (.05, 0, .84), .0, 34)]
_cam = loop_spline([c[0] for c in CAM], [c[1] + c[2] + (c[3], c[4]) for c in CAM])
def lens(f): return float(_cam(f)[0][7])
def camera(f):
    r = _cam(f)[0]; k = V(0, 0, 0)
    for t0, amp in ((CLICK, .045), (SYNC, .035), (FLASH, .055)):
        a = since(f, t0)
        if a < 24: k = k + amp*math.exp(-a/4.5)*V(math.sin(2.1*a), 0, math.sin(2.6*a + .6))
    return r[:3] + k, r[3:6] + .35*k
def screen(p, f):                                           # where a point is in the picture, 0..1 from the lower left
    c, R = cam_frame(f); q = (np.asarray(p, float) - c) @ R; k = lens(f)/36/max(-q[2], .05); return .5 + q[0]*k, .5 + q[1]*k*16/9
def cam_frame(f):
    c, t = camera(f); z = unit(c - t); x = unit(np.cross(V(0, 0, 1), z)); return c, np.stack([x, np.cross(z, x), z], 1) @ rot('z', math.radians(float(_cam(f)[0][6])))

# ---------------------------------------------------------------- paths
def press(t, up=5., down=7.):
    """0 hovering, 1 pressed; a small pull back before the hit"""
    t = np.asarray(t, float); a = np.where((t > -up) & (t <= 0), cl((t + up)/up)**2.2, 0); b = np.where(t > 0, np.exp(-np.maximum(t, 0)/down*2.2)*np.cos(t*.33), 0)
    pull = np.where((t > -up - 7) & (t <= -up), np.sin(np.pi*(t + up + 7)/7)**2, 0); return a + b - .28*pull
CROWN_A = [math.radians(a) for a in (178, 135, 93, 48, -2)]
def crown(i): a = CROWN_A[i]; return HOME + BODY*W_SIZE + V(2.18*math.cos(a), .45, 1.70*math.sin(a) + .30) - BODY*A_SIZE
def bez(P, u): u = np.asarray(u, float)[..., None]; return (1 - u)**3*P[0] + 3*u*(1 - u)**2*P[1] + 3*u*u*(1 - u)*P[2] + u**3*P[3]
def aim(i, j, d):                                          # tip in front of target j of station i, d away from it
    a = SYNC_AIM[i] if j == 3 else AIM[i][j]; return st_world(i, (a[0], -d/PLACE[i][3], a[1]))
HOVER = .62
def center(): return HOME + BODY*W_SIZE
def soft_floor(z, lo, k=.35): return lo + k*np.log1p(np.exp((z - lo)/k))      # never dips into the water
TURNS = (1, 1, 1, 2, 2); TILT = ((.42, 2.6), (.40, .4), (.34, 1.5), (.46, -.6), (.36, 3.6))
def orbit(i, u):
    """u 0..1: around the white arrow on a tilted ring, wider and wider, then out to the station"""
    u = np.asarray(u, float); c = center(); a, b = crown(i) - c, aim(i, 0, HOVER) - c; r0, r1 = math.hypot(a[0], a[1]), math.hypot(b[0], b[1])
    t0 = math.atan2(a[1] + 1.0, a[0]); t1 = math.atan2(b[1], b[0]); turn = (t1 - t0) % (2*math.pi) + 2*math.pi*(TURNS[i] - 1); turn += 2*math.pi*(turn < 3.6)
    th = t0 + turn*(1 - (1 - u)**1.55); wide = np.sin(np.pi*cl(u*1.25))**.8; r = mix(r0, r1, sm(.25, 1.0, u)) + .75*wide*(1 - u**3); A, ph = TILT[i]
    z = mix(a[2], .55, sm(0, .3, u)); z = mix(z, b[2], sm(.45, 1, u)) + A*r*np.sin(th - ph)*sm(.02, .25, u)*(1 - sm(.62, .98, u))
    p = np.stack([c[0] + r*np.cos(th), c[1] + r*np.sin(th), soft_floor(c[2] + z, 1.02)], -1); k = sm(0, .12, u)[..., None]; return mix(crown(i), p, k)
def fly_u(i, f):
    t0, t1 = LAUNCH + 1.0*i, CLICKS[i][0] - 7; s = cl((np.asarray(f, float) - t0)/(t1 - t0)); return s**1.7/(s**1.7 + 1.0*(1 - s)**1.9 + 1e-9)
def gather(p0, f, s, e, turn=1.5, lift=1.6, pw=2.2):
    """spiral home: from p0 at frame s into the white arrow at frame e"""
    c = center(); d = p0 - c; r = math.hypot(d[0], d[1]); a = math.atan2(d[1], d[0]); u = cl((np.asarray(f, float) - s)/(e - s))**pw
    R, A = r*(1 - u), a + turn*u**1.3; return np.stack([c[0] + R*np.cos(A), c[1] + R*np.sin(A), c[2] + d[2]*(1 - u) + lift*np.sin(np.pi*u)*(1 - u*.5)], -1)
G0, G1 = [262, 264, 266, 268, 270], [290, 292, 294, 296, 298]

def tip(i, f):
    """tip of agent i at frames f (0..N), shape (n, 3)"""
    f = np.atleast_1d(np.asarray(f, float)); out = np.empty((len(f), 3)); h = V(.05*math.sin(i*2.1), 0, 1)
    k = sm(CLICK, CLICK + 13, f)[:, None]; pop = 1 + .22*np.sin(np.pi*cl((f - CLICK)/13))[:, None]
    a = mix(HOME + BODY*(W_SIZE - A_SIZE), crown(i), k*pop); a[:, 2] += .05*np.sin((f - CLICK)*.16 + i)*k[:, 0]
    pull = np.sin(np.pi*cl((f - LAUNCH + 9)/12))[:, None]; a += (center() - crown(i))*.10*pull
    u = fly_u(i, f); b = orbit(i, u); fl = f >= LAUNCH + 1.0*i
    b = np.where(fl[:, None], b, a); T = CLICKS[i] + [SYNC]
    w = np.repeat(aim(i, 0, HOVER)[None], len(f), 0)
    for j in range(1, 4):
        t0 = T[j - 1] + 7; t1 = max(t0 + 8, T[j] - 9); m = sm(t0, t1, f)[:, None]; w = mix(w, aim(i, j, HOVER)[None], m) + V(0, 0, .22)*np.sin(np.pi*m)
    nrm = st_mat(i) @ V(0, -1, 0); d = sum(press(f - t) for t in T)[:, None]; w = w - nrm*(HOVER - .03)*d
    w[:, 2] += .035*np.sin(f*.13 + i*1.7)*(1 - np.abs(d[:, 0]).clip(0, 1))
    out = np.where((f >= CLICKS[i][0] - 7)[:, None], w, b)
    return np.where((f >= G0[i])[:, None], gather(w[-1] if len(f) == 1 else tip(i, [G0[i] - 1e-6])[0], f, G0[i], G1[i], 2.2, 2.4), out) if (f >= G0[i]).any() else out
def tip_you(f):
    f = np.atleast_1d(np.asarray(f, float)) % N; w = 2*np.pi*f/N; busy = sm(60, 110, f)*(1 - sm(225, 280, f))
    d = (press(f - CLICK, 6, 9) + .85*press(f - SYNC, 6, 9))[:, None]; p = HOME + np.stack([.16*np.sin(3*w)*busy, 0*f, .045*np.sin(5*w + .6) + .07*np.sin(2*w)*busy], 1)
    return p + V(.05, .55, -.10)*d
def turn_you(f): return .34 + .20*math.sin(2*math.pi*(f - 40)/N) + .10*math.sin(4*math.pi*f/N)
def you_scale(f): return 1 + .10*np.exp(-since(f, FLASH)/5)*np.cos(since(f, FLASH)*.5) - .07*float(cl(press(f - CLICK) + press(f - SYNC)))

def sizes(i, f):
    s = sm(CLICK - .5, CLICK + 7, f)*(1 - sm(G1[i] - 5, G1[i], f)); return float(A_SIZE*s*mix(1., NEAR[i], float(sm(LAUNCH + 10, CLICKS[i][0] - 7, f)*(1 - sm(G0[i], G0[i] + 16, f)))))

def pose(p, v, f, face=.75, lean=1., nod=0., turn=0.):
    """rotation of an arrow at p with velocity v: it faces the camera, leans into its flight and nods when it presses"""
    c, R = cam_frame(f); d = c - p; yaw = math.atan2(d[0], -d[1])*face + turn; vx, vz = float(v @ R[:, 0]), float(v @ R[:, 1])
    M = rot('z', yaw) @ rot('y', cl(vx*lean*.55, -.38, .38)) @ rot('z', cl(-vx*lean*.9, -.6, .6)) @ rot('x', cl(vz*.5, -.35, .35) + nod)
    return M @ rot('x', math.pi/2)

# ---------------------------------------------------------------- lines of light: everything thin is one list of polylines
class Lines:
    def __init__(s): s.P, s.R, s.C, s.n = [], [], [], []
    def add(s, p, r, c):
        p = np.asarray(p, float); n = len(p)
        if n < 2: return
        r = np.broadcast_to(np.asarray(r, float), (n,)); c = np.asarray(c, float); c = np.broadcast_to(c, (n, 3)); s.P.append(p); s.R.append(r); s.C.append(c); s.n.append(n)
    def fade(s, eye, near=1.5, far=4.6):
        for k, p in enumerate(s.P): s.C[k] = s.C[k]*sm(near, far, np.linalg.norm(p - eye, axis=1))[:, None]
    def get(s): return (np.concatenate(s.P), np.concatenate(s.R), np.concatenate(s.C), np.array(s.n)) if s.n else (np.zeros((2, 3)), np.zeros(2), np.zeros((2, 3)), np.array([2]))

def dense(p, step=.06, closed=False):
    """resample a polyline evenly"""
    p = np.asarray(p, float); p = np.vstack([p, p[:1]]) if closed else p; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    n = max(2, int(d[-1]/step) + 1); x = np.linspace(0, d[-1], n); return np.stack([np.interp(x, d, p[:, k]) for k in range(p.shape[1])], 1)
def draw_on(L, p, c, f, t0, dur, r=.022, on=1.6, hot=9., ghost=0.):
    """a stroke that is written by light from its first point to its last between t0 and t0 + dur"""
    s = np.linspace(0, 1, len(p)); a = f - t0 - s*dur; lit = a >= 0; g = np.where(lit, on + hot*np.exp(-np.maximum(a, 0)/4.5), ghost)
    if lit.all() or ghost: k = slice(None)
    else:
        m = int(lit.sum())
        if m < 2: return
        k = slice(0, m)
    w = np.exp(-np.maximum(a, 0)/6)*.0; col = c[None]*g[:, None] + np.where(lit, .28*hot*np.exp(-np.maximum(a, 0)/3), 0)[:, None]
    L.add(p[k], (r*(1 + w))[k], col[k])

# ---------------------------------------------------------------- pictures of the five tasks, local coordinates, about 2 x 1.7
def cube_lines():
    out = []; m = 4; g = np.linspace(-1, 1, 13)
    for ax in range(3):
        for sgn in (-1, 1):
            for k in range(m + 1):
                for flip in (0, 1):
                    q = np.zeros((13, 3)); q[:, ax] = sgn; q[:, (ax + 1 + flip) % 3] = g; q[:, (ax + 2 - flip) % 3] = -1 + 2*k/m; out.append((q, k in (0, m)))
    seen, res = set(), []
    for q, e in out:
        key = tuple(np.round(sorted([tuple(q[0]), tuple(q[-1])]), 3).ravel())
        if key not in seen: seen.add(key); res.append((q, e))
    return res
CUBE = cube_lines()
PCB = [[(.42, .34), (.62, .34), (.86, .58), (.86, .78)], [(.42, .17), (.80, .17), (1.05, .42)], [(.42, 0), (1.1, 0)], [(.42, -.17), (.70, -.17), (.95, -.42), (1.12, -.42)], [(.42, -.34), (.60, -.34), (.82, -.56), (.82, -.80)]]
PCB = PCB + [[(-x, y) for x, y in t] for t in PCB] + [[(-.2, .42), (-.2, .62), (-.42, .82)], [(.0, .42), (.0, .86)], [(.2, .42), (.2, .60), (.44, .84)], [(-.2, -.42), (-.2, -.60), (-.44, -.84)], [(.0, -.42), (.0, -.86)], [(.2, -.42), (.2, -.62), (.4, -.82)]]
BARS = [(.34, .55), (.62, .85), (.46, 1.05), (.80, 1.28), (.66, 1.62)]
def flat(p): p = np.asarray(p, float); return np.stack([p[:, 0], 0*p[:, 0], p[:, 1]], 1)
def ring(r, n=72): a = np.linspace(0, 2*np.pi, n); return np.stack([r*np.cos(a), 0*a, r*np.sin(a)], 1)

def box(L, put, p, c, f, t0, dur, r, on=1.6, d=.09, corners=()):
    """an outline with depth: front, a dimmer back, struts at the corners"""
    q = flat(dense(p, .05, True)); draw_on(L, put(q + V(0, -d, 0)), c, f, t0, dur, r, on); draw_on(L, put(q + V(0, d, 0)), c, f, t0 + 2, dur, r*.6, on*.38, 5.)
    for x, z in corners: draw_on(L, put(V(x, 0, z) + np.linspace(-d, d, 4)[:, None]*V(0, 1, 0)), c, f, t0 + dur, 3, r*.6, on*.5, 5.)
def picture(L, i, f, dim):
    """the task of agent i: three clicks build it"""
    c = LIN[i]*dim; T = CLICKS[i]; k = PLACE[i][3]; put = lambda p: st_world(i, p); r = .018*k; pale = mix(c, WHITE*dim, .45)
    if f < T[0] or dim <= 0: return
    if i == 0:                                             # a cube, subdivided, inflated to a sphere
        t = f - T[2]; q = 0 if t < 0 else 1 - math.exp(-t/5)*math.cos(t*.42); R = rot('x', .42) @ rot('z', .62 + .021*(f - T[0]))
        for p, edge in CUBE:
            t0 = T[0] + 6*abs(p[0] @ V(.2, .3, .5)) if edge else T[1] + 5*(p[0] @ V(.3, .2, .4) + .9); m = p[6]/max(np.linalg.norm(p[6]), 1e-6) @ R.T; back = .35 + .65*float(sm(-.9, .7, -m[1]))
            b = mix(p*.60, unit(p)*.90, q); draw_on(L, put(b @ R.T), c, f, t0, 9, r if edge and q < .5 else r*.55, (1.6 if edge else .85)*back)
    elif i == 1:                                           # a picture: frame, mountains, sun, each at its own depth
        box(L, put, rrect(2.10, 1.55, .14), c, f, T[0], 13, r, 1.6, .11, [(x, z) for x in (-1.01, 1.01) for z in (-.735, .735)])
        draw_on(L, put(flat(dense([(-.90, -.56), (-.40, .14), (-.12, -.18), (.30, .32), (.90, -.56)], .05))), c, f, T[1], 11, r)
        draw_on(L, put(flat(dense([(-.30, -.10), (.02, .22), (.20, .08), (.58, .42), (.92, .08)], .05)) + V(0, .16, 0)), c, f, T[1] + 5, 9, r*.6, .5, 5.)
        draw_on(L, put(ring(.17) + V(-.58, .08, .40)), pale, f, T[2], 8, r)
        for a in range(8): d = V(math.cos(a*math.pi/4), 0, math.sin(a*math.pi/4)); draw_on(L, put(V(-.58, .08, .40) + np.linspace(.24, .32, 3)[:, None]*d), pale, f, T[2] + 5, 4, r*.8)
    elif i == 2:                                           # a sheet, its columns grow with every click
        box(L, put, rrect(2.30, 1.75, .08) + V(0, .02), c, f, T[0], 12, r*.8, 1.2, .07)
        for j in range(1, 5): x = -1.15 + .46*j; draw_on(L, put(V(x, .07, 0) + np.linspace(.89, -.85, 8)[:, None]*V(0, 0, 1)), c, f, T[0] + 5 + j, 8, r*.45, .34, 4.)
        for j in range(1, 4): z = -.85 + .435*j; draw_on(L, put(V(0, .07, z) + np.linspace(-1.15, 1.15, 8)[:, None]*V(1, 0, 0)), c, f, T[0] + 6 + j, 8, r*.45, .34, 4.)
        for j, (h1, h2) in enumerate(BARS):
            g = lambda t: 0 if t < 0 else 1 - math.exp(-t/4.5)*math.cos(t*.40)
            h = h1*g(f - T[1] - 1.5*j) + (h2 - h1)*g(f - T[2] - 1.5*j); x = -.92 + .46*j
            if h > .02:
                e = sum(math.exp(-(f - t - 1.5*j)/6) for t in T[1:] if f >= t + 1.5*j); z = np.linspace(-.80, -.80 + h, 14)
                for dx in (-.075, 0, .075): L.add(put(np.stack([0*z + x + dx, 0*z - .02, z], 1)), .040*k, c*(np.linspace(.12, .75, 14)**1.3*(1 + 1.6*e))[:, None])
                L.add(put([(x - .115, -.04, z[-1]), (x + .115, -.04, z[-1])]), .017*k, pale*(3.2 + 9*e))
    elif i == 3:                                           # a phone with a check mark
        box(L, put, rrect(1.06, 1.86, .20), c, f, T[0], 13, r, 1.6, .08, [(x, z) for x in (-.47, .47) for z in (-.87, .87)]); draw_on(L, put(flat(dense([(-.13, .76), (.13, .76)], .05)) + V(0, -.08, 0)), c, f, T[0] + 9, 4, r*.8)
        draw_on(L, put(flat(dense(rrect(.66, .20, .09), .04, True) + V(0, -.62)) + V(0, -.05, 0)), c, f, T[1], 9, r*.8)
        draw_on(L, put(ring(.31) + V(0, -.05, .14)), c, f, T[1] + 5, 10, r*.7, .9)
        draw_on(L, put(flat(dense([(-.15, .14), (-.04, .02), (.18, .28)], .02)) + V(0, -.06, 0)), pale, f, T[2], 8, r*1.7, 3.)
    else:                                                  # a chip and its traces
        box(L, put, rrect(.84, .84, .08), c, f, T[0], 10, r, 1.7, .10, [(x, z) for x in (-.39, .39) for z in (-.39, .39)]); draw_on(L, put(flat(dense(rrect(.52, .52, .05), .05, True)) + V(0, -.10, 0)), c, f, T[0] + 5, 8, r*.6, .6)
        for j, t in enumerate(PCB):
            t0 = T[0] + 6 + j*.7 if j < 5 else T[1] + (j - 5) if j < 10 else T[2] + (j - 10); p = dense(t, .04); draw_on(L, put(flat(p) + V(0, .06, 0)), c, f, t0, 9, r*.70, 1.2)
            if f > t0 + 9: a = f - t0 - 9; L.add(put(ring(.05, 18) + V(p[-1][0], .06, p[-1][1])), r*.75, pale*(1.7 + 8*math.exp(-a/5)))
            for ck in T[1:]:                               # signal runs outward after every click
                a = (f - ck - 12)/14
                if 0 < a < 1.2 and f > t0 + 9: u = np.linspace(0, 1, len(p)); g = 4*np.exp(-((u - a)/.10)**2); L.add(put(flat(p) + V(0, .05, 0)), r*.7, pale*g[:, None])

# ---------------------------------------------------------------- sparks, rings, trails
def sparks(L, p, c, f, t0, n, v, seed, life=26, r=.0036, dirn=(0, -1, .35), cone=1., grav=.010, hot=16.):
    """glitter: thin streaks while they are fast, twinkling points when they float down, gone where they touch the water"""
    a = since(f, t0)
    if a > life*1.6: return
    g = rng(seed, n); d = unit(g.normal(size=(n, 3)) + np.asarray(dirn)*cone); sp = v*(.18 + 1.0*g.random(n)**2.2)[:, None]; L0 = life*(.45 + 1.1*g.random(n)**1.5); kd = .10; big = .55 + 1.1*g.random(n)**4; tw = g.random((n, 2))
    def at(t): e = (1 - np.exp(-kd*t))/kd; return p + d*sp*e - V(0, 0, 1)*grav*(t - e)/kd
    A = at(a); B = at(max(0., a - 1.25)); k = cl(1 - a/L0)**1.3*(A[:, 2] > .0)*(B[:, 2] > .0)*(.45 + .55*np.sin(a*(.5 + .9*tw[:, 0]) + 6.3*tw[:, 1])**2)
    q = np.linalg.norm(A - B, axis=1); B = A + (B - A)*np.maximum(1, .012/np.maximum(q, 1e-6))[:, None]; h = math.exp(-a/8.)
    for j in np.nonzero(k > .02)[0]: L.add([B[j], (A[j]*2 + B[j])/3, A[j]], r*big[j]*np.array([.25, .8, 1.]), (c*(4. + hot*h) + hot*.25*h*h)*k[j]*np.array([.10, .6, 1.])[:, None])
def charge(L, p, f, t0, n=130):
    """before the hit light is drawn to the tip"""
    a = f - (t0 - 20)
    if a < 0 or a > 21: return
    g = rng(51); d = unit(g.normal(size=(n, 3))*V(1, .7, 1)); R = .5 + 1.9*g.random(n); s0 = 9*g.random(n); u = lambda x: cl((x - s0)/(20 - s0))**2.4; x, y = u(a), u(a - 1.0); w = g.random((n, 2))
    for j in np.nonzero((x > .004) & (x < .995))[0]: tw = rot('y', 1.1*(1 - x[j])); tv = rot('y', 1.1*(1 - y[j])); c = mix(LIN[j % 5], WHITE, .35 + .5*x[j]); L.add([p + tv @ d[j]*R[j]*(1 - y[j]), p + tw @ d[j]*R[j]*(1 - x[j])], [.0006, .0034*(.5 + w[j, 0])], c*np.array([[.05], [1.]])*(sm(0, .15, x[j])*(3 + 14*x[j]**2)*(.4 + w[j, 1])))
SPECTRUM = [LIN[k] for k in (4, 1, 2, 0, 3)]                # from the outer edge inwards
def spectrum(x): k = min(3.999, 4*x); j = int(k); return mix(SPECTRUM[j], SPECTRUM[j + 1], k - j)
def click_ring(L, p, M, c, a, R, r=.016, amp=9., tau=6., rate=5., strands=7, band=.10, seed=0, split=0.):
    """a ring of light around p in the plane of M: fine strands, dense at the front"""
    if a < 0 or a > tau*5: return
    g = rng(77, seed); q = R*(1 - math.exp(-a/rate)) + .02*a; t = np.linspace(0, 2*np.pi, 121); e = math.exp(-a/tau)
    for k in range(strands):
        x = g.random(); w = 1 - band*x**1.6*(k > 0); wob = (.004 + .020*x)*np.sin(t*g.integers(2, 6) + 6.3*g.random() + a*.12) if k else 0*t; br = (.55 + .45*np.sin(t*g.integers(1, 4) + 6.3*g.random()))*(1 - .75*x)*.6 if k else 1 + 0*t
        rr = q*(w + wob*min(1., a/6)); pts = np.stack([rr*np.cos(t), 0*t, rr*np.sin(t)], 1); hue = c if k == 0 else mix(c*mix(WHITE, V(.55, .72, 1.25) if k % 2 else V(1.2, .8, .62), .6*x), spectrum(x)*1.5 + .05, split)
        L.add(p + pts @ M.T, r*(.45 + math.exp(-a/8))*(1. if k == 0 else .42), ((hue + (.22*math.exp(-a/3) if k == 0 else 0))*amp*e)*br[:, None])

TT = np.arange(0, 4*N + 1)/4.; TAB = [tip(i, TT) for i in range(5)]
def tip_at(i, t): t = np.clip(np.asarray(t, float), 0, N)*4; k = np.minimum(t.astype(int), 4*N - 1); return mix(TAB[i][k], TAB[i][k + 1], (t - k)[..., None])
STR = rng(3).normal(size=(5, 24, 3)); STR /= np.linalg.norm(STR, axis=-1, keepdims=True); STR_K = rng(4).random((5, 24))
TAIL = [V(1., .10, .02), V(.10, .10, 1.), V(.0, .7, .55), V(.62, .05, 1.), V(.05, .25, 1.)]   # where the colour drifts in the tail
def trail(L, i, f, length=30., fine=20):
    """a bundle of thin strands behind a flying agent"""
    for (t0, t1, gain) in ((LAUNCH - 4, CLICKS[i][0] - 5, 1.), (G0[i], G1[i], 1.)):
        t0 = max(t0, CLICK); a1 = f - t0
        if a1 <= 0 or f > t1 + length + 6: continue
        t = np.linspace(max(t0, f - length), min(f, t1), 70)
        if t[-1] <= t[0] + .3: continue
        p = tip_at(i, t) + BODY*A_SIZE*.9; age = (f - t)/length; v = np.linalg.norm(np.gradient(p, axis=0), axis=1)/np.maximum(np.gradient(t), 1e-6); fast = sm(.10, .55, v)
        k = np.exp(-age*2.7)*(1 - sm(.75, 1., age))*fast*gain*(math.exp(-max(0., f - t1)/2.6) if t1 == G1[i] else 1.); c = mix(LIN[i], TAIL[i]*.8, cl(age*1.5)[:, None]); head = np.exp(-age*13)[:, None]
        L.add(p, .034*(1 - age)**.6*(.35 + .65*fast), c*(7*k)[:, None] + head*k[:, None]*3.5)
        for s in range(fine):
            q = p + (STR[i, s]*(.05 + .34*STR_K[i, s]*age**.8)[:, None] + .07*age[:, None]*np.stack([np.sin(t*.35 + s), np.cos(t*.31 + 2*s), np.sin(t*.27 + 3*s)], 1))*fast[:, None]
            L.add(q, .008*(1 - age)**.5, c*(3.2*k*(.35 + .65*STR_K[i, (s*7) % 24]))[:, None])
def tether(L, i, f, dim):
    """what is left of the flight: a fine thread from the human to the agent, every click sends light home along it"""
    t0 = CLICKS[i][0] - 7
    if f < t0 - 25 or dim <= 0: return
    q = tip_at(i, f) + BODY*A_SIZE*.5; c = center() + V(0, .1, .3); d = q - c; P = [c, c + d*.10 + V(0, 0, (1.0, .9, 1.7, .7, 1.0)[i]), q - d*.25 + V(0, 0, (1.0, .35, .9, .15, 1.0)[i]), q]; u = np.linspace(0, 1, 90); p = bez(P, u); g = .11*sm(t0 - 25, t0 + 15, f)*np.ones(90)
    for t in CLICKS[i] + [SYNC]:
        a = f - t
        if 0 <= a < 40: g += 5*np.exp(-((u - 1 + a/20)/.045)**2)*(1 - a/40)
    g *= sm(0, .08, u)*dim; L.add(p, .010 + .010*cl(g), LIN[i]*g[:, None]*2.2)

# ---------------------------------------------------------------- the swarm: agents without number, out to the horizon
M_N = 720
def _field():
    g = rng(11); k = np.arange(M_N) + 1.; r = 5.6 + 1.62*k**.68; a = k*2.399963 + g.normal(size=M_N)*.22; x, y = r*np.cos(a), r*np.sin(a) + 1.; z = .45 + .7*g.random(M_N) + .010*r
    ok = (y > -30) & ~((np.abs(x) < 4.0) & (y < -4)) & ~((np.abs(x) < 6.5) & (y < -10)) & (np.hypot(x - .3, y) > 3.2)
    for i in range(5): ok &= np.hypot(x - PLACE[i][0], y - PLACE[i][1]) > 2.0; g2 = rng(12)
    return np.stack([x, y, z + 1.0], 1)[ok], g2.integers(0, 5, ok.sum()), g2.random((ok.sum(), 4))
FP, FC, FR = _field(); FRAD = np.hypot(FP[:, 0], FP[:, 1] - 1.); F_ON = SYNC + 5 + 36*(1 - np.exp(-FRAD/42.)); F_E = 281 + 17*FR[:, 0]; F_S = F_E - 19 - .16*np.minimum(FRAD, 100)
def field(f):
    """tips, sizes, brightness of the far agents at frame f"""
    a = f - F_ON; s = np.where(a > 0, 1 - np.exp(-np.maximum(a, 0)/3.5)*np.cos(np.maximum(a, 0)*.45), 0)*(1 - sm(F_E - 6, F_E, f)); c = center(); d = FP - c
    r = np.hypot(d[:, 0], d[:, 1]); th = np.arctan2(d[:, 1], d[:, 0]); u = cl((f - F_S)/(F_E - F_S))**2.3; R = r*(1 - u); A = th + (.75 + .75*FR[:, 1])*u**1.3*np.where(np.cos(th) > 0, -1, 1)
    p = np.stack([c[0] + R*np.cos(A), c[1] + R*np.sin(A), c[2] + d[:, 2]*(1 - u) + (.6 + 3.8*FR[:, 2]**1.5)*np.sin(np.pi*u)*(1 - .5*u)], 1)
    ph = (f - F_ON - 10 - 26*FR[:, 3]) % 34; tap = np.exp(-ph/4.)*(f > F_ON + 10)*(u <= 0); p[:, 2] += .05*np.sin(f*.12 + 6*FR[:, 1]) - .16*tap
    s = s*sm(1.6, 4.5, np.linalg.norm(p - camera(f)[0], axis=1)); return p, s*(1.15 + .35*FR[:, 2] + .004*FRAD)*(1 - .10*tap), 1.35 + 3.2*np.exp(-np.maximum(a, 0)/7)*(a > 0) + 1.8*tap, u, tap
def field_lines(L, f):
    if f < SYNC or f > FLASH + 4: return
    now = field(f); c = center(); eye = camera(f)[0]
    for j in range(len(FP)):                               # every one of them touches the water
        if FRAD[j] > 45 or now[3][j] > 0: continue
        for a, amp in ((f - F_ON[j] - 1, 1.), ((f - F_ON[j] - 10 - 26*FR[j, 3]) % 34 if f > F_ON[j] + 10 else -1, .8)):
            if 0 <= a < 16: q = .10 + 1.25*(1 - math.exp(-a/7.)); t = np.linspace(0, 2*np.pi, 40); L.add(np.stack([FP[j, 0] + .25 + q*np.cos(t), FP[j, 1] + q*np.sin(t), 0*t + .012], 1), .010 + .00045*np.linalg.norm(FP[j] - eye), LIN[FC[j]]*(2.6*amp*math.exp(-a/5.)))
    old = [field(f - k)[0] for k in np.linspace(0, 6.5, 22)]
    P = np.stack(old, 1)
    for j in np.nonzero((now[3] > .0005) & (f <= F_E + 5))[0]:
        k = np.linspace(1, 0, 22)**1.3; near = sm(.25, 2.2, np.linalg.norm(P[j] - c, axis=1)); L.add(P[j] + BODY*.55, .017*k + .003, LIN[FC[j]]*(k*near*(2.2 + 2.6*FR[j, 1])*sm(0, .04, now[3][j]))[:, None])

# ---------------------------------------------------------------- rings on the water: x, y, radius, height of the wave, light, width, colour
SLOTS = 6
def ripples(f):
    out = []; c = center()
    def add(p, t0, col, sp, amp, glow, tau, w=.10, rmax=60.):
        a = since(f, t0)
        if a < tau*4.2: r = sp*a if rmax > 50 else rmax*(1 - math.exp(-a*sp/rmax)); out.append((p[0], p[1], r + .05, amp*math.exp(-a/tau), glow*math.exp(-a/tau*1.35), w*(1 + .05*a), col))
    ice = V(.80, .90, 1.10); add(c, CLICK, ice, .42, 1.0, 5.5, 13, .10); add(c, CLICK + 7, ice, .36, .6, 1.6, 12, .085); add(c, FLASH, ice, .60, 1.0, 6., 10, .11)
    add(c, SYNC, ice, 1.75, 1.2, 3.6, 12, .22)
    for t in (N - 14, N + 4, N + 22): add(c, t % N, ice, .085, .34, .10, 17, .07)
    for i in range(5):
        for t in CLICKS[i] + [SYNC]: q = tip_at(i, t); add(q, t, LIN[i], .16, .55, 5.5, 11, .055)
    return sorted(out, key=lambda q: -q[3] - q[4])[:SLOTS]

def hits(i, f):
    if i < 5: return sum(math.exp(-(f - t)/5.) for t in CLICKS[i] + [SYNC] if f >= t)
    return 1.1*math.exp(-since(f, CLICK)/6.) + (1.0*math.exp(-(f - SYNC)/7.) if f >= SYNC else 0) + 1.7*math.exp(-since(f, FLASH)/7.)
def lamps(f):
    """position and colour of the light every arrow throws into the mist and on the water"""
    out = [(tip(i, f)[0] + BODY*A_SIZE, LIN[i]*(1 + 1.6*hits(i, f))*(sizes(i, f)/A_SIZE)) for i in range(5)]; return out + [(tip_you(f)[0] + BODY*W_SIZE, V(.72, .88, 1.18)*(.58 + 1.8*hits(5, f)))]
def dim_tasks(f): return float(1 - sm(SYNC + 9, SYNC + 27, f))*(f > CLICK)
def frame_lines(f, more=None):
    L = Lines(); f = float(f); p = tip_you(CLICK)[0]; I = np.eye(3); dim = dim_tasks(f)
    # the first click
    a = f - CLICK; click_ring(L, p, I, V(.80, .90, 1.10), a, 9.5, .012, 5., 7, 9, 34, .24, 0, .75)
    charge(L, p, f, CLICK); sparks(L, p, V(.80, .90, 1.05), f, CLICK, 260, .66, 5, 30, .0040, (0, -.35, .3), .6); c = center()
    q = tip_you(SYNC)[0]; click_ring(L, q, I, V(.80, .90, 1.10), f - SYNC, 4.2, .013, 6., 7, 8, 26, .24, 2, .75); sparks(L, q, V(.80, .90, 1.05), f, SYNC, 130, .5, 6, 28, .0042, (0, -.35, .3), .6)
    # everything is home again
    a = since(f, FLASH); click_ring(L, c, I, V(.85, .92, 1.08), a, 8.5, .012, 5., 6.5, 8, 32, .24, 1, .75)
    for i in range(5): sparks(L, c, mix(LIN[i], WHITE, .12), f, FLASH, 60, .56, 60 + i, 46, .0044, (0, -.25, .8), .7, .0045)
    for i in range(5):
        trail(L, i, f)
        if f > CLICK: tether(L, i, f, dim)
        picture(L, i, f, dim*(1 + 1.5*math.exp(-(f - SYNC)/6) if f >= SYNC else 1))
        for j, t in enumerate(CLICKS[i] + [SYNC]):
            a = f - t
            if 0 <= a < 45: q = tip_at(i, t); click_ring(L, q, st_mat(i), LIN[i], a, (1.25, .75, .9, 1.7)[j]*PLACE[i][3], .012, 9, 6, 5, 7, .16, 10*i + j); sparks(L, q, LIN[i], f, t, (70, 40, 50, 90)[j], .26, 100 + 10*i + j, 28, .0050)
    field_lines(L, f)
    if more: more(L)
    L.fade(camera(f)[0]); return L.get()

# ---------------------------------------------------------------- labels
LABEL_ALIGN = ['C']*5 + ['L']
def label_lines(i):                                        # text, size, place in the station, bold
    if i == 5: return [(LABEL[i][0], .50, (1.02, .12), True), (LABEL[i][1], .28, (1.02, -.31), False)]
    top = (1.40, 1.12, 1.42, 1.28, 1.38)[i]; x = (-.22, 0, 0, .02, .30)[i]; z = (.47, .45, .43, .45, .47)[i]; return [(LABEL[i][0], z, (x, top + .38), True), (LABEL[i][1], .32, (x, top), False)]
T_ON = [CLICKS[i][0] + 6 for i in range(5)] + [126]
def label_world(i, pos, f):
    if i == 5: return HOME + V(pos[0], -.1, pos[1] - .75)
    return st_world(i, (pos[0], -.05, pos[1]))
def label_state(i, f):
    t = f - T_ON[i]; k = float(cl(t/14)*(1 - sm(SYNC + 5, SYNC + 20, f))); return k if k > 0 else None

# ---------------------------------------------------------------- fog: a small picture of the light that hangs in the air
FW, FH, FS = 240, 135, 24
def _cloud(n=(96, 64, 40), seed=41):
    """soft noise that repeats in every direction"""
    g = np.random.default_rng(seed).normal(size=n); k = np.sqrt(sum((np.fft.fftfreq(m)[tuple(slice(None) if a == b else None for b in range(3))]*m)**2 for a, m in enumerate(n))); k[0, 0, 0] = 1
    v = np.fft.ifftn(np.fft.fftn(g)*k**-1.75*np.exp(-(k/22)**2)*(k > 1.5)).real; return ((v - v.mean())/v.std()).astype(np.float32)
CLOUD = _cloud(); CN = CLOUD.shape; CFLAT = np.pad(CLOUD, ((0, 1),)*3, mode='wrap').ravel(); TILE = np.array([17., 15., 7.], np.float32)
def cloud(p, off):
    q = (p/TILE + np.asarray(off, np.float32)) % 1.; q *= np.array(CN, np.float32); i = q.astype(np.int32); u = q - i; np.minimum(i, np.array(CN, np.int32) - 1, out=i); sy, sz = (CN[1] + 1)*(CN[2] + 1), CN[2] + 1; k = i[..., 0]*sy + i[..., 1]*sz + i[..., 2]; a, b, c = u[..., 0], u[..., 1], u[..., 2]; g = lambda d: CFLAT.take(k + d)
    x00 = g(0); x00 += (g(1) - x00)*c; x01 = g(sz); x01 += (g(sz + 1) - x01)*c; x10 = g(sy); x10 += (g(sy + 1) - x10)*c; x11 = g(sy + sz); x11 += (g(sy + sz + 1) - x11)*c; x00 += (x01 - x00)*b; x10 += (x11 - x10)*b; return x00 + (x10 - x00)*a
from concurrent.futures import ThreadPoolExecutor
POOL = ThreadPoolExecutor(6)
GN, GC, G0X, G0Y = (76, 88), 1.7, -64.6, -34.
def swarm_glow(f):
    """colour of the mist over the water, a coarse map: every far agent warms its place"""
    if not SYNC + 4 < f < FLASH + 2: return None
    p, s, g, u, _ = field(f); w = s*g*(1 - .75*u); m = np.zeros((GN[0]*GN[1], 3)); x, y = (p[:, 0] - G0X)/GC, (p[:, 1] - G0Y)/GC; i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    for a in (0, 1):
        for b in (0, 1): ok = (i + a >= 0) & (i + a < GN[0]) & (j + b >= 0) & (j + b < GN[1]); k = (np.abs(1 - a - (x - i))*np.abs(1 - b - (y - j))*w)[ok]; np.add.at(m, ((i + a)*GN[1] + j + b)[ok], LIN[0]*0 + np.array(LIN)[FC[ok]]*k[:, None])
    m = m.reshape(*GN, 3); K = np.exp(-(np.arange(-2, 3)/1.05)**2/2); K /= K.sum()
    for ax in (0, 1): m = sum(K[q + 2]*np.roll(m, q, ax) for q in range(-2, 3))
    return m.astype(np.float32).reshape(-1, 3)
def fog(f, gain=1.):
    """march every ray through low fog lit by the six arrows; below the horizon the ray goes on from the water, weaker"""
    c, R = cam_frame(f); la = [(np.float32(q), np.float32(col)) for q, col in lamps(f) if col.max() > .001]; w = f/N; gm = swarm_glow(f); far = float(sm(SYNC, SYNC + 30, f)*(1 - sm(FLASH - 24, FLASH, f))); T = (.6 + (27 + 48*far)*np.linspace(0, 1, FS + 1 + int(10*far))**(1.35 + .35*far)).astype(np.float32); t = ((T[1:] + T[:-1])/2)[:, None, None]; dt = np.diff(T)[:, None, None]
    x = ((np.arange(FW) + .5)/FW - .5)*36/lens(f); y = (((np.arange(FH) + .5)/FH - .5)*FH/FW)*36/lens(f)
    def rows(r):
        X, Y = np.meshgrid(x, y[r]); D = np.stack([X, Y, -np.ones_like(X)], -1); D = ((D/np.linalg.norm(D, axis=-1, keepdims=True)) @ R.T).astype(np.float32); p = np.float32(c) + D[None]*t[..., None]
        tw = np.where(D[..., 2] < -1e-4, c[2]/np.maximum(-D[..., 2], 1e-4), 1e6)[None]; above = np.clip((tw - T[:-1, None, None])/dt, 0, 1).astype(np.float32); p[..., 2] = np.abs(p[..., 2]); h = p[..., 2]
        d = cloud(p, (w, 0, 0)) + .5*cloud(p*2.1, (2*w, .3, .1*math.sin(2*math.pi*w))); d = np.clip(.20 + .50*d, 0, 2.4)**1.4*np.exp(-h*1.05) + .014*np.exp(-h*.28); d *= dt*(above + (1 - above)*.30); out = np.zeros(p.shape[1:], np.float32) + (d.sum(0)[..., None]*np.array([.0050, .0085, .0250], np.float32))
        if gm is not None:
            i = np.clip(((p[..., 0] - G0X)/GC).astype(np.int32), 0, GN[0] - 1); j = np.clip(((p[..., 1] - G0Y)/GC).astype(np.int32), 0, GN[1] - 1); out += ((d*np.exp(-.35*h))[..., None]*gm[i*GN[1] + j]).sum(0)*.85
        for q, col in la: v = p - q; out += (d/((v*v).sum(-1) + .28)).sum(0)[..., None]*col
        return out
    return np.concatenate(list(POOL.map(rows, np.array_split(np.arange(FH), 12))), 0)*gain

# ================================================================ Blender
def focus(f):
    """distance of the sharp plane and f-number"""
    c, t = camera(f); z = unit(t - c); d = lambda p: float((p - c) @ z); w = d(tip_you(f)[0] + BODY*W_SIZE)
    k = float(sm(56, 90, f)*(1 - sm(262, 292, f))); return mix(w, w + .3, k), mix(.22, .62, k)
F_B, F_R = r'C:\Windows\Fonts\segoeuib.ttf', r'C:\Windows\Fonts\segoeui.ttf'

class Net:
    """a few words for building shader nodes"""
    def __init__(s, tree): s.t = tree; s.n = tree.nodes; s.l = tree.links
    def put(s, sock, v):
        if v is None: return
        if hasattr(v, 'is_output') or hasattr(v, 'links'): s.l.new(v, sock)
        elif hasattr(v, '__len__'): sock.default_value = (list(v) + [1.])[:len(sock.default_value)]
        else: sock.default_value = v
    def new(s, kind, *a, **kw):
        n = s.n.new(kind)
        for k, v in kw.items(): setattr(n, k, v)
        for i, v in enumerate(a): s.put(n.inputs[i], v)
        return n
    def m(s, op, *a): return s.new('ShaderNodeMath', *a, operation=op).outputs[0]
    def v(s, op, *a):
        n = s.new('ShaderNodeVectorMath', *a, operation=op); return n.outputs[1] if op in ('DISTANCE', 'LENGTH', 'DOT_PRODUCT') else n.outputs[0]
    def scale(s, vec, k): n = s.n.new('ShaderNodeVectorMath'); n.operation = 'SCALE'; s.put(n.inputs[0], vec); s.put(n.inputs['Scale'], k); return n.outputs[0]
    def val(s, x=0.): n = s.n.new('ShaderNodeValue'); n.outputs[0].default_value = x; return n.outputs[0]
    def rgb(s, c=(0, 0, 0)): n = s.n.new('ShaderNodeRGB'); n.outputs[0].default_value = (*c, 1); return n.outputs[0]
def material(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); n = Net(m.node_tree); o = n.new('ShaderNodeOutputMaterial'); return m, n, o
def glow_material(name, attr='col', add=False):
    m, n, o = material(name); a = n.new('ShaderNodeAttribute', attribute_name=attr); e = n.new('ShaderNodeEmission', a.outputs['Color'], 1.).outputs[0]
    if add: n.l.new(n.new('ShaderNodeAddShader', e, n.new('ShaderNodeBsdfTransparent').outputs[0]).outputs[0], o.inputs[0])
    else: n.l.new(e, o.inputs[0])
    m.cycles.emission_sampling = 'NONE'; return m

def sdf_image(size=384):
    """distance to the edge of the arrow as a picture: makes the inner glow and the soft pillow of the glass"""
    x0, x1, y0, y1 = -.10, .77, -1.10, .10; w, h = size, int(size*(y1 - y0)/(x1 - x0)); X, Y = np.meshgrid(np.linspace(x0, x1, w), np.linspace(y0, y1, h)); q = np.stack([X.ravel(), Y.ravel()], 1); A = ARROW; B = np.roll(A, -1, 0); best = np.full(len(q), 9.); ins = np.zeros(len(q), bool)
    for a, b in zip(A, B):
        d = b - a; t = cl(((q - a) @ d)/max(d @ d, 1e-12)); best = np.minimum(best, np.hypot(*(q - a - t[:, None]*d).T)); c = (a[1] > q[:, 1]) != (b[1] > q[:, 1]); ins ^= c & (q[:, 0] < (b[0] - a[0])*(q[:, 1] - a[1])/(b[1] - a[1] + 1e-15) + a[0])
    v = np.where(ins, best, 0).astype(np.float32); im = bpy.data.images.new('sdf', w, h, float_buffer=True, is_data=True); im.pixels.foreach_set(np.stack([v, v, v, np.ones_like(v)], 1).ravel()); im.update(); return im, (x0, x1, y0, y1)

class Film:
    def __init__(s, spp, scale):
        bpy.ops.wm.read_factory_settings(use_empty=True); s.S = S = bpy.context.scene; s.C = S.collection; s.casts = []; s.water(); s.world(); s.lines(); s.arrows(); s.swarm(); s.motes(); s.labels(); s.camera(); s.comp(); s.settings(spp, scale)
    def add(s, data, name='o', parent=None): o = bpy.data.objects.new(name, data); s.C.objects.link(o); o.parent = parent; return o

    def world(s):
        w = bpy.data.worlds.new('w'); s.S.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); n = Net(w.node_tree); o = n.new('ShaderNodeOutputWorld')
        z = n.new('ShaderNodeSeparateXYZ', n.new('ShaderNodeTexCoord').outputs['Generated']).outputs[2]; a = n.m('ABSOLUTE', z)
        g = n.m('EXPONENT', n.m('MULTIPLY', a, -7.)); g2 = n.m('EXPONENT', n.m('MULTIPLY', a, -38.))
        c = n.v('ADD', n.scale((.0040, .0075, .0260), g), n.v('ADD', n.scale((.0060, .0090, .0260), g2), (.0004, .0006, .0018))); n.l.new(n.new('ShaderNodeBackground', c, 1.).outputs[0], o.inputs[0])

    def cast(s, n, P, soft):
        """light of the six arrows at point P, straight from their places: no samples, no noise"""
        em = None
        for i in range(6):
            c, col = n.new('ShaderNodeCombineXYZ'), n.rgb(); d = n.v('DISTANCE', P, c.outputs[0]); q = n.scale(col, n.m('DIVIDE', 1., n.m('MULTIPLY_ADD', d, d, soft))); em = n.v('ADD', em, q) if em else q; s.casts.append((i, c, col))
        return em
    def water(s):
        """black water: a calm swell of twelve waves; rings that run over it bend the reflections and carry light"""
        me = bpy.data.meshes.new('water'); q = 400.; me.from_pydata([(-q, -q, 0), (q, -q, 0), (q, q, 0), (-q, q, 0)], [], [(0, 1, 2, 3)]); s.sea = s.add(me, 'water')
        m, n, o = material('water'); me.materials.append(m); P = n.new('ShaderNodeNewGeometry').outputs['Position']; s.slots = []; s.waves = []; g = rng(31); tilt = None
        for k in range(12):
            lam = 5.2*(.38/5.2)**(k/11)*g.uniform(.9, 1.1); a = g.normal()*.75 + (math.pi/2 if k % 3 else -math.pi/2); K = 2*math.pi/lam; d = V(math.cos(a), math.sin(a), 0); om = round(math.sqrt(9.8*K)*.42*N/30/(2*math.pi))*2*math.pi/N
            ph = n.val(); w = n.m('COSINE', n.m('ADD', n.v('DOT_PRODUCT', P, tuple(d*K)), ph)); q = n.scale(tuple(d*(.0095 if lam > 1.2 else .0145)), w); tilt = n.v('ADD', tilt, q) if tilt else q; s.waves.append((ph, om, g.uniform(0, 6.28)))
        far = n.m('DIVIDE', 1., n.m('ADD', 1., n.m('POWER', n.m('DIVIDE', n.new('ShaderNodeCameraData').outputs['View Distance'], 34.), 2.))); tilt = n.scale(tilt, far); em = None
        dl = np.r_[-8, -5.5, -3.6 + V(-.6, -.35, -.18, 0, .18, .35, .6), -1.9 + V(-.6, -.35, -.18, 0, .18, .35, .6), V(-.9, -.65, -.45, -.3, -.15, 0, .15, .3, .45, .65, .9), 2.2, 4.5, 8]; ds = np.r_[-8, np.linspace(-5.4, 5.4, 29), 8]
        light = np.exp(-7*dl**2) + .30*np.exp(-9*(dl + 1.9)**2) + .14*np.exp(-9*(dl + 3.6)**2) + .05*np.exp(-.45*np.abs(dl))*(np.abs(dl) < 7.9); slope = np.exp(-.16*ds**2)*np.sin(1.7*ds)*(np.abs(ds) < 7.9)
        def ramp(x, d, v):
            q = n.new('ShaderNodeValToRGB', x); e = q.color_ramp.elements; o_ = np.argsort(d); d, v = d[o_], v[o_]; e[0].position, e[1].position = 0., 1.
            for y in d[1:-1]: e.new(float(y)/16 + .5)
            for k, y in enumerate(v): e[k].color = (float(y),)*3 + (1,)
            return q.outputs[0]
        for k in range(SLOTS):
            c, r, A, G, w, col = n.new('ShaderNodeCombineXYZ'), n.val(), n.val(), n.val(), n.val(1.), n.rgb(); v = n.v('SUBTRACT', P, c.outputs[0]); R = n.v('LENGTH', v); d = n.m('MULTIPLY_ADD', R, w, r)          # d/16 + 1/2, w and r are prepared per frame
            tilt = n.v('ADD', tilt, n.scale(v, n.m('DIVIDE', n.m('MULTIPLY', n.m('SUBTRACT', ramp(d, ds, .5 + .5*slope), .5), A), R))); em_ = n.scale(col, n.m('MULTIPLY', ramp(d, dl, light), G)); em = n.v('ADD', em, em_) if em else em_; s.slots.append((c, r, A, G, w, col))
        em = n.v('ADD', em, n.scale(s.cast(n, P, .30), .010)); nr = n.v('NORMALIZE', n.v('SUBTRACT', (0, 0, 1), tilt))
        p = n.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = (.0010, .0014, .0030, 1); p.inputs['Roughness'].default_value = .075; p.inputs['IOR'].default_value = 2.1; n.l.new(nr, p.inputs['Normal'])
        n.l.new(em, p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = 1.; n.l.new(p.outputs[0], o.inputs[0]); m.cycles.emission_sampling = 'NONE'

    def lines(s):
        s.cu = bpy.data.hair_curves.new('lines'); s.cu.materials.append(glow_material('lines', add=True)); s.add(s.cu, 'lines')
    def set_lines(s, P, R, C, n):
        cu = s.cu
        if len(cu.curves): cu.remove_curves()
        cu.add_curves([int(x) for x in n]); cu.set_types(type='POLY'); cu.position_data.foreach_set('vector', P.astype(np.float32).ravel())
        for name, kind, key, v in (('radius', 'FLOAT', 'value', R), ('col', 'FLOAT_VECTOR', 'vector', C)):
            a = cu.attributes.get(name) or cu.attributes.new(name, kind, 'POINT'); a.data.foreach_set(key, v.astype(np.float32).ravel())
        cu.update_tag()

    def arrow_mesh(s, size, h, bev, res=5):
        cu = bpy.data.curves.new('a', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = h*size/2 - bev*size; cu.offset = -bev*size; cu.bevel_depth = bev*size; cu.bevel_resolution = res
        sp = cu.splines.new('POLY'); P = ARROW*size; sp.points.add(len(P) - 1); sp.use_cyclic_u = True; sp.points.foreach_set('co', np.c_[P, 0*P[:, 0], 0*P[:, 0] + 1].astype(np.float32).ravel())
        o = bpy.data.objects.new('a', cu); me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
        for p in me.polygons: p.use_smooth = True
        return me
    def arrows(s):
        """six solid arrows of light: glass over a glowing core, brightest at the tip and along the edge"""
        s.act = []; s.heroes = bpy.data.collections.new('heroes'); s.C.children.link(s.heroes); im, box = sdf_image()
        for i in range(6):
            white = i == 5; size = W_SIZE if white else A_SIZE; c = V(1, 1, 1) if white else LIN[i]; me = s.arrow_mesh(size, .26, .050); m, n, o = material(f'arrow{i}'); me.materials.append(m); tc = n.new('ShaderNodeTexCoord'); xy = n.new('ShaderNodeSeparateXYZ', tc.outputs['Object'])
            uv = n.new('ShaderNodeCombineXYZ', n.m('DIVIDE', n.m('SUBTRACT', n.m('DIVIDE', xy.outputs[0], size), box[0]), box[1] - box[0]), n.m('DIVIDE', n.m('SUBTRACT', n.m('DIVIDE', xy.outputs[1], size), box[2]), box[3] - box[2]))
            tx = n.new('ShaderNodeTexImage', interpolation='Cubic', extension='EXTEND'); tx.image = im; n.l.new(uv.outputs[0], tx.inputs[0]); d = tx.outputs[0]; flat_ = n.m('ABSOLUTE', n.new('ShaderNodeSeparateXYZ', tc.outputs['Normal']).outputs[2])
            t = n.m('MULTIPLY', xy.outputs[1], -1/size); tipg = n.m('SUBTRACT', 1.12, n.m('MULTIPLY', t, .42)); inner = n.m('EXPONENT', n.m('MULTIPLY', d, -1/.040)); inner = n.m('MULTIPLY', inner, 2.6)
            lw = n.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; face = n.m('POWER', lw.outputs['Facing'], 1.6); glow = n.val(1.)
            core = c*.92 if white else c*1.05 + .002; edge = c*1.35 if white else c*2.5 + .02
            e = n.v('ADD', n.scale(tuple(core), tipg), n.v('ADD', n.scale(tuple(edge), n.m('MULTIPLY', inner, .55)), n.scale(tuple(edge), n.m('MULTIPLY', face, 1.1))))
            D = n.m('MINIMUM', n.m('DIVIDE', d, .165), 1.); D = n.m('SUBTRACT', 1., D); dome = n.m('SQRT', n.m('MAXIMUM', n.m('SUBTRACT', 1., n.m('MULTIPLY', D, D)), .0)); bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .55; bp.inputs['Distance'].default_value = .035*size; n.l.new(dome, bp.inputs['Height'])
            p = n.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = (*(c*.10), 1); p.inputs['Roughness'].default_value = .35; p.inputs['Coat Weight'].default_value = 1.; p.inputs['Coat Roughness'].default_value = .05; p.inputs['Coat IOR'].default_value = 1.6; n.l.new(bp.outputs[0], p.inputs['Coat Normal'])
            n.l.new(e, p.inputs['Emission Color']); n.l.new(glow, p.inputs['Emission Strength']); n.l.new(p.outputs[0], o.inputs[0]); m.cycles.emission_sampling = 'NONE'
            if white:
                an = n.new('ShaderNodeMath', n.m('ADD', xy.outputs[1], .52*size), n.m('SUBTRACT', xy.outputs[0], .25*size), operation='ARCTAN2').outputs[0]; s.phase = n.val(); u = n.m('FRACT', n.m('ADD', n.m('DIVIDE', an, 2*math.pi), s.phase)); cr = n.new('ShaderNodeValToRGB', u); el = cr.color_ramp.elements; cr.color_ramp.interpolation = 'EASE'
                while len(el) < 6: el.new(.5)
                for k in range(6): el[k].position = k/5; el[k].color = (*(LIN[(0, 3, 4, 1, 2, 0)[k]]*2.2 + .04), 1)
                s.opal = n.val(1.); e2 = n.v('ADD', e, n.scale(n.v('SUBTRACT', cr.outputs[0], (.62, .62, .62)), n.m('MULTIPLY', n.m('ADD', n.m('MULTIPLY', inner, .34), n.m('MULTIPLY', face, 1.0)), s.opal))); n.l.new(n.v('MAXIMUM', e2, (0, 0, 0)), p.inputs['Emission Color'])
            ob = bpy.data.objects.new(f'arrow{i}', me); s.heroes.objects.link(ob); ob.rotation_mode = 'QUATERNION'; rgb = None; rg = n.val(1.)
            rim = bpy.data.hair_curves.new('rim'); q = dense(ARROW*size, .012*size, True); rm, rn, ro = material('rim'); rg = rn.val(1.); rgb = rn.rgb(tuple(c + (0 if white else .05))); rn.l.new(rn.new('ShaderNodeEmission', rgb, rg).outputs[0], ro.inputs[0]); rm.cycles.emission_sampling = 'NONE'; rim.materials.append(rm)
            rim.add_curves([len(q)]*2); rim.set_types(type='POLY'); rim.position_data.foreach_set('vector', np.concatenate([np.c_[q, 0*q[:, 0] + .080*size], np.c_[q, 0*q[:, 0] - .080*size]]).astype(np.float32).ravel()); rim.attributes.new('radius', 'FLOAT', 'POINT').data.foreach_set('value', np.full(2*len(q), .0085*size, np.float32))
            s.add(rim, 'rim', ob); s.act.append((ob, glow, rg, rgb))
        from mathutils import Vector
        for loc, size, e, c in (((-5, -8, 9), 4, 420, (.75, .85, 1)), ((9, -5, 4), 3, 160, (1, .88, .8)), ((0, 6, 9), 6, 260, (.7, .8, 1))):
            d = bpy.data.lights.new('soft', 'AREA'); d.size = size; d.energy = e; d.color = c; o = s.add(d, 'soft')
            o.location = loc; o.rotation_euler = (Vector((0, 0, 1.5)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.light_linking.receiver_collection = s.heroes; o.visible_camera = False
        s.key_poses()
    def key_poses(s):
        """pointer and camera transforms as plain curves, so that motion blur sees them move"""
        from mathutils import Matrix
        F = np.arange(-1, N + 2); s.cd = bpy.data.cameras.new('cam'); s.cam = s.add(s.cd, 'cam'); s.cam.rotation_mode = 'QUATERNION'; s.S.camera = s.cam
        for i in range(7):
            ob = s.cam if i == 6 else s.act[i][0]; rows = []; last = None
            for f in F:
                g = f % N
                if i == 6: p, M = cam_frame(g); k = 1.
                elif i == 5: p = tip_you(g)[0]; v = (tip_you(g + .5) - tip_you(g - .5))[0]; k = you_scale(g); M = pose(p, v, g, .6, 1., -.34*float(cl(press(g - CLICK, 6, 9) + press(g - SYNC, 6, 9), -.4, 1)) - .05, turn_you(g))
                else:
                    p = tip(i, g)[0]; v = (tip_at(i, min(g + .5, N)) - tip_at(i, max(g - .5, 0))); k = max(sizes(i, g)/A_SIZE, .0001); nod = -.34*float(sum(cl(press(g - t), -.4, 1) for t in CLICKS[i] + [SYNC])); M = pose(p, v, g, .75, 1., nod - .06, .30*(1 if i < 3 else 1))
                q = Matrix(M.tolist()).to_quaternion()
                if last and last.dot(q) < 0: q.negate()
                last = q; rows.append([*p, *q, k, k, k])
            rows = np.array(rows, np.float32); ob.animation_data_create(); ac = bpy.data.actions.new('a'); ob.animation_data.action = ac; j = 0
            for path, m in (('location', 3), ('rotation_quaternion', 4), ('scale', 3)):
                for x in range(m):
                    fc = ac.fcurve_ensure_for_datablock(ob, path, index=x); fc.keyframe_points.add(len(F)); fc.keyframe_points.foreach_set('co', np.stack([F, rows[:, j]], 1).astype(np.float32).ravel()); fc.keyframe_points.foreach_set('interpolation', [1]*len(F)); fc.update(); j += 1

    def swarm(s):
        me = bpy.data.meshes.new('swarm'); P = round_poly([tuple(x) for x in V((0, 0), (.665, -.655), (.365, -.655), (.485, -.93), (.335, -.995), (.215, -.70), (0, -.90))], [.035, .035, .015, .04, .04, .015, .035], 2); k = len(P); h = .09
        mid = P.mean(0); ins = P + unit(mid - P)*.03; import mathutils.geometry as G
        cap = [tuple(t) for t in G.tessellate_polygon([[mathutils_v(x) for x in ins]])]; ver = np.concatenate([np.c_[ins, 0*ins[:, 0] + h], np.c_[P, 0*P[:, 0] + h*.6], np.c_[P, 0*P[:, 0] - h*.6], np.c_[ins, 0*ins[:, 0] - h]])
        tri = cap + [(c + 3*k, b + 3*k, a + 3*k) for a, b, c in cap]
        for r in range(3):
            for a in range(k): b = (a + 1) % k; tri += [(r*k + a, r*k + b, (r + 1)*k + b), (r*k + a, (r + 1)*k + b, (r + 1)*k + a)]
        s.sv = ver; T = np.array(tri); n = len(FP); me.vertices.add(n*len(ver)); me.loops.add(n*T.size); me.polygons.add(n*len(T)); idx = (T.ravel()[None] + np.arange(n)[:, None]*len(ver)).ravel()
        me.loops.foreach_set('vertex_index', idx.astype(np.int32)); me.polygons.foreach_set('loop_start', np.arange(0, n*T.size, 3, dtype=np.int32)); me.vertices.foreach_set('co', np.zeros(3*n*len(ver), np.float32)); me.update(calc_edges=True)
        me.attributes.new('col', 'FLOAT_VECTOR', 'POINT'); me.materials.append(glow_material('swarm')); s.sw = me; s.swo = s.add(me, 'swarm'); s.swo.hide_render = True
        s.shade = np.concatenate([np.full(k, .75), np.full(k, 1.9), np.full(k, 1.9), np.full(k, .75)])*(1.15 - .45*(-ver[:, 1]))
    def set_swarm(s, f):
        on = f > SYNC + 3 and f < FLASH + 3; s.swo.hide_render = not on
        if not on: return
        p, k, g, u, tap = field(f); c, _ = camera(f); n, m = len(p), len(s.sv); out = np.empty((n, m, 3)); col = np.empty((n, m, 3))
        for j in range(n):
            if k[j] < .01: out[j] = p[j]; col[j] = 0; continue
            out[j] = (s.sv*k[j]) @ pose(p[j], np.zeros(3), f, .8).T + p[j]; col[j] = (LIN[FC[j]]*1.0 + .012)*(g[j]*s.shade)[:, None]
        s.sw.vertices.foreach_set('co', out.astype(np.float32).ravel()); s.sw.attributes['col'].data.foreach_set('vector', col.astype(np.float32).ravel()); s.sw.update()

    def motes(s):
        g = rng(21); n = 520; s.mp = np.stack([g.uniform(-13, 13, n), g.uniform(-9, 16, n), g.uniform(.05, 1, n)**1.5*7.5], 1); s.mr = g.random((n, 4)); pc = bpy.data.pointclouds.new('motes'); pc.resize(n); pc.materials.append(glow_material('motes', add=True)); s.pc = pc; s.add(pc, 'motes')
        pc.attributes.new('col', 'FLOAT_VECTOR', 'POINT'); (pc.attributes.get('radius') or pc.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', (.0045 + .008*s.mr[:, 0]**3).astype(np.float32))
    def set_motes(s, f):
        """dust in the air: it drifts in a loop and flashes when a shell of light runs through it"""
        w = 2*np.pi*f/N; r = s.mr; p = s.mp + .35*np.stack([np.sin(w + 6.3*r[:, 1]), np.cos(w + 6.3*r[:, 2]), .6*np.sin(w + 6.3*r[:, 3])], 1); c = center(); d = np.linalg.norm(p - c, axis=1)
        b = .10 + .25*r[:, 0]**2*(1 + np.sin(3*w + 6.3*r[:, 3])); b = b[:, None]*V(.55, .7, 1.)
        for t, v, amp in ((CLICK, .42, 9.), (SYNC, .9, 4.), (FLASH, .5, 9.)):
            a = since(f, t)
            if a < 60: b = b + (amp*math.exp(-a/18)*np.exp(-((d - v*a)/(.35 + .02*a))**2))[:, None]*V(.9, .95, 1.)
        for i in range(5):
            if CLICK < f < G1[i]: q = tip_at(i, f) + BODY*A_SIZE; e = np.linalg.norm(p - q, axis=1); b = b + LIN[i]*(1.6*np.exp(-(e/1.1)**2))[:, None]
        s.pc.points.foreach_set('co', p.astype(np.float32).ravel()); s.pc.attributes['col'].data.foreach_set('vector', b.astype(np.float32).ravel()); s.pc.update_tag()

    def labels(s):
        """letters: the outline is traced by light, then the face fills"""
        s.txt = []; dg = bpy.context.evaluated_depsgraph_get(); s.glyph = []
        for i in range(6):
            for j, (t, size, pos, bold) in enumerate(label_lines(i)):
                cu = bpy.data.curves.new('t', 'FONT'); cu.body = t; cu.size = size; cu.font = bpy.data.fonts.load(F_B if bold else F_R, check_existing=True); cu.align_x = 'CENTER' if LABEL_ALIGN[i] == 'C' else 'LEFT'; cu.align_y = 'CENTER'; cu.resolution_u = 6
                m, n, o = material('t'); g = n.val(0.); c = LIN[i]*1.9 + .05 if i < 5 and bold else V(.86, .92, 1.)*(1.9 if bold else 1.15); n.l.new(n.new('ShaderNodeAddShader', n.new('ShaderNodeEmission', (*c, 1), g).outputs[0], n.new('ShaderNodeBsdfTransparent').outputs[0]).outputs[0], o.inputs[0]); m.cycles.emission_sampling = 'NONE'; cu.materials.append(m)
                ob = s.add(cu, 't'); M = np.eye(4); k = 1. if i == 5 else PLACE[i][3]; R = (np.eye(3) if i == 5 else st_mat(i)) @ rot('x', math.pi/2); M[:3, :3] = R*k; M[:3, 3] = label_world(i, pos, 0)
                from mathutils import Matrix
                ob.matrix_world = Matrix(M.tolist()); bpy.context.view_layer.update(); oc = ob.to_curve(bpy.context.evaluated_depsgraph_get()); G = []
                for sp in oc.splines:
                    if sp.type == 'BEZIER':
                        b = [(np.array(q.handle_left), np.array(q.co), np.array(q.handle_right)) for q in sp.bezier_points]; pts = []
                        for (x0, a, h1), (h2, b2, x1) in zip(b, b[1:] + b[:1]): u = np.linspace(0, 1, 6)[:-1, None]; pts.append((1 - u)**3*a + 3*u*(1 - u)**2*h1 + 3*u*u*(1 - u)*h2 + u**3*b2)
                        pts = np.concatenate(pts)
                    else: pts = np.array([q.co[:3] for q in sp.points])
                    G.append(dense(pts, .018*size/.4, True) @ (R*k).T + M[:3, 3])
                ob.to_curve_clear(); s.txt.append((i, j, ob, g, G, bold))
    def set_labels(s, f, L):
        for i, j, ob, g, G, bold in s.txt:
            t0 = T_ON[i] + (0 if j == 0 else 7); a = f - t0; out = float(1 - sm(SYNC + 5, SYNC + 20, f)); ob.hide_render = not (a > 0 and out > 0); fill = float(sm(5, 17, a))*out; g.default_value = fill*(1 + 1.5*math.exp(-max(a - 10, 0)/5))
            if a <= 0 or out <= 0 or a > 34: continue
            c = LIN[i] if i < 5 and bold else V(.8, .86, 1.); n = len(G)
            for k, p in enumerate(G): draw_on(L, p + (0, -.004, 0), c*out*float(1 - sm(14, 34, a)), f, t0 + 7.*k/n, 9, .0055 if bold else .0038, 1.4, 10.)

    def camera(s):
        s.cd.sensor_width = 36; s.cd.clip_end = 1000; s.cd.clip_start = .02; s.cd.dof.use_dof = True
    def comp(s):
        """glow in two sizes, rays on the two big flashes, a little lens, then a film curve that lets hot colours run to white"""
        t = bpy.data.node_groups.new('comp', 'CompositorNodeTree'); t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); s.S.compositing_node_group = t; n = Net(t); L = t.links; rl = n.new('CompositorNodeRLayers'); im = rl.outputs['Image']; s.gl = []
        for kw in ({'Type': 'Bloom', 'Quality': 'High', 'Threshold': 1.1, 'Smoothness': .4, 'Strength': .34, 'Size': .42, 'Saturation': 1.1}, {'Type': 'Bloom', 'Quality': 'Medium', 'Threshold': .7, 'Smoothness': .6, 'Strength': .13, 'Size': .92, 'Saturation': 1.15}, {'Type': 'Sun Beams', 'Quality': 'Medium', 'Threshold': 1.5, 'Strength': 0., 'Size': .35}):
            g = n.new('CompositorNodeGlare')
            for k, v in kw.items(): g.inputs[k].default_value = v
            L.new(im, g.inputs['Image']); im = g.outputs['Image']; s.gl.append(g)
            if len(s.gl) == 2:
                s.fogim = bpy.data.images.new('fog', FW, FH, float_buffer=True, is_data=True); fi = n.new('CompositorNodeImage'); fi.image = s.fogim; sc = n.new('CompositorNodeScale'); L.new(fi.outputs[0], sc.inputs[0]); sc.inputs['Type'].default_value = 'Render Size'; sc.inputs['Frame Type'].default_value = 'Stretch'; sc.inputs['Interpolation'].default_value = 'Bicubic'; im = n.v('ADD', im, sc.outputs[0])
        ld = n.new('CompositorNodeLensdist'); ld.inputs['Dispersion'].default_value = .012; L.new(im, ld.inputs['Image']); im = ld.outputs[0]
        ic = n.new('CompositorNodeImageCoordinates'); L.new(im, ic.inputs[0]); q = n.new('ShaderNodeSeparateXYZ', ic.outputs['Uniform'] if 'Uniform' in ic.outputs else ic.outputs[0]); s.expo = n.val(1.25)
        sp = n.new('CompositorNodeSeparateColor', im); ch = [sp.outputs[k] for k in range(3)]; out = []
        for k in range(3):
            x = n.m('ADD', n.m('MULTIPLY', ch[k], .97), n.m('MULTIPLY', n.m('ADD', ch[(k + 1) % 3], ch[(k + 2) % 3]), .015)); y = n.m('SUBTRACT', 1., n.m('EXPONENT', n.m('MULTIPLY', n.m('MULTIPLY', n.m('MAXIMUM', x, 0.), s.expo), -1.))); out.append(n.m('POWER', y, 1.10))
        cc = n.new('CompositorNodeCombineColor', *out); L.new(cc.outputs[0], n.new('NodeGroupOutput').inputs[0])
    def settings(s, spp, scale):
        S = s.S; R = S.render; R.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
        for d in pr.devices: d.use = d.type == 'OPTIX'
        cy = S.cycles; cy.device = 'GPU'; cy.samples = spp; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = True; cy.denoising_prefilter = 'FAST'; cy.adaptive_threshold = .03; cy.max_bounces = 3; cy.glossy_bounces = 3; cy.diffuse_bounces = 1; cy.sample_clamp_indirect = 12; cy.transparent_max_bounces = 48; cy.caustics_reflective = cy.caustics_refractive = False
        S.cycles_curves.shape = 'THICK_LINEAR'; R.use_persistent_data = True; R.use_motion_blur = True; R.motion_blur_shutter = .38; R.fps = 30; R.resolution_x, R.resolution_y = (2*round(k*scale/200) for k in (1920, 1080)); R.resolution_percentage = 100
        S.view_settings.view_transform = 'Standard'; S.view_settings.look = 'None'; R.image_settings.file_format = 'PNG'; R.image_settings.compression = 15; S.frame_start, S.frame_end = 0, N - 1

    def frame(s, f):
        S = s.S; S.frame_set(f); P = frame_lines(f, lambda L: s.set_labels(f, L)); s.set_lines(*P); s.set_swarm(f); s.set_motes(f); q = ripples(f)
        for k, (c, r, A, G, w, col) in enumerate(s.slots):
            x = q[k] if k < len(q) else (0, 0, 0, 0, 0, 1., WHITE); c.inputs[0].default_value, c.inputs[1].default_value = x[0], x[1]; w.default_value = 1/(16*x[5]); r.default_value = .5 - x[2]/(16*x[5]); A.default_value = x[3]*.32; G.default_value = x[4]; col.default_value = (*x[6], 1)
        a = 2*math.pi*f/N
        for ph, om, p0 in s.waves: ph.default_value = (p0 - om*f) % (2*math.pi)
        s.fogim.pixels.foreach_set(np.concatenate([fog(f, .16), np.ones((FH, FW, 1))], -1).astype(np.float32).ravel()); s.fogim.update()
        s.cd.lens = lens(f); d, fs = focus(f); s.cd.dof.focus_distance = d; s.cd.dof.aperture_fstop = fs; la = lamps(f)
        for i, c, col in s.casts:
            for k in range(3): c.inputs[k].default_value = la[i][0][k]
            col.default_value = (*la[i][1], 1)
        for i in range(6):
            hit = hits(i, f); s.act[i][1].default_value = 1 + .9*hit; s.act[i][2].default_value = (3.2 if i == 5 else 4.)*(1 + 1.3*hit); s.act[i][0].hide_render = i < 5 and sizes(i, f) < .01
        s.phase.default_value = 2*f/N; s.opal.default_value = 2.0*float(1 - sm(CLICK - 1, CLICK + 6, f) + sm(G1[0] - 4, FLASH + 14, f)); home = sum(LIN[i]*math.exp(-((f - G1[i])/7.)**2) for i in range(5)); s.act[5][3].default_value = (*(V(1, 1, 1) + home*2.), 1)
        g = s.gl[2]; e, pt = max([(math.exp(-since(f, CLICK)/7.)*.50, tip_you(CLICK)[0]), (math.exp(-since(f, FLASH)/7.)*.55, center()), (math.exp(-(f - SYNC)/6.)*.30 if f >= SYNC else 0, tip_you(SYNC)[0])] + [(math.exp(-(f - t)/3.)*.16, tip_at(i, t)) for i in range(5) for t in CLICKS[i] if 0 <= f - t < 12], key=lambda q: q[0]); g.inputs['Strength'].default_value = e if e > .012 else 0.; g.mute = e <= .012; uv = screen(pt, f); g.inputs['Sun Position'].default_value = (float(cl(uv[0])), float(cl(uv[1])))

def mathutils_v(p): from mathutils import Vector; return Vector((float(p[0]), float(p[1]), 0))

if __name__ == '__main__' and bpy:
    argv = sys.argv[sys.argv.index('--') + 1:]
    def opt(n, d):
        if n in argv: i = argv.index(n); v = argv[i + 1]; del argv[i:i + 2]; return type(d)(v)
        return d
    SPP, SCALE, PICK = opt('--spp', 64), opt('--scale', 100.), opt('--frames', ''); OUT = argv[0]; r = [int(x) for x in argv[1:]]
    todo = [int(x) for x in PICK.split(',')] if PICK else list(range(r[0] if r else 0, (r[1] if len(r) > 1 else r[0] if r else N - 1) + 1, r[2] if len(r) > 2 else 1))
    import time
    os.makedirs(OUT, exist_ok=True); t0 = time.time(); film = Film(SPP, SCALE); print(f'built in {time.time() - t0:.1f} s', flush=True); log = []
    for f in todo:
        t = time.time(); film.frame(f); u = time.time(); film.S.render.filepath = os.path.join(OUT, f'f_{f:04d}.png'); bpy.ops.render.render(write_still=True); log.append(f'{f}: {u - t:.2f}+{time.time() - u:.2f}')
    print('frames (prepare + render, s)', '  '.join(log))
