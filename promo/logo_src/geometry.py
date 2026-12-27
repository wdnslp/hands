"""hands: the one source of the mark's geometry. Run it to write mark.npz (3D meshes for scene.py); with the word small: mark_small.npz, the version for the 64 px icon.
Units: the arrow is about 1 long, its tip is at (0, 0), y goes up.

The palm is the classic Windows arrow (ref/scene_v1.py ARROW), made exactly symmetric: every edge lies on a multiple of 22.5 degrees.
The fingers: one width, one gap; they lean -11.25, 0, 11.25, 22.5 degrees, the thumb 45; all five tip centres lie on one circle (radius RC)
whose centre C is on the slanted edge of the arrow."""
import numpy as np, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
R2 = math.sqrt(2); A0 = math.radians(22.5)
ORANGE, PINK, VIOLET, BLUE, GREEN, WHITE = (255,122,0), (255,60,160), (150,95,255), (0,170,255), (40,225,90), (255,255,255)
NAMES = ['thumb', 'index', 'middle', 'ring', 'little', 'palm']; COLORS = [ORANGE, PINK, VIOLET, BLUE, GREEN, WHITE]
LEAN = (-11.25, 0., 11.25, 22.5); THUMB = 45.; C = (.245, -.245); RC = .50; GAP = .032; X0, X1 = 0., .64; THUMB_Y = -.60; SOFT = .022
CORE_F, CORE_P = .024, .022        # how deep the light sits inside the glass

def uv(u, v): return (u*math.sin(A0) + v*math.cos(A0), -u*math.cos(A0) + v*math.sin(A0))        # along and across the arrow's axis
SIDE, NOTCH, TAIL = .917, (.7342, .078), (1.046, .082); BARB = (SIDE*math.cos(A0), SIDE*math.sin(A0))
ARROW = [uv(0, 0), uv(*BARB), uv(*NOTCH), uv(*TAIL), uv(TAIL[0], -TAIL[1]), uv(NOTCH[0], -NOTCH[1]), uv(BARB[0], -BARB[1])]
ARROW_R = [.035, .035, .015, .04, .04, .015, .035]

# an outline is a closed list of pieces: ('L', p, q) or ('A', centre, r, a0, a1)
def rounded(pts, radii):
    k = len(pts); pts = [np.array(p, float) for p in pts]; arcs = []
    for i in range(k):
        a, b, c = pts[i-1], pts[i], pts[(i+1) % k]; u, v = (a-b)/np.linalg.norm(a-b), (c-b)/np.linalg.norm(c-b); r = radii[i]
        ang = math.acos(max(-1., min(1., float(u@v)))); d = r/math.tan(ang/2); cen = b + (u+v)/np.linalg.norm(u+v)*r/math.sin(ang/2)
        p, q = b + u*d, b + v*d; a0 = math.atan2(*(p-cen)[::-1]); a1 = a0 + (math.atan2(*(q-cen)[::-1]) - a0 + math.pi) % (2*math.pi) - math.pi
        arcs.append((p, q, ('A', cen, r, a0, a1)))
    out = []
    for i in range(k):
        out.append(arcs[i][2]); p, q = arcs[i][1], arcs[(i+1) % k][0]
        if np.linalg.norm(p-q) > 1e-9: out.append(('L', p, q))
    return out
def finger(L0, R0, lean, reach, soft=SOFT):
    "L0, R0: base corners on the cut line; lean in degrees from up to the right; the tip centre is 'reach' away from the middle of the base"
    a = math.radians(lean); d, s = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)]); L0, R0 = np.array(L0), np.array(R0)
    w = float((R0-L0)@s); c = (L0+R0)/2 + d*reach; ar = math.atan2(*s[::-1]); base = rounded([c + s*w/2, R0, L0, c - s*w/2], [1e-9, soft, soft, 1e-9])
    pcs = [p for p in base if not (p[0] == 'A' and p[2] < 1e-6)]; pcs = [p for p in pcs if not (p[0] == 'L' and np.allclose(p[1], c - s*w/2, atol=1e-6))]
    return [('A', c, w/2, ar + math.pi, ar)] + pcs, w, c
