# hands: the logo tile and the cover in 3D (Blender 5.2, Cycles). Geometry comes from mark.npz (python geometry.py), the grade is done by post.py.
# python U:/many-hands-studio/render.py U:/many-hands-studio/logo/scene.py logo|cover OUT.npy [--res 2048] [--spp 256] [--seed 0] [--crop x0,y0,x1,y1] [--any-name-below value]
# The result is linear light in a numpy file: nothing is clipped, several files with different seeds can be averaged.
import bpy, math, os, sys, numpy as np
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index('--') + 1:]; KIND, OUT = argv[0], os.path.abspath(argv[1]); argv = argv[2:]; COVER = KIND == 'cover'
class P:                                                       # every number that was tuned by eye
    res, spp, seed, crop, mark = (2560 if COVER else 2048), 256, 0, '', ''
    scale, zm, lift = 1.07, .125, 10.                          # size of the mark, height over the tile, how far the finger tips come forward (degrees)
    tint, ior, edge, edgep, gr = .35, 1.45, .9, 5., 0.          # finger glass: colour, refraction, neon line at its rim and how thin it is, roughness
    base, tip, low, hote, hot, hotw = .55, 1.15, .8, 1.35, .7, .5   # light inside: at the palm, at the tip, at its sides, in its middle line, hue shift there, width of that line
    spill, gspill, pspill = 48., 2., 5.                        # how much stronger than for the camera the light falls on other things: fingers, in reflections, palm
    pt, pp, pb, pg0, pg1, keyp = .16, 2.2, .06, .80, .60, 2.1  # palm: thickness, roundness, underside, own light at the tip and at the tail, key light
    alb, rough, coat, coatr = .02, .30, .4, .28                # tile
    rim, rimz, rimw = .6, .35, .18                             # coloured light in the edge of the tile
    strip, shine, shr, sw, softl = 1., 1., 1., .55, .9          # soft boxes, the long ones seen only in the mark (shr: the right one), their width, softness of their edges
    world, dist = .35, 4.5
    yaw, pitch, mx, my = 0., 0., -1.185, .015                    # cover: turn and place of the mark
    em, wx, wy, lt, lz = .745, -.410, -.040, .13, .10            # cover: letters: size, left end, base line, thickness, height over the wall
    cs, cz, press, ck = .335, .235, 14., 1.                     # cover: cursors: size, height, tilt, strength
    emboss, esize, epx, epy, ealb, erough, eshift = .35, .098, .25, .18, 2.4, .3, .017   # cover: the pattern of small arrows in the wall: height, size, pitch, colour, gloss
    fstop, foc = 0., .16                                       # cover: lens opening (diameter), what is sharp (height over the wall)
    lspill, lg0, lg1, lown, lkey = 60., .46, .40, 1., 1.6    # light of the cursors on the letters; the letters' own light at the top, at the foot, onto the wall; their key light
while argv: k = argv.pop(0)[2:]; v = argv.pop(0); setattr(P, k, type(getattr(P, k))(v))

