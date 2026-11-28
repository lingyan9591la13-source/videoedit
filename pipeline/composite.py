"""Final compositor (revision 2).
usage: composite.py <master: og|eye> <f0> <f1> <out.mp4>
Per output frame:
  single shot  -> wall-track stabilisation · roll-corrected virtual camera (inside the original frame only) · per-shot colour
                  match · subtle relight -> back-layer type re-occluded by the person matte -> front-layer type -> UI (captions)
  transition   -> both elements (shots and/or chapter slides) placed by the slide-push geometry from vcam.json, soft shadow,
                  directional motion blur (180° shutter) -> UI on top.
"""
import os, sys, json, math, subprocess, numpy as np, cv2
from scipy.ndimage import gaussian_filter1d
sys.path.insert(0, os.path.dirname(__file__))
from segments import SEGS, decode_cmd
SCR = os.environ['SCR']; W = f'{SCR}/work'; GFX = f'{W}/gfx'
VC = json.load(open(f'{W}/vcam.json')); L = json.load(open(f'{W}/layout.json'))
SHOTS = {s['id']: s for s in L['shots']}
FB = 1920 * 1080
cv2.setNumThreads(2)

# ---------- colour: per-shot match (work/shotmatch.json) with the per-take white balance as fallback ----------
WB = {'C138': (1, 1, 1), 'C139': (1, 1, 1), 'C140': (1, 1, 1), 'C142': (0.989, 1.0, 1.0075), 'C141': (0.982, 1.0, 1.014)}
MATCH = json.load(open(f'{W}/shotmatch.json')) if os.path.exists(f'{W}/shotmatch.json') else {}
def make_lut(gains):
    """white-balance/exposure gains + shadow fill (lifts only the deepest tones) as one 3-channel LUT (gains in linear light)."""
    v = np.arange(256, dtype=np.float32) / 255
    out = []
    for g in gains:
        x = np.clip((v ** 2.2 * g) ** (1 / 2.2), 0, 1); x = x + .045 * (1 - x) ** 5
        out.append(np.clip(x * 255 + .5, 0, 255).astype(np.uint8))
    return np.stack(out, 1).reshape(256, 1, 3)
_luts = {}
def lut_for(pid):
    if pid not in _luts:
        g = MATCH.get(pid, {}).get('gains')
        if g is None:
            w = WB[SEGS[SHOTS[pid]['seg']]['clip']]; g = [c ** 2.2 for c in w]
        _luts[pid] = make_lut(g)
    return _luts[pid]

# ---------- camera smoothing (per piece, so motion outside a piece never leaks in) ----------
_prange = {}
for _fr in VC['frames']:
    for e in _fr['el']:
        if e[0] == 'shot':
            r = _prange.setdefault(e[1], [10 ** 9, -1]); r[0] = min(r[0], e[3]); r[1] = max(r[1], e[3])
LOCK = {'S01a': 1.70}            # intro: lock the smoothed camera until her settle after pressing record (source s)
_cam = {}
def cam(seg, pid):
    if pid in _cam: return _cam[pid]
    P = np.load(f'{W}/cam/{seg}.npy')
    k0, k1 = _prange[pid]; k0 = max(0, k0); k1 = min(len(P) - 1, k1)
    a, b, tx, ty = P[k0:k1 + 1].T
    ls, ang = np.log(np.hypot(a, b)), np.unwrap(np.arctan2(b, a))
    S = [gaussian_filter1d(v, 72.0, mode='nearest') for v in (ls, ang, tx, ty)]
    if pid in LOCK:
        kl = int((LOCK[pid] - SEGS[seg]['vin']) * 60) - k0
        if kl > 0:
            for sv in S: sv[:kl] = sv[kl]
    C = P.astype(np.float64).copy()
    C[k0:k1 + 1] = np.stack([np.exp(S[0]) * np.cos(S[1]), np.exp(S[0]) * np.sin(S[1]), S[2], S[3]], 1)
    _cam[pid] = (P, C)
    return _cam[pid]