def reach_to_circle(m, d):
    e = np.array(m) - np.array(C); b = float(e@d); return -b + math.sqrt(b*b - float(e@e) + RC*RC)
def mark():
    "-> outlines (thumb, index, middle, ring, little, palm), finger width, tip centres"
    n = GAP/R2; cs = [(math.sin(math.radians(p)) + math.cos(math.radians(p)))/R2 for p in LEAN]; s, s1 = (X0-n)*R2, (X1-n)*R2
    w = ((s1-s) - sum(GAP/c for c in cs[1:]))/sum(1/c for c in cs); q = lambda t: np.array([t/R2 + n, -t/R2 + n]); F, T = [], []
    for i, (p, c) in enumerate(zip(LEAN, cs)):
        if i: s += GAP/c
        a = q(s); s += w/c; b = q(s); d = np.array([math.sin(math.radians(p)), math.cos(math.radians(p))]); o, _, t = finger(a, b, p, reach_to_circle((a+b)/2, d)); F.append(o); T.append(t)
    h = w/math.cos(math.radians(THUMB)); lo, hi = np.array([-GAP, THUMB_Y]), np.array([-GAP, THUMB_Y+h]); a = math.radians(-THUMB); d = np.array([math.sin(a), math.cos(a)])
    o, _, t = finger(lo, hi, -THUMB, reach_to_circle((lo+hi)/2, d))
    return [o] + F + [rounded(ARROW, ARROW_R)], w, [t] + T
def inset_poly(pts, radii, d, rmin=.006):
    "corner polygon (counter clockwise or clockwise) moved inwards by d -> outline"
    P = [np.array(p, float) for p in pts]; k = len(P); sg = 1 if area(np.array(P)) > 0 else -1; L = []
    for i in range(k): t = P[(i+1) % k] - P[i]; t /= np.linalg.norm(t); L.append((P[i] + sg*d*np.array([-t[1], t[0]]), t))
    Q, R = [], []
    for i in range(k):
        (p, t), (q, u) = L[i-1], L[i]; a = np.linalg.solve(np.array([t, -u]).T, q - p); Q.append(p + t*a[0]); convex = sg*(t[0]*u[1] - t[1]*u[0]) > 0; R.append(max(rmin, radii[i] - d) if convex else radii[i] + d)
    return Q, R
def inset_mark(df, dp):
    "the mark's outlines moved inwards: df for the fingers, dp for the palm (the cores of light inside the glass)"
    n = GAP/R2; O = []
    for i, (o, t) in enumerate(zip(*[mark()[j] for j in (0, 2)])):
        lean = -THUMB if i == 0 else LEAN[i-1]; a = math.radians(lean); dr, s = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)]); w = mark()[1]
        nb = np.array([-1., 0.]) if i == 0 else np.array([1., 1.])/R2                                      # the cut line: p.nb = GAP
        c, r = np.array(t), w/2 - df; hit = lambda p: p - dr*(float(p@nb) - GAP - df)/float(dr@nb); O.append(finger(hit(c - s*r), hit(c + s*r), lean, float(np.linalg.norm(c - (hit(c - s*r) + hit(c + s*r))/2)), max(.006, SOFT - df))[0])
    Q, R = inset_poly(ARROW, ARROW_R, dp); return O + [rounded(Q, R)]
def sample(o, ds=.002):
    pts = []
    for p in o:
        if p[0] == 'L': n = max(1, round(np.linalg.norm(p[2]-p[1])/ds)); pts += [p[1] + (p[2]-p[1])*j/n for j in range(n)]
        else: n = max(10, round(abs(p[4]-p[3])*p[2]/ds)); pts += [p[1] + p[2]*np.array([math.cos(t), math.sin(t)]) for t in np.linspace(p[3], p[4], n+1)[:-1]]
    P = np.array(pts); return P if area(P) > 0 else P[::-1]
def area(P): x, y = P.T; return .5*float(np.sum(x*np.roll(y, -1) - y*np.roll(x, -1)))
def bounds(os_): A = np.vstack([sample(o) for o in os_]); return A.min(0), A.max(0)

