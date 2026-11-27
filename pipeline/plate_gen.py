"""Upward-only background extension plates (LaMa generative inpainting + real felt grain re-synthesis).
For each piece: anchor frame k_a (segment frame index). Plate = (1080+E) x 1920 image whose bottom 1080 rows are the anchor
frame coordinates; rows [0,E) are generated wall ABOVE the original top edge. Nothing is ever generated below the frame."""
import os, sys, json, subprocess, numpy as np, cv2, torch
sys.path.insert(0, os.path.dirname(__file__))
from segments import SEGS, decode_cmd
SCR = os.environ['SCR']; W = f'{SCR}/work'; os.makedirs(f'{W}/plates', exist_ok=True)
E = 270
torch.set_num_threads(int(os.environ.get('THREADS', '2')))
model = torch.jit.load(f'{SCR}/models/big-lama.pt', map_location='cpu').eval()
L = json.load(open(f'{W}/layout.json'))
rng = np.random.default_rng(7)

def src_frame(seg, k):
    b = subprocess.run(decode_cmd(seg, start=SEGS[seg]['vin'] + k / 60, dur=0.017), capture_output=True).stdout
    return np.frombuffer(b[:1920*1080*3], np.uint8).reshape(1080, 1920, 3)
def matte(seg, k):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{W}/matte/{seg}.mkv', '-vf', f'select=eq(n\\,{k})', '-vsync', '0', '-frames:v', '1',
                        '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
    return np.frombuffer(b[:1920*1080], np.uint8).reshape(1080, 1920)

def lama(img, mask, scale=0.5):
    H, Wd = img.shape[:2]
    h, w = int(H * scale) // 8 * 8, int(Wd * scale) // 8 * 8
    i = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA); m = cv2.resize(mask, (w, h), interpolation=cv2.INTER_NEAREST)
    with torch.no_grad():
        out = model(torch.from_numpy(i).permute(2, 0, 1)[None].float() / 255, torch.from_numpy((m > 127).astype(np.float32))[None, None])[0]
    out = (out.permute(1, 2, 0).numpy() * 255).clip(0, 255)
    return cv2.resize(out, (Wd, H), interpolation=cv2.INTER_CUBIC)

def quilt_hf(hf, valid_tl, H, Wd, P=112, O=40):
    """Variance-preserving random-patch quilting of a zero-mean texture (felt grain).
    valid_tl: boolean map of top-left positions whose whole PxP patch is clean wall."""
    ys, xs = np.where(valid_tl)
    acc = np.zeros((H, Wd, 3), np.float32); wsum2 = np.zeros((H, Wd, 1), np.float32)
    win = np.outer(np.hanning(P + 2)[1:-1], np.hanning(P + 2)[1:-1]).astype(np.float32)[..., None] + 1e-3
    step = P - O
    for y in range(-O, H, step):
        for x in range(-O, Wd, step):
            j = rng.integers(len(ys)); sy, sx = ys[j], xs[j]
            patch = hf[sy:sy + P, sx:sx + P]
            y0, x0 = max(0, y), max(0, x); y1, x1 = min(H, y + P), min(Wd, x + P)
            pp = patch[y0 - y:y1 - y, x0 - x:x1 - x]; ww = win[y0 - y:y1 - y, x0 - x:x1 - x]
            acc[y0:y1, x0:x1] += pp * ww; wsum2[y0:y1, x0:x1] += ww * ww
    return acc / np.sqrt(np.maximum(wsum2, 1e-6))

SEAM = 40   # generated rows also cover the first SEAM rows of the real frame (crossfade zone in the compositor)

def make_plate(pid):
    p = next(x for x in L['pieces'] if x['id'] == pid); seg = p['seg']; s = SEGS[seg]
    mid_src = (p['a_in'] + p['a_out']) / 2
    k_a = int(round((mid_src - s['vin']) * 60))
    fr = src_frame(seg, k_a).astype(np.float32)
    m = matte(seg, k_a).astype(np.float32) / 255
    person = cv2.dilate((m > 0.06).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61)))
    canvas = np.zeros((1080 + E, 1920, 3), np.float32); canvas[E:] = fr
    mask = np.zeros((1080 + E, 1920), np.uint8); mask[:E + SEAM] = 255; mask[E:][person > 0] = 255
    gen = lama(canvas.astype(np.uint8), mask)
    # --- low-frequency continuity: per-column offset between generated and real wall just below the seam
    band = slice(E + SEAM, E + SEAM + 60)
    realb = canvas[band]; genb = gen[band]; okb = (person[SEAM:SEAM + 60] == 0)[..., None]
    num = cv2.GaussianBlur(((realb - genb) * okb).mean(0, keepdims=True).repeat(8, 0), (0, 0), sigmaX=90, sigmaY=0)
    den = cv2.GaussianBlur(okb.astype(np.float32).mean(0, keepdims=True).repeat(8, 0), (0, 0), sigmaX=90, sigmaY=0)
    off = (num / np.maximum(den[..., None] if den.ndim == 2 else den, 1e-3))[:1]          # 1 x W x 3
    rows = np.arange(E + SEAM, dtype=np.float32)[:, None, None]
    decay = 0.35 + 0.65 * np.exp(-(E + SEAM - rows) / 120.0)
    low = cv2.GaussianBlur(gen[:E + SEAM], (0, 0), 2.2) + off * decay
    # --- felt grain from clean wall patches of this frame (whole patch must be wall, no strong edges)
    blur = cv2.GaussianBlur(fr, (0, 0), 2.2); hf = fr - blur
    wall = ((m < 0.01) & (person == 0)).astype(np.uint8); wall[:6] = 0; wall[-6:] = 0; wall[:, :6] = 0; wall[:, -6:] = 0
    gm = cv2.GaussianBlur(np.abs(cv2.Laplacian(cv2.cvtColor(blur.astype(np.uint8), cv2.COLOR_RGB2GRAY), cv2.CV_32F)), (0, 0), 3)
    wall[gm > np.percentile(gm[wall > 0], 97)] = 0                       # reject edges (panel seams, outlet, chair)
    P = 112
    valid = cv2.erode(wall, np.ones((P, P), np.uint8), anchor=(0, 0), borderType=cv2.BORDER_CONSTANT, borderValue=0) > 0
    tex = quilt_hf(hf, valid, E + SEAM, 1920, P=P)
    ref = hf[10:220][wall[10:220] > 0]; g = (ref.std() + 1e-6) / (tex.std() + 1e-6)
    ext = low + tex * g
    plate = canvas.copy(); plate[:E + SEAM] = ext
    out = np.clip(plate, 0, 255).astype(np.uint8)
    cv2.imwrite(f'{W}/plates/{pid}.png', cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
    json.dump(dict(piece=pid, seg=seg, k_a=k_a, E=E, seam=SEAM, grain_gain=float(g), valid_patches=int(valid.sum())), open(f'{W}/plates/{pid}.json', 'w'))
    print(f'{pid}: anchor k={k_a}  grain gain {g:.2f}  patches {int(valid.sum())}', flush=True)

if __name__ == '__main__':
    for pid in sys.argv[1:]: make_plate(pid)
