"""Final compositor.
usage: composite.py <master: og|eye> <f0> <f1> <out.mp4>
Per output frame: smoothed-camera stabilisation (wall track) -> virtual camera crop (inside the original frame only)
-> per-take white-balance match + subtle relight -> back-layer type re-occluded by the person matte -> front-layer type & captions.
"""
import os, sys, json, subprocess, numpy as np, cv2
from scipy.ndimage import gaussian_filter1d
sys.path.insert(0, os.path.dirname(__file__))
from segments import SEGS, decode_cmd
SCR = os.environ['SCR']; W = f'{SCR}/work'; GFX = f'{W}/gfx'
VC = json.load(open(f'{W}/vcam.json')); L = json.load(open(f'{W}/layout.json'))
FB = 1920 * 1080
cv2.setNumThreads(2)

# ---------- per-take white-balance match (half of the wall drift towards the neutral takes C138/C139/C140) ----------
WB = {'C138': (1, 1, 1), 'C139': (1, 1, 1), 'C140': (1, 1, 1), 'C142': (0.989, 1.0, 1.0075), 'C141': (0.982, 1.0, 1.014)}

# ---------- camera smoothing ----------
_cam = {}
_prange = {}
for _fr in VC['frames']:
    r = _prange.setdefault(_fr[0], [10**9, -1]); r[0] = min(r[0], _fr[2]); r[1] = max(r[1], _fr[2])
def cam(seg, pid):
    """smoothed camera path, computed per PIECE so motion outside a piece (e.g. a hidden camera jolt) never leaks in."""
    key = (seg, pid)
    if key in _cam: return _cam[key]
    P = np.load(f'{W}/cam/{seg}.npy')
    k0, k1 = _prange[pid]; k0 = max(0, k0); k1 = min(len(P) - 1, k1)
    a, b, tx, ty = P[k0:k1 + 1].T
    ls, ang = np.log(np.hypot(a, b)), np.unwrap(np.arctan2(b, a))
    sig = 72.0                                  # 1.2 s at 60 fps: removes wobble, keeps slow drift
    S = [gaussian_filter1d(v, sig, mode='nearest') for v in (ls, ang, tx, ty)]
    if pid == 'S01':                            # intro: camera was still being settled -> lock until it settles
        k_lock = int((10.40 - SEGS[seg]['vin']) * 60) - k0
        for sv in S: sv[:k_lock] = sv[k_lock]
    C = np.tile(P[:1], (len(P), 1)).astype(np.float64); C[:] = P
    C[k0:k1 + 1] = np.stack([np.exp(S[0]) * np.cos(S[1]), np.exp(S[0]) * np.sin(S[1]), S[2], S[3]], 1)
    _cam[key] = (P, C)
    return _cam[key]
def sim(p):
    a, b, tx, ty = p
    return np.array([[a, -b, tx], [b, a, ty], [0, 0, 1]], np.float64)

def frame_matrix(fr):
    pid, seg, k, s, cx, cy = fr[:6]
    V = np.array([[s, 0, 960 - s * cx], [0, s, 540 - s * cy], [0, 0, 1]], np.float64)
    P, C = cam(seg, pid); k = min(k, len(P) - 1)
    D = sim(C[k]) @ np.linalg.inv(sim(P[k]))       # actual frame-k coords -> smoothed-camera frame coords
    corners = np.array([[0, 0, 1], [1919, 0, 1], [0, 1079, 1], [1919, 1079, 1]], np.float64).T
    for lam in (1.0, .85, .7, .55, .4, .25, .1, 0.0):
        Dl = np.eye(3) + lam * (D - np.eye(3))
        M = V @ Dl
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

def open_seg(seg, k0):
    s = SEGS[seg]; skip = round((s['vin'] - s['warm']) * 60)
    vid = Stream(decode_cmd(seg), FB * 3, skip + k0); vid.k = k0 - 1
    mat = Stream(['ffmpeg', '-v', 'error', '-i', f'{W}/matte/{seg}.mkv', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], FB, k0); mat.k = k0 - 1
    face = np.load(f'{W}/face/{seg}.npz')
    return vid, mat, face

from concurrent.futures import ThreadPoolExecutor
_pool = ThreadPoolExecutor(3)
_pref = {}
def rgba_async(path):
    if path not in _pref: _pref[path] = _pool.submit(rgba, path)
    return _pref.pop(path).result()
def prefetch(f):
    for g in range(f + 1, f + 5):
        for lay in ('front', 'back'):
            p = f'{GFX}/{lay}/{g:05d}.png'
            if p not in _pref: _pref[p] = _pool.submit(rgba, p)