def sim(p):
    a, b, tx, ty = p
    return np.array([[a, -b, tx], [b, a, ty], [0, 0, 1]], np.float64)
def place_m(ox, sc, oy=0.0):
    return np.array([[sc, 0, 960 - sc * 960 + ox], [0, sc, 540 - sc * 540 + oy], [0, 0, 1]], np.float64)
def frame_matrix(e):
    pid, seg, k, s, cx, cy, rot = e[1:8]
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    V = np.array([[s * ca, -s * sa, 960 - s * (ca * cx - sa * cy)], [s * sa, s * ca, 540 - s * (sa * cx + ca * cy)], [0, 0, 1]], np.float64)
    P, C = cam(seg, pid); k = min(k, len(P) - 1)
    D = sim(C[k]) @ np.linalg.inv(sim(P[k]))       # actual frame-k coords -> smoothed-camera coords
    corners = np.array([[0, 0, 1], [1919, 0, 1], [0, 1079, 1], [1919, 1079, 1]], np.float64).T
    for lam in (1.0, .85, .7, .55, .4, .25, .1, 0.0):
        M = V @ (np.eye(3) + lam * (D - np.eye(3)))
        src = np.linalg.inv(M) @ corners
        if src[0].min() >= 0 and src[0].max() <= 1919.5 and src[1].min() >= 0 and src[1].max() <= 1079.5:
            return M, lam
    return V, 0.0

# ---------- streams ----------
class Stream:
    def __init__(self, cmd, nbytes, skip):
        self.p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=nbytes * 4); self.n = nbytes; self.k = -1; self.last = None
        for _ in range(skip): self.p.stdout.read(nbytes)
    def get(self, k):
        while self.k < k:
            b = self.p.stdout.read(self.n)
            if len(b) < self.n: break
            self.last = b; self.k += 1
        return self.last
    def close(self):
        try: self.p.kill()
        except Exception: pass
_open = {}
def shot_src(pid, seg, k):
    if pid not in _open:
        s = SEGS[seg]; skip = round((s['vin'] - s['warm']) * 60)
        vid = Stream(decode_cmd(seg), FB * 3, skip + k); vid.k = k - 1
        mat = Stream(['ffmpeg', '-v', 'error', '-i', f'{W}/matte/{seg}.mkv', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], FB, k); mat.k = k - 1
        _open[pid] = (vid, mat, np.load(f'{W}/face/{seg}.npz'))
    vid, mat, face = _open[pid]
    return vid.get(k), mat.get(k), face
def close_unused(active):
    for pid in list(_open):
        if pid not in active:
            for s_ in _open[pid][:2]: s_.close()
            del _open[pid]

from concurrent.futures import ThreadPoolExecutor
_pool = ThreadPoolExecutor(3)
_pref = {}
LAYERS = ('front', 'back', 'ui', 'slide')
def rgba_async(path):
    if path not in _pref: _pref[path] = _pool.submit(rgba, path)
    return _pref.pop(path).result()
def prefetch(f):
    for g in range(f + 1, f + 5):
        for lay in LAYERS:
            p = f'{GFX}/{lay}/{g:05d}.png'
            if p not in _pref: _pref[p] = _pool.submit(rgba, p)
def rgba(path):
    if not os.path.exists(path): return None
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None: return None
    if im.ndim == 3 and im.shape[2] == 3:                    # fully opaque frame (Chromium drops alpha): slides / title panel
        return cv2.cvtColor(im, cv2.COLOR_BGR2RGB).astype(np.float32) / 255, np.ones((im.shape[0], im.shape[1], 1), np.float32)
    a = im[..., 3:4].astype(np.float32) / 255
    if a.max() <= 0.002: return None
    return cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2RGB).astype(np.float32) / 255, a

