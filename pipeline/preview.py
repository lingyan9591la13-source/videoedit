"""Quick layout preview: V-reframed source + back layer (behind person via matte) + front layer. No stabilization/plates."""
import os, sys, json, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
from segments import SEGS, decode_cmd
SCR = os.environ['SCR']; W = f'{SCR}/work'
VC = json.load(open(f'{W}/vcam.json'))
def src_frame(seg, k):
    b = subprocess.run(decode_cmd(seg, start=SEGS[seg]['vin'] + k / 60, dur=0.017), capture_output=True).stdout
    return np.frombuffer(b[:1920*1080*3], np.uint8).reshape(1080, 1920, 3)
def matte(seg, k):
    p = f'{W}/matte/{seg}.mkv'
    if not os.path.exists(p): return None
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-vf', f'select=eq(n\\,{k})', '-vsync', '0', '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
    return np.frombuffer(b[:1920*1080], np.uint8).reshape(1080, 1920) if len(b) >= 1920*1080 else None
def load_rgba(p):
    if not os.path.exists(p): return None
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED); return cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA).astype(np.float32) / 255
def over(dst, rgba):
    a = rgba[..., 3:4]; return dst * (1 - a) + rgba[..., :3] * a
gdir = sys.argv[1]; outdir = sys.argv[2]; os.makedirs(outdir, exist_ok=True)
for f in map(int, sys.argv[3:]):
    pid, seg, k, s, cx, cy, kk = VC['frames'][f][:7]
    fr = src_frame(seg, k).astype(np.float32) / 255
    ws, wcx, wcy = VC['frames'][f][7:10]
    if kk > 0: s, cx, cy = s + (ws - s) * kk, cx + (wcx - cx) * kk, cy + (wcy - cy) * kk
    M = np.array([[s, 0, 960 - s * cx], [0, s, 540 - s * cy]], np.float32)
    base = cv2.warpAffine(fr, M, (1920, 1080), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    m = matte(seg, k)
    back = load_rgba(f'{gdir}/back/{f:05d}.png'); front = load_rgba(f'{gdir}/front/{f:05d}.png')
    out = base
    if kk > 0:
        SR = [996, 104, 1836, 976]
        x0, y0, x1, y1 = [a + (b - a) * kk for a, b in zip([0, 0, 1920, 1080], SR)]; r = 0
        mk = np.zeros((1080, 1920), np.float32)
        cv2.rectangle(mk, (int(x0) + r, int(y0)), (int(x1) - r, int(y1)), 1, -1); cv2.rectangle(mk, (int(x0), int(y0) + r), (int(x1), int(y1) - r), 1, -1)
        for cxx, cyy in [(x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)]: cv2.circle(mk, (int(cxx), int(cyy)), r, 1, -1)
        mk = mk[..., None]
        bg = over(np.zeros_like(base), back) if back is not None else np.zeros_like(base)
        out = bg * (1 - mk) + base * mk; back = None
    if back is not None:
        out = over(out, back)
        if m is not None and kk < 0.5:
            a = cv2.warpAffine(m.astype(np.float32) / 255, M, (1920, 1080), flags=cv2.INTER_LINEAR)[..., None]
            out = base * a + out * (1 - a)
    if front is not None: out = over(out, front)
    cv2.imwrite(f'{outdir}/{f:05d}.jpg', cv2.cvtColor((np.clip(out, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print('wrote', f, pid, seg, k)