def rgba(path):
    if not os.path.exists(path): return None
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None: return None
    if im.ndim == 3 and im.shape[2] == 3:                    # fully opaque frame (Chromium drops alpha): full-screen card / map / end card
        return cv2.cvtColor(im, cv2.COLOR_BGR2RGB).astype(np.float32) / 255, np.ones((im.shape[0], im.shape[1], 1), np.float32)
    a = im[..., 3:4].astype(np.float32) / 255
    if a.max() <= 0.002: return None
    return cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2RGB).astype(np.float32) / 255, a

def make_lut(gains):
    """per-take white-balance match + shadow fill (lifts only the deepest tones) as one 3-channel LUT."""
    v = np.arange(256, dtype=np.float32) / 255
    out = []
    for g in gains:
        x = np.clip(v * g, 0, 1); x = x + .045 * (1 - x) ** 5
        out.append(np.clip(x * 255 + .5, 0, 255).astype(np.uint8))
    return np.stack(out, 1).reshape(256, 1, 3)
LUTS = {c: make_lut(g) for c, g in WB.items()}
YYo, XXo = np.mgrid[0:1080, 0:1920].astype(np.float32)
VIGN = (1 - .045 * (((XXo - 960) / 960) ** 2 + ((YYo - 540) / 700) ** 2)).astype(np.float32)[..., None]   # gentle output-space falloff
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
    """Local wall colour behind hair edges (normalised convolution with person masked out)."""
    w = (alpha < .02).astype(np.float32)
    small = cv2.resize(img * w[..., None], (480, 270), interpolation=cv2.INTER_AREA)
    ws = cv2.resize(w, (480, 270), interpolation=cv2.INTER_AREA)
    num = cv2.GaussianBlur(small, (0, 0), 9); den = cv2.GaussianBlur(ws, (0, 0), 9)[..., None]
    b = num / np.maximum(den, 1e-3)
    return cv2.resize(b, (1920, 1080), interpolation=cv2.INTER_LINEAR)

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
    cur = None; vid = mat = face = None; stats = []
    end_full = L['end_card_t'] + 0.72
    for f in range(f0, f1):
        fr = VC['frames'][f]; pid, seg, k = fr[0], fr[1], fr[2]
        t = f / 60
        if t >= end_full:          # end card fully opaque: graphics only
            o = np.zeros((1080, 1920, 3), np.float32)
        else:
            if cur != seg + pid:
                for s_ in (vid, mat):
                    if s_: s_.close()
                vid, mat, face = open_seg(seg, k); cur = seg + pid
            b = vid.get(k); m = mat.get(k)
            src = np.frombuffer(b, np.uint8).reshape(1080, 1920, 3)
            alpha = np.frombuffer(m, np.uint8).reshape(1080, 1920).astype(np.float32) / 255
            kk = min(k, len(face['ok']) - 1)
            lm = face['lm'][kk] if face['ok'][kk] else None
            if gaze is not None:
                src = gaze.apply(src, seg, kk, face, t)
            s8 = cv2.LUT(src, LUTS[SEGS[seg]['clip']])
            s8 = relight8(s8, lm, alpha)
            M, lam = frame_matrix(fr); stats.append(lam)
            o8 = cv2.warpAffine(s8, M[:2], (1920, 1080), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            o = o8.astype(np.float32) * (VIGN / 255)
            back = rgba_async(f'{GFX}/back/{f:05d}.png')
            if back is not None:
                bc, ba = back
                a = cv2.warpAffine(alpha, M[:2], (1920, 1080), flags=cv2.INTER_LINEAR)[..., None]
                img = s8.astype(np.float32) / 255
                B = cv2.warpAffine(bg_estimate(img, alpha), M[:2], (1920, 1080), flags=cv2.INTER_LINEAR) * VIGN
                F = np.where(a > .04, (o - (1 - a) * B) / np.maximum(a, .04), o)
                F = np.clip(F, 0, 1)
                behind = o * (1 - ba) + bc * ba
                o = F * a + behind * (1 - a)
        if t < .45: o = o * (lambda k: k * k * (3 - 2 * k))(t / .45)      # fade up from black
        prefetch(f)
        front = rgba_async(f'{GFX}/front/{f:05d}.png')
        if front is not None:
            fc, fa = front
            x, y, w_, h_ = cv2.boundingRect((fa[..., 0] > 0).astype(np.uint8))
            if w_ > 0:
                sl = (slice(y, y + h_), slice(x, x + w_))
                o[sl] = o[sl] * (1 - fa[sl]) + fc[sl] * fa[sl]
        enc.stdin.write(cv2.convertScaleAbs(o, alpha=255.0).tobytes())
        if f % 600 == 0: print(f'{master} f={f} t={t:.1f}s', flush=True)
    enc.stdin.close(); enc.wait()
    for s_ in (vid, mat):
        if s_: s_.close()
    if stats: print(f'done {f0}-{f1}: stabilisation strength min {min(stats):.2f} mean {np.mean(stats):.3f}', flush=True)

if __name__ == '__main__':
    main()