def inflate(P, h=.0048, rmax=1.):
    "P: one outline or a list of them (holes run the other way round)"
    """triangulate the inside of the outline P and solve the soap film: laplace(u) = -1, u = 0 on the edge. height = sqrt(2u): a round tube over a strip, no creases anywhere"""
    from scipy.spatial import Delaunay, cKDTree; from scipy.sparse import coo_matrix; from scipy.sparse.linalg import spsolve; from matplotlib.path import Path
    Ls = P if isinstance(P, list) else [P]; Ns = []
    for L in Ls: t = np.roll(L, -1, 0) - np.roll(L, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; Ns.append(np.c_[-t[:, 1], t[:, 0]])
    P, nin = np.vstack(Ls), np.vstack(Ns); rings = [r for r in (.00015, .0006, .0013, .0023, .0036, .0052, .0071, .0093, .0118, .0146) if r < rmax]
    lo, hi = P.min(0), P.max(0); gx, gy = np.meshgrid(np.arange(lo[0], hi[0], h), np.arange(lo[1], hi[1], h*.866)); gx[1::2] += h/2; G = np.c_[gx.ravel(), gy.ravel()]
    def inside(X): k = np.zeros(len(X), int); [np.add(k, Path(L).contains_points(X), out=k) for L in Ls]; return k % 2 == 1
    tr = cKDTree(P); pts = [P]
    for r in rings[:-1]: Q = P + nin*r; pts.append(Q[tr.query(Q)[0] > r*.97])                                 # drop points that ran into another edge
    G = G[inside(G)]; G = G[tr.query(G)[0] > rings[-1]]; V = np.vstack(pts + [G]); n0 = len(P)
    T = Delaunay(V).simplices; T = T[inside(V[T].mean(1))]
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; ar = .5*((b-a)[:, 0]*(c-a)[:, 1] - (b-a)[:, 1]*(c-a)[:, 0]); T[ar < 0] = T[ar < 0][:, ::-1]; keep = np.abs(ar) > 1e-10; T = T[keep]
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; ar = .5*((b-a)[:, 0]*(c-a)[:, 1] - (b-a)[:, 1]*(c-a)[:, 0]); E = [c-b, a-c, b-a]; I, J, K = [], [], []
    for i in range(3):
        for j in range(3): I.append(T[:, i]); J.append(T[:, j]); K.append((E[i]*E[j]).sum(1)/(4*ar))
    N = len(V); M = coo_matrix((np.concatenate(K), (np.concatenate(I), np.concatenate(J))), (N, N)).tocsr(); f = np.zeros(N); np.add.at(f, T.ravel(), np.repeat(ar/3, 3))
    u = np.zeros(N); fr = np.arange(n0, N); u[fr] = spsolve(M[fr][:, fr].tocsc(), f[fr]); return V, T, np.sqrt(np.maximum(0, 2*u)), n0

FONT = __import__('os').path.expandvars(r'%LOCALAPPDATA%\Microsoft\Windows\Fonts\Exo-VariableFont_wght.ttf')
def glyphs(text, weight=800, track=0., soft=.013, px=1600):
    """letters of Exo (SIL Open Font License 1.1) as outlines, 1 unit = 1 em, corners softened by 'soft' em (blur and threshold: straight edges stay where they are)
    -> list of lists of outlines, positions included"""
    from fontTools.ttLib import TTFont; from fontTools.varLib.instancer import instantiateVariableFont; from fontTools.pens.recordingPen import DecomposingRecordingPen
    import cv2; from skimage.measure import find_contours
    f = instantiateVariableFont(TTFont(FONT), {'wght': weight}); gs = f.getGlyphSet(); cm = f.getBestCmap(); U = f['head'].unitsPerEm; out = []; x = 0.
    for ch in text:
        g = cm[ord(ch)]; pen = DecomposingRecordingPen(gs); gs[g].draw(pen); loops = []; cur = []
        for op, a in pen.value:
            if op == 'moveTo': cur = [np.array(a[0], float)]
            elif op == 'lineTo': cur.append(np.array(a[0], float))
            elif op == 'qCurveTo':
                p0 = cur[-1]; q = [np.array(p, float) for p in a]
                for i in range(len(q)-1):
                    c = q[i]; e = q[i+1] if i == len(q)-2 else (q[i]+q[i+1])/2; cur += [(1-t)**2*p0 + 2*t*(1-t)*c + t*t*e for t in np.linspace(0, 1, 13)[1:]]; p0 = e
            elif op in ('closePath', 'endPath'): loops.append(np.array(cur)/U)
        if loops:
            A = np.vstack(loops); lo = A.min(0) - .1; hi = A.max(0) + .1; W, H = np.ceil((hi-lo)*px).astype(int)
            tot = np.zeros((H*4, W*4), np.int8)
            for L in loops: k = np.zeros((H*4, W*4), np.uint8); cv2.fillPoly(k, [np.round(((L-lo)*px*4 - .5)*256).astype(np.int32)], 1, 8, 8); tot += k.astype(np.int8)*(1 if area(L) < 0 else -1)
            s = cv2.resize((tot > 0).astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)
            if soft: s = cv2.GaussianBlur(s, (0, 0), soft*px)
            res = []
            for c in find_contours(s, .5):
                c = c[:-1, ::-1]; c = (c + .5)/px + lo; d = np.r_[0, np.cumsum(np.linalg.norm(np.roll(c, -1, 0) - c, axis=1))]; n = max(24, int(d[-1]/.0022)); C2 = np.vstack([c, c[:1]]); t = np.linspace(0, d[-1], n, endpoint=False); c = np.c_[np.interp(t, d, C2[:, 0]), np.interp(t, d, C2[:, 1])]
                for _ in range(3): c = (np.roll(c, 1, 0) + 2*c + np.roll(c, -1, 0))/4
                res.append(c)
            big = max(res, key=lambda c: abs(area(c))); res = [c if (area(c) > 0) == (c is big) else c[::-1] for c in res]; out.append([c + np.array([x, 0]) for c in res])
        x += f['hmtx'][g][0]/U + track
    return out

def svg_path(o, X):
    "exact path with true arcs; X maps a point to the page, k is its scale"
    k = X.k; s = ''
    for i, p in enumerate(o):
        if p[0] == 'L': a, b = p[1], p[2]
        else: a, b = (p[1] + p[2]*np.array([math.cos(t), math.sin(t)]) for t in (p[3], p[4]))
        if i == 0: s += 'M%.2f %.2f' % X(a)
        s += 'L%.2f %.2f' % X(b) if p[0] == 'L' else 'A%.2f %.2f 0 %d %d %.2f %.2f' % (p[2]*k, p[2]*k, abs(p[4]-p[3]) > math.pi + 1e-6, p[4] < p[3], *X(b))
    return s + 'Z'

def build(core_f=CORE_F, core_p=CORE_P):
    "all meshes for scene.py"
    O, w, tips = mark(); lo, hi = bounds(O); D = dict(tips=np.array(tips), width=w, colors=np.array(COLORS), lo=lo, hi=hi)
    def put(k, P, h=.0048): V, T, H, n0 = inflate(P, h); D.update({k+'_v': V, k+'_t': T, k+'_h': H, k+'_n': n0, k+'_p': np.vstack(P) if isinstance(P, list) else P}); print(f'  {k}: {len(V)} points, {len(T)} triangles, height {H.max():.4f}')
    for n, o in zip(NAMES, O): put(n, sample(o))
    for n, o in zip(NAMES, inset_mark(core_f, core_p)): put(n+'core', sample(o))
    put('cursor', sample(rounded(ARROW, ARROW_R)), .008); Q, R = inset_poly(ARROW, ARROW_R, .040); put('cursorcore', sample(rounded(Q, R)), .008)
    for i, ls in enumerate(glyphs(WORD, 800, -.012)): put(f'letter{i}', ls, .0065)
    return D
WORD = 'hands'
if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['small']: GAP, X0, X1 = .042, -.005, .655; np.savez_compressed(os.path.join(HERE, 'mark_small.npz'), **{k: v for k, v in build(.012, .014).items() if 'letter' not in k})      # wider gaps, more light in the glass
    else:
        O, w, tips = mark(); lo, hi = bounds(O); print('finger width %.4f' % w, 'bounds', lo.round(3), hi.round(3), 'size', (hi-lo).round(3))
        for t in tips: print('  tip', t.round(3), 'distance to C %.4f' % np.linalg.norm(t - np.array(C)))
        np.savez_compressed(os.path.join(HERE, 'mark.npz'), **build())