D = np.load(P.mark or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mark.npz'))
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; C = S.collection
def lin(c): return tuple((v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4) for v in (x/255 for x in c))
NAMES = ['thumb', 'index', 'middle', 'ring', 'little', 'palm']; COL = {n: lin(tuple(int(v) for v in c)) for n, c in zip(NAMES, D['colors'])}
HOT = {k: lin(v) for k, v in dict(thumb=(255, 172, 48), index=(255, 120, 196), middle=(186, 146, 255), ring=(84, 206, 255), little=(128, 255, 142)).items()}
MID = (D['lo'] + D['hi'])/2; TIPS = D['tips'] - MID

# ---------- meshes ----------
def soft(T, p): return lambda h: T*h/(h**p + T**p)**(1/p)      # round edge that flattens to the thickness T
def shape(key, mat, top=lambda h: h, under=None, s=None, up=None, k=1., z=0., org=(0, 0), name=None):
    "inflated outline; s: value along the shape for the shader; up: (foot, direction) lifts it by P.lift around its foot"
    V, T, H, n0 = D[key+'_v'] - np.array(org), D[key+'_t'], D[key+'_h'], int(D[key+'_n']); N = len(V)
    A = np.vstack([np.c_[V, top(H)], np.c_[V[n0:], -(under or top)(H)[n0:]]]); m = np.arange(N); m[n0:] = np.arange(N, N + N - n0); F = np.vstack([T, m[T][:, ::-1]]); flat = A[:, :2].copy()
    if up is not None: foot, d = up; al = (A[:, :2] - foot)@d; t = math.radians(P.lift); A[:, :2] += d*((al*math.cos(t) - A[:, 2]*math.sin(t)) - al)[:, None]; A[:, 2] = al*math.sin(t) + A[:, 2]*math.cos(t)
    me = bpy.data.meshes.new(name or key); me.from_pydata((A*k + np.array([0, 0, z])).tolist(), [], F.tolist()); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    if s is not None: me.attributes.new('s', 'FLOAT', 'POINT').data.foreach_set('value', np.clip(s(flat), 0, 1).astype(np.float32))
    me.update(); o = bpy.data.objects.new(name or key, me); me.materials.append(mat); C.objects.link(o); return o
def squircle(half, n=5., k=720): t = np.linspace(0, 2*math.pi, k, endpoint=False); c, s = np.cos(t), np.sin(t); return np.c_[np.sign(c)*np.abs(c)**(2/n), np.sign(s)*np.abs(s)**(2/n)]*half
def slab(half, bev, depth, mat):
    "the tile: flat top at z = 0, round edge"
    Q = squircle(half); t = np.roll(Q, -1, 0) - np.roll(Q, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; nin = np.c_[-t[:, 1], t[:, 0]]; n = len(Q); q = 18
    prof = [(bev*1.01, 0.)] + [(bev*(1-math.sin(math.pi/2*j/q)), -bev*(1-math.cos(math.pi/2*j/q))) for j in range(q+1)] + [(0, -depth)]
    V = np.vstack([np.c_[Q + nin*i, np.full(n, z)] for i, z in prof]); F = [list(range(n))]
    for r in range(len(prof)-1): F += [[r*n+i, (r+1)*n+i, (r+1)*n+(i+1) % n, r*n+(i+1) % n] for i in range(n)]
    me = bpy.data.meshes.new('tile'); me.from_pydata(V.tolist(), [], F + [list(range(len(V)-n, len(V)))[::-1]]); me.update()
    for p in me.polygons: p.use_smooth = len(p.vertices) == 4
    o = bpy.data.objects.new('tile', me); me.materials.append(mat); C.objects.link(o); return o, V

# ---------- materials ----------
class M:
    def __init__(s, name, **k):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes['Principled BSDF']; s.lp = None
        for a, v in k.items(): s.b.inputs[a.replace('_', ' ')].default_value = v
    def n(s, typ, **k):
        x = s.t.nodes.new(typ)
        for a, v in k.items(): setattr(x, a, v)
        return x
    def link(s, a, b): s.t.links.new(a, b)
    def op(s, op, a, b=0.):
        x = s.n('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: s.link(v, x.inputs[i])
        return x.outputs[0]
    def facing(s): l = s.n('ShaderNodeLayerWeight'); l.inputs['Blend'].default_value = .5; return l.outputs['Facing']
    def light(s, strength, colour, spill):
        "emission: the camera sees 'strength', other surfaces get 'spill' times more"
        l = s.n('ShaderNodeLightPath').outputs; refl = s.op('MULTIPLY', l['Is Glossy Ray'], s.op('SUBTRACT', 1., l['Is Transmission Ray']))
        k = s.op('ADD', 1., s.op('ADD', s.op('MULTIPLY', l['Is Diffuse Ray'], spill-1), s.op('MULTIPLY', refl, P.gspill-1))); s.link(s.op('MULTIPLY', strength, k), s.b.inputs['Emission Strength'])
        if isinstance(colour, tuple): s.b.inputs['Emission Color'].default_value = (*colour[:3], 1)
        else: s.link(colour, s.b.inputs['Emission Color'])
        return s.m
    def ramp(s, a, b): at = s.n('ShaderNodeAttribute', attribute_name='s'); r = s.n('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'EASE'; e = r.color_ramp.elements; e[0].color, e[1].color = (*a, 1), (*b, 1); s.link(at.outputs['Fac'], r.inputs[0]); return r.outputs[0]
def glass(n):
    c = COL[n]; m = M(n+' glass', Base_Color=(*(1-P.tint*(1-v) for v in c), 1), Roughness=P.gr, Transmission_Weight=1., IOR=P.ior); m.b.inputs['Emission Color'].default_value = (*c, 1)
    m.link(m.op('MULTIPLY', m.op('MULTIPLY', m.op('POWER', m.facing(), P.edgep), P.edge), m.n('ShaderNodeLightPath').outputs['Is Camera Ray']), m.b.inputs['Emission Strength']); return m.m
def core(n, spill, k=1.):
    "the light inside: brighter to the tip, brightest in the middle line, where the hue also moves to its hot neighbour"
    m = M(n+' light', Base_Color=(0, 0, 0, 1), Roughness=.5, Specular_IOR_Level=0.); hot = m.n('ShaderNodeMapRange', interpolation_type='SMOOTHERSTEP'); m.link(m.facing(), hot.inputs['Value'])
    for a, v in (('From Min', .02), ('From Max', P.hotw), ('To Min', 1.), ('To Max', 0.)): hot.inputs[a].default_value = v
    mx = m.n('ShaderNodeMix', data_type='RGBA'); mx.inputs['A'].default_value = (*COL[n], 1); mx.inputs['B'].default_value = (*(v + (w-v)*P.hot for v, w in zip(COL[n], HOT[n])), 1); m.link(hot.outputs[0], mx.inputs['Factor'])
    s = m.op('ADD', P.low, m.op('MULTIPLY', hot.outputs[0], P.hote - P.low)); return m.light(m.op('MULTIPLY', m.op('MULTIPLY', m.ramp((P.base,)*3, (P.tip,)*3), s), k), mx.outputs['Result'], spill)
def white(name, a, b, spill):
    m = M(name, Base_Color=(.93, .94, 1., 1), Roughness=.35, Coat_Weight=1., Coat_Roughness=.03); return m.light(1., m.ramp((a, a, a), (b*.93, b*.94, b*1.10)), spill)

# ---------- light ----------
def only(o, things): c = bpy.data.collections.new('only'); [c.objects.link(x) for x in things]; o.light_linking.receiver_collection = c; return o
def area(loc, at, sx, sy, e, c=(1, 1, 1), glossy=True, diffuse=True):
    "soft box whose edges fade out, so its reflections have no hard border"
    d = bpy.data.lights.new('a', 'AREA'); d.shape = 'RECTANGLE'; d.size, d.size_y = sx, sy; d.energy = e; d.color = c; o = bpy.data.objects.new('a', d); C.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = glossy; o.visible_diffuse = diffuse; o.visible_camera = False
    d.use_nodes = True; t = d.node_tree; em = next(n for n in t.nodes if n.type == 'EMISSION'); sp = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(t.nodes.new('ShaderNodeNewGeometry').outputs['Parametric'], sp.inputs[0]); fac = 1.6
    def mth(op, a, b=0.):
        x = t.nodes.new('ShaderNodeMath'); x.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, float): x.inputs[i].default_value = v
            else: t.links.new(v, x.inputs[i])
        return x.outputs[0]
    for ax in ('X', 'Y'):
        r = t.nodes.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHERSTEP'; t.links.new(mth('ABSOLUTE', mth('SUBTRACT', sp.outputs[ax], .5)), r.inputs['Value'])
        for a, v in (('From Min', .5 - P.softl/2), ('From Max', .5), ('To Min', 1.), ('To Max', 0.)): r.inputs[a].default_value = v
        fac = mth('MULTIPLY', fac, r.outputs[0])
    t.links.new(fac, em.inputs['Strength']); return o

# ---------- the mark ----------
def make_mark():
    G = []
    for i, n in enumerate(NAMES[:-1]):
        Q = D[n+'_p'] - MID; t = TIPS[i]; foot = Q[np.argsort(-np.linalg.norm(Q - t, axis=1))[:60]].mean(0); d = (t - foot)/np.linalg.norm(t - foot); L = float((t - foot)@d)
        g = shape(n, glass(n), up=(foot, d), k=P.scale, z=P.zm, org=MID); g.visible_diffuse = g.visible_shadow = False
        G += [g, shape(n+'core', core(n, P.spill), up=(foot, d), k=P.scale, z=P.zm, org=MID, s=lambda X, foot=foot, d=d, L=L: ((X - foot)@d)/(L + .05))]
    a = math.radians(35); ax = np.array([math.sin(a), -math.cos(a)])
    palm = shape('palm', white('palm', P.pg0, P.pg1, P.pspill), soft(P.pt, P.pp), soft(P.pb, P.pp), lambda X: ((X + MID)@ax)/1.02, k=P.scale, z=P.zm + .02, org=MID); return G + [palm], palm
mark, palm = make_mark(); mark_lights = []
key = area((-2.2, 2.4, 2.6), (0, 0, .1), 1.6, 1.6, 60*P.keyp, (1, .99, .97), glossy=False); mark_lights.append(key)
floor = M('tile', Base_Color=(P.alb*.8, P.alb*.85, P.alb*1.5, 1), Roughness=P.rough, Coat_Weight=P.coat, Coat_Roughness=P.coatr)
wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes.get('Background') or wd.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value = (.05, .06, .12, 1); bg.inputs[1].default_value = P.world
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); C.objects.link(cam); S.camera = cam; cd.sensor_width = 36
only(key, [palm]); shine = [area((-3.2, 1.0, 2.9), (0, .4, 0), P.sw, 5.2, 130*P.shine, (.95, .97, 1), diffuse=False), area((3.4, .2, 1.4), (0, .2, 0), P.sw*.75, 5.2, 70*P.shine*P.shr, (.9, .93, 1), diffuse=False)]
only(shine[0], mark); only(shine[1], [palm]); mark_lights += shine          # the right one would only make specks in the glass

if not COVER:
    area((-1.8, 2.6, 3.0), (0, 0, 0), 2.2, .7, 14*P.strip, (.85, .9, 1)); area((-3.4, .9, 2.6), (0, .5, 0), .55, 4.2, 26*P.strip, (.92, .95, 1)); area((3.6, .4, 1.5), (0, .3, 0), .3, 4.6, 14*P.strip, (.85, .9, 1))
    tile, V = slab(.98, .05, .25, floor.m)
    # light of the fingers that travels through the slab and leaves at its edge
    col = np.zeros((len(V), 4), np.float32); col[:, 3] = 1
    for i, n in enumerate(NAMES[:-1]): col[:, :3] += np.array(COL[n], np.float32)[None]*np.exp(-((V[:, :2] - TIPS[i]*P.scale)**2).sum(1)/.42)[:, None]
    q = np.exp(-((np.clip(-V[:, 2]/.05, 0, 1) - P.rimz)/P.rimw)**2); q[V[:, 2] > -1e-5] = 0; col[:, :3] *= q[:, None]; tile.data.attributes.new('rim', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', col.ravel())
    at = floor.n('ShaderNodeAttribute', attribute_name='rim'); floor.link(at.outputs['Color'], floor.b.inputs['Emission Color']); floor.b.inputs['Emission Strength'].default_value = P.rim
    RX = RY = P.res; cd.lens = 36/(2*1.0/P.dist); cam.location = (0, 0, P.dist)
else:
    # one long wall instead of the tile: the mark on the left, the word on the right, a cursor of its own colour on every letter
    root = bpy.data.objects.new('mark', None); C.objects.link(root)
    for o in mark + mark_lights: o.parent = root
    root.location = (P.mx, P.my, 0); root.rotation_euler = (math.radians(P.pitch), math.radians(P.yaw), 0)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0)); wall = bpy.context.object; wall.data.materials.append(floor.m)
    x0 = float(D['letter0_v'][:, 0].min()); letters = []; W1 = float(D['letter4_v'][:, 0].max())
    for i in range(5): letters.append(shape(f'letter{i}', white(f'letter {i}', P.lg0, P.lg1, P.lown), soft(P.lt, P.pp), soft(.05, P.pp), lambda X: ((X[:, 0] - x0)/(W1 - x0)*.35 + (.76 - X[:, 1])/.76*.65), k=P.em, z=P.lz, org=(x0, 0)))
    for o in letters: o.location = (P.wx, P.wy, 0)
    cx = P.wx + (W1 - x0)*P.em/2; only(area((cx - 2.4, 2.6, 3.4), (cx, .2, .1), 2.4, 1.6, 95*P.lkey, (1, .99, .97), glossy=False), letters)
    HITS = [(.50, .155), (1.045, .150), (1.625, .155), (2.195, .150), (2.70, .175)]; cur = []
    for i, n in enumerate(NAMES[:-1]):
        hx, hy = HITS[i]; g = shape('cursor', glass(n), soft(.13, 2.2), soft(.07, 2.2), k=P.cs, name=f'cursor {n}'); g.visible_diffuse = g.visible_shadow = False
        c = shape('cursorcore', core(n, P.lspill, P.ck), soft(.085, 2.2), soft(.045, 2.2), lambda X: 1 - np.linalg.norm(X, axis=1), k=P.cs, name=f'cursor light {n}')
        for o in (g, c): o.location = (P.wx + (hx - x0)*P.em, P.wy + hy*P.em, P.cz); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Matrix.Rotation(-math.radians(P.press), 4, Vector((math.cos(math.radians(22.5)), math.sin(math.radians(22.5)), 0))).to_quaternion()      # the tip is down on the letter, the tail is up
        cur += [g, c]
    s2 = [area((cx - 3.4, 1.0, 2.9), (cx, .2, 0), P.sw, 5.2, 110*P.shine, (.95, .97, 1), diffuse=False), area((cx + 3.6, .2, 1.6), (cx, .1, 0), P.sw*.75, 5.2, 60*P.shine*P.shr, (.9, .93, 1), diffuse=False)]; only(s2[0], letters + cur); only(s2[1], letters)
    area((0, 3.2, 3.6), (0, 0, 0), 5.5, 1.2, 40*P.strip, (.55, .62, 1))
    if P.emboss:
        # tiny arrows pressed out of the wall, black on black: only the coloured light makes them visible
        em_m = M('emboss', Base_Color=(P.alb*P.ealb*.8, P.alb*P.ealb*.85, P.alb*P.ealb*1.5, 1), Roughness=P.erough, Coat_Weight=P.coat, Coat_Roughness=.12); first = None; ni, nj = int(4.9/P.epx), int(2.9/P.epy)
        for j in range(-nj//2, nj//2 + 1):
            for i in range(-ni//2, ni//2 + 1):
                if first is None: first = o = shape('cursor', em_m.m, soft(.16, 3.), soft(.02, 3.), k=P.esize, name='emboss')
                else: o = bpy.data.objects.new('emboss', first.data); C.objects.link(o)
                o.scale = (1, 1, P.emboss); o.location = ((i + .5*(j % 2))*P.epx - .33*P.esize, j*P.epy + P.eshift, 0)
    if P.fstop: cd.dof.use_dof = True; cd.dof.focus_distance = 9. - P.foc
    RX, RY = P.res, P.res//2; WID = 4.076; DC = 9.; cd.lens = 36/(WID/DC); cam.location = (0, 0, DC)
    if P.fstop: cd.dof.aperture_fstop = cd.lens/1000/P.fstop*1.

# ---------- render ----------
R = S.render; R.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
for d in pr.devices: d.use = d.type == 'OPTIX'
cy = S.cycles; cy.device = 'GPU'; cy.samples = P.spp; cy.seed = P.seed; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.adaptive_threshold = .01; cy.max_bounces = 14; cy.transmission_bounces = 12; cy.glossy_bounces = 6; cy.sample_clamp_indirect = 8
cy.caustics_refractive = True; cy.caustics_reflective = False; cy.blur_glossy = .3
if P.crop: x0, y0, x1, y1 = (float(v) for v in P.crop.split(',')); R.use_border = R.use_crop_to_border = True; R.border_min_x, R.border_max_x, R.border_min_y, R.border_max_y = x0, x1, 1-y1, 1-y0
R.film_transparent = True; R.resolution_x, R.resolution_y = RX, RY; R.resolution_percentage = 100; S.view_settings.view_transform = 'Standard'
R.image_settings.file_format = 'OPEN_EXR'; R.image_settings.color_depth = '32'; R.filepath = OUT + '.exr'; bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(OUT + '.exr'); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); np.save(OUT, a.reshape(h, w, 4)[::-1].astype(np.float32)); os.remove(OUT + '.exr')

if COVER:                                                      # where things are on the 1280 x 640 page
    from bpy_extras.object_utils import world_to_camera_view as view; bpy.context.view_layer.update()
    def box(os_): q = np.array([view(S, cam, o.matrix_world @ v.co)[:2] for o in os_ for v in list(o.data.vertices)[::7]]); return ' '.join('%.1f' % v for v in (q[:, 0].min()*1280, (1-q[:, 1].max())*640, q[:, 0].max()*1280, (1-q[:, 1].min())*640))
    print('BOX mark', box(mark)); print('BOX word', box(letters)); print('BOX cursors', box(cur)); [print(f'BOX letter {i}', box([o])) for i, o in enumerate(letters)]
