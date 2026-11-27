"""Per-output-frame virtual camera. For frame f: piece, source frame index k, full-frame cam (s,cx,cy) in SOURCE px
(output = s*(p - c) + (960,540)), split factor kk, window cam (ws,wcx,wcy) mapping source px into the window."""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from segments import SEGS
SCR = os.environ['SCR']; W = f'{SCR}/work'
L = json.load(open(f'{W}/layout.json'))
FPS = L['fps']; N = int(round(L['total'] * FPS))
pieces = {p['id']: p for p in L['pieces']}
shots = L['shots']

def face_stats(pid):
    p = pieces[pid]; seg = p['seg']; d = np.load(f'{W}/face/{seg}.npz')
    k0 = int((p['a_in'] - SEGS[seg]['vin']) * 60); k1 = int((p['a_out'] - SEGS[seg]['vin']) * 60)
    ok = d['ok'][k0:k1]; Lm = d['lm'][k0:k1][ok]
    fx = float(np.median(Lm[:, :, 0].mean(1))); ey = float(np.median((Lm[:, 33, 1] + Lm[:, 263, 1]) / 2))
    return fx, ey
FACE = {pid: face_stats(pid) for pid in pieces}
FACE['S07a'] = FACE['S07b']   # same take; S07a hidden under chapter card anyway

def cam_for(pid, fr):
    fx_src, ey_src = FACE[pid]
    s = fr['s']; cx = fx_src - (fr['fx'] - 960) / s
    cy = (fr['y0'] + 540 / s) if 'y0' in fr else ey_src + (540 - fr['ey']) / s
    return s, cx, cy

def ease(x): x = min(1, max(0, x)); return 4 * x**3 if x < .5 else 1 - (-2 * x + 2)**3 / 2

def splitk(t):
    k = 0.0
    for t0, t1, a, b in L['split']:
        if t >= t1: k = b
        elif t >= t0: k = a + (b - a) * (t - t0) / (t1 - t0)
    return ease(k)

SR = L['split_rect']
frames = []
for f in range(N):
    t = f / FPS
    sh = None
    for s in shots:
        if s['tl_start'] - 1e-9 <= t < s['tl_end'] - 1e-9: sh = s; break
    if sh is None: sh = shots[-1]          # end card region: hold last shot
    pid = sh['id']; p = pieces[pid]; seg = p['seg']
    src_t = t + (p['a_in'] - p['tl_in'])
    k = int(round((src_t - SEGS[seg]['vin']) * 60)); k = max(0, min(k, int((SEGS[seg]['vout'] - SEGS[seg]['vin']) * 60) - 2))
    fr = dict(L['frame'][pid])
    for (apid, t0, t1, a, b) in L['accents']:
        if apid == pid and t < t1:
            e = ease((t - t0) / (t1 - t0))
            fr = {key: a[key] + (b[key] - a[key]) * e for key in ('s', 'fx', 'y0')}
    s, cx, cy = cam_for(pid, fr)
    kk = splitk(t)
    win = L['window'].get(pid) or L['window'].get('S08' if t > 140 else 'S05b')
    ws, wcx, wcy = cam_for(pid, win)
    # window camera maps source -> OUTPUT px inside the window rect, centred at window framing targets
    frames.append([pid, seg, k, round(s, 5), round(cx, 3), round(cy, 3), round(kk, 5), round(ws, 5), round(wcx, 3), round(wcy, 3)])
json.dump(dict(N=N, fps=FPS, frames=frames, face=FACE), open(f'{W}/vcam.json', 'w'))
# export compact arrays for the browser (full-frame cam only + split k)
js = os.path.join(os.path.dirname(__file__), 'gfx', 'vcam_data.js')
open(js, 'w').write('window.VCAM = ' + json.dumps({'s': [x[3] for x in frames], 'cx': [x[4] for x in frames], 'cy': [x[5] for x in frames],
                                                  'p': [x[0] for x in frames]}) + ';')
print('frames', N, 'face', {k: (round(v[0]), round(v[1])) for k, v in FACE.items()})
# coverage check: source window for full-frame mode must stay inside x in [0,1920], y <= 1080 (top may extend)
bad = 0
for x in frames:
    pid, seg, k, s, cx, cy, kk = x[:7]
    x0 = cx - 960 / s; x1 = cx + 960 / s; y0 = cy - 540 / s; y1 = cy + 540 / s
    if kk < 0.999 and (x0 < 0 or x1 > 1920 or y0 < 0 or y1 > 1080): bad += 1
print('frames needing side/bottom pixels:', bad)
print('min crop top (src px, must be >= 0):', round(min((x[5] - 540 / x[3]) for x in frames), 1))
