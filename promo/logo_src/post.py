"""Grade of the linear renders: bloom, tone curve that keeps the hue, exact edge of the tile, tagline of the cover.
python post.py logo OUT.png pass1.npy [pass2.npy ...]      -> 1024 x 1024, corners transparent
python post.py cover OUT.png pass1.npy [pass2.npy ...]     -> 1280 x 640
All passes are averaged (render them with different --seed)."""
import numpy as np, cv2, sys, os
from PIL import Image, ImageDraw, ImageFont
FONT = __import__('os').path.expandvars(r'%LOCALAPPDATA%\Microsoft\Windows\Fonts\Exo-VariableFont_wght.ttf'); TAGLINE = 'Every agent gets its own mouse'
def enc(x): x = np.clip(x, 0, 1); return np.where(x <= .0031308, x*12.92, 1.055*np.power(x, 1/2.4) - .055)
def dec(x): return np.where(x <= .04045, x/12.92, ((x+.055)/1.055)**2.4)
def bloom(a, unit, k=.13, thr=.45, white=.22, levels=6):
    "unit: size of the smallest glow in pixels; colour glows, white hardly does: it stays crisp"
    m = a.max(-1, keepdims=True); sat = (m - a.min(-1, keepdims=True))/np.maximum(m, 1e-6); b = np.maximum(0, a - thr)*(white + (1-white)*np.clip(sat*1.6, 0, 1)); b = np.minimum(b, 3.); o = np.zeros_like(a); small = b; f = 1
    for i in range(levels):
        s = unit*2**i/f
        while s > 6: small = cv2.resize(small, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); f *= 2; s /= 2
        o += cv2.resize(cv2.GaussianBlur(small, (0, 0), s, borderType=cv2.BORDER_CONSTANT), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_CUBIC)*.88**i
    return a + np.maximum(0, o)*k
def tone(x, knee=.80):
    "the brightest channel is rolled off, the others follow it, so orange stays orange; only very strong light goes to white"
    m = np.maximum(x.max(-1, keepdims=True), 1e-6); y = np.where(m < knee, m, knee + (1-knee)*(1-np.exp(-(m-knee)/(1-knee)))); w = np.clip((m-1.15)/9, 0, 1); return (x/m*(1-w) + w)*y
def grade(a, unit): return tone(bloom(a, unit))
def tile_mask(n, half=.98, dist=4.5, bev=.05, m=5., ss=8):
    x = (np.arange(n*ss)+.5)/(n*ss)*2 - 1; h = half*dist/(dist+bev) - .0015; u = np.abs(x/h)**m; return np.mean([cv2.resize((u[None, :] + u[i::ss, None] < 1).astype(np.float32), (n, n), interpolation=cv2.INTER_AREA) for i in range(ss)], 0)
def passes(fs): return np.mean([np.load(f).astype(np.float64) for f in fs], 0).astype(np.float32)
def to8(x, seed=1): r = np.random.default_rng(seed); return np.clip(x*255 + r.random(x.shape) - .5 + .0, 0, 255).round().astype(np.uint8)       # a little noise instead of bands in the dark
def text(size, weight, s, k=4, track=0.):
    "antialiased text as a mask, k times oversampled"
    ft = ImageFont.truetype(FONT, int(round(size*k))); ft.set_variation_by_axes([weight]); xs, x = [], 0.
    for i, c in enumerate(s): xs.append(x); x = ft.getlength(s[:i+1]) + track*size*k*(i+1)
    asc, dsc = ft.getmetrics(); im = Image.new('L', (int(x)+8*k, asc+dsc), 0); d = ImageDraw.Draw(im)
    for c, q in zip(s, xs): d.text((q, 0), c, fill=255, font=ft)
    return np.asarray(im, np.float32)/255, asc
def put(img, mask, asc, x, y, k, col, a=1.):
    "x: left edge, y: base line, in pixels of img"
    h, w = img.shape[:2]; M = np.array([[1/k, 0, x], [0, 1/k, y - asc/k]], np.float32); pad = cv2.warpAffine(mask, np.array([[1/k*4, 0, x*4], [0, 1/k*4, (y - asc/k)*4]], np.float32), (w*4, h*4), flags=cv2.INTER_LINEAR); m = cv2.resize(pad, (w, h), interpolation=cv2.INTER_AREA)[..., None]*a
    return img*(1-m) + np.array(col, np.float32)*m
def logo(fs, n=1024):
    a = passes(fs)[..., :3]; g = grade(a, a.shape[0]/512*2.2); g = cv2.resize(g, (n, n), interpolation=cv2.INTER_AREA) if g.shape[0] != n else g; m = tile_mask(n); return np.dstack([to8(enc(g)), np.round(m*255).astype(np.uint8)])
def cover(fs, tag=(509, 482, 43.6, 0.)):
    a = passes(fs)[..., :3]; w = a.shape[1]; g = grade(a, w/1280*2.6); g = cv2.resize(g, (1280, 640), interpolation=cv2.INTER_AREA) if w != 1280 else g; g = enc(g).astype(np.float32); x, y, size, track = tag; m, asc = text(size, 500, TAGLINE, 4, track); return to8(put(g, m, asc, x, y, 4, (.80, .83, .94)))
if __name__ == '__main__':
    kind, out, fs = sys.argv[1], sys.argv[2], sys.argv[3:]; tag = None
    if fs[0].startswith('tag='): tag = tuple(float(v) for v in fs.pop(0)[4:].split(','))
    r = logo(fs) if kind == 'logo' else cover(fs, tag) if tag else cover(fs); Image.fromarray(r).save(out, optimize=True); print(out, r.shape)