YYo, XXo = np.mgrid[0:1080, 0:1920].astype(np.float32)
ONES = np.ones((1080, 1920), np.float32)
VIGN = (1 - .045 * (((XXo - 960) / 960) ** 2 + ((YYo - 540) / 700) ** 2)).astype(np.float32)[..., None]
# transition backdrop: deep brand green with a soft centre lift (the "presentation" table the slides move across)
BG = np.empty((1080, 1920, 3), np.float32); BG[:] = np.array([0x16, 0x35, 0x2C], np.float32) / 255
BG *= (1.10 - .22 * (((XXo - 960) / 1100) ** 2 + ((YYo - 540) / 800) ** 2))[..., None]
def relight8(src8, lm, alpha):
    """soft facial key-light lift (~+0.2 stop, feathered, person-masked) computed on the face region only."""
    if lm is None: return src8
    cx, cy = float(lm[1, 0]), float((lm[10, 1] + lm[152, 1]) * .5)
    fw = max(60.0, float(lm[454, 0] - lm[234, 0]))
    x0, x1 = int(max(0, cx - 1.7 * fw)), int(min(1920, cx + 1.7 * fw)); y0, y1 = int(max(0, cy - 2.1 * fw)), int(min(1080, cy + 2.1 * fw))
    if x1 - x0 < 8 or y1 - y0 < 8: return src8
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = ((xx - (cx - .08 * fw)) / (fw * .62)) ** 2 + ((yy - (cy - .05 * fw)) / (fw * .80)) ** 2
    key = (np.exp(-d * 1.6) * alpha[y0:y1, x0:x1])[..., None]
    roi = src8[y0:y1, x0:x1].astype(np.float32) / 255
    lin = roi ** 2.2 * (1 + .16 * key)
    out = src8.copy(); out[y0:y1, x0:x1] = (np.clip(lin, 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8)
    return out
def bg_estimate(img, alpha):
    """local wall colour behind hair edges (normalised convolution with the person masked out)."""
    w = (alpha < .02).astype(np.float32)
    small = cv2.resize(img * w[..., None], (480, 270), interpolation=cv2.INTER_AREA)
    ws = cv2.resize(w, (480, 270), interpolation=cv2.INTER_AREA)
    num = cv2.GaussianBlur(small, (0, 0), 9); den = cv2.GaussianBlur(ws, (0, 0), 9)[..., None]
    return cv2.resize(num / np.maximum(den, 1e-3), (1920, 1080), interpolation=cv2.INTER_LINEAR)

def prep_shot(e, gaze, t, f):
    _, pid, seg, k = e[:4]
    b, m, face = shot_src(pid, seg, k)
    src = np.frombuffer(b, np.uint8).reshape(1080, 1920, 3)
    alpha = np.frombuffer(m, np.uint8).reshape(1080, 1920).astype(np.float32) / 255
    kk = min(k, len(face['ok']) - 1)
    lm = face['lm'][kk] if face['ok'][kk] else None
    if gaze is not None: src = gaze.apply(src, seg, kk, face, t)
    s8 = relight8(cv2.LUT(src, lut_for(pid)), lm, alpha)
    return s8, alpha

def main():
    master, f0, f1, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    gaze = None
    if master == 'eye':
        from gaze import GazeCorrector
        gaze = GazeCorrector()
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', '60', '-i', '-',
        '-vf', 'zscale=matrixin=709:rangein=full:matrix=709:range=limited,format=yuv420p',
        '-c:v', 'libx264', '-preset', 'fast', '-crf', '15', '-profile:v', 'high', '-level', '4.2', '-g', '120', '-bf', '3',
        '-x264-params', 'aq-mode=3:deblock=-1,-1', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
        out], stdin=subprocess.PIPE)
    stats = []
    for f in range(f0, f1):
        fr = VC['frames'][f]; t = f / 60; els = fr['el']
        close_unused({e[1] for e in els if e[0] == 'shot'})
        prefetch(f)
        if fr['tr'] is None and len(els) == 1 and els[0][0] == 'shot':
            e = els[0]
            s8, alpha = prep_shot(e, gaze if fr['tr'] is None else None, t, f)
            M, lam = frame_matrix(e); stats.append(lam)
            o8 = cv2.warpAffine(s8, M[:2], (1920, 1080), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            o = o8.astype(np.float32) * (VIGN / 255)
            back = rgba_async(f'{GFX}/back/{f:05d}.png')
            if back is not None:
                bc, ba = back
                a = cv2.warpAffine(alpha, M[:2], (1920, 1080), flags=cv2.INTER_LINEAR)[..., None]
                B = cv2.warpAffine(bg_estimate(s8.astype(np.float32) / 255, alpha), M[:2], (1920, 1080), flags=cv2.INTER_LINEAR) * VIGN
                F = np.clip(np.where(a > .04, (o - (1 - a) * B) / np.maximum(a, .04), o), 0, 1)
                o = F * a + (o * (1 - ba) + bc * ba) * (1 - a)
            front = rgba_async(f'{GFX}/front/{f:05d}.png')
            if front is not None:
                fc, fa = front
                x, y, w_, h_ = cv2.boundingRect((fa[..., 0] > 0).astype(np.uint8))
                if w_ > 0:
                    sl = (slice(y, y + h_), slice(x, x + w_)); o[sl] = o[sl] * (1 - fa[sl]) + fc[sl] * fa[sl]
            rgba_async(f'{GFX}/slide/{f:05d}.png')         # keep the prefetch queue in step
        else:
            o = BG.copy()
            slide = rgba_async(f'{GFX}/slide/{f:05d}.png')
            for lay in ('front', 'back'): rgba_async(f'{GFX}/{lay}/{f:05d}.png')
            ty = fr['tr']
            for ei, e in enumerate(els):
                ox, sc_, oy, op, br, mbx, mby = (e[8:15] if e[0] == 'shot' else e[2:9])
                Pl = place_m(ox, sc_, oy)
                if e[0] == 'shot':
                    s8, _ = prep_shot(e, None, t, f)
                    M, lam = frame_matrix(e)
                    img = cv2.warpAffine(s8, (Pl @ M)[:2], (1920, 1080), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT).astype(np.float32) / 255
                    img *= cv2.warpAffine(VIGN, Pl[:2], (1920, 1080), flags=cv2.INTER_LINEAR, borderValue=1.0)[..., None]
                else:
                    if slide is None: continue
                    img = cv2.warpAffine(slide[0], Pl[:2], (1920, 1080), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
                cov = cv2.warpAffine(ONES, Pl[:2], (1920, 1080), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)[..., None]
                if br != 1: img *= br
                kx, ky = (int(round(mbx)) | 1) if mbx > 1 else 1, (int(round(mby)) | 1) if mby > 1 else 1
                if kx > 1 or ky > 1:
                    img = cv2.blur(img, (kx, ky)); cov = cv2.blur(cov[..., 0], (kx, ky))[..., None]
                moving = (mbx > .3 or mby > .3)
                if ty in ('chapter_out', 'chapter_in', 'rise', 'lift', 'cover') and moving:
                    shd = cv2.GaussianBlur(np.roll(cov[..., 0], 22, axis=0), (0, 0), 26)[..., None]
                    o *= (1 - .42 * shd)
                a_ = cov * op
                o = o * (1 - a_) + img * a_
        ui = rgba_async(f'{GFX}/ui/{f:05d}.png')
        if ui is not None:
            uc, ua = ui
            x, y, w_, h_ = cv2.boundingRect((ua[..., 0] > 0).astype(np.uint8))
            if w_ > 0:
                sl = (slice(y, y + h_), slice(x, x + w_)); o[sl] = o[sl] * (1 - ua[sl]) + uc[sl] * ua[sl]
        if t < .35: o = o * (lambda k: k * k * (3 - 2 * k))(t / .35)          # fade up from black
        enc.stdin.write(cv2.convertScaleAbs(o, alpha=255.0).tobytes())
        if f % 600 == 0: print(f'{master} f={f} t={t:.1f}s', flush=True)
    enc.stdin.close(); enc.wait()
    close_unused(set())
    if stats: print(f'done {f0}-{f1}: stabilisation strength min {min(stats):.2f} mean {np.mean(stats):.3f}', flush=True)

if __name__ == '__main__':
    main()
