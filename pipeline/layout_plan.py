"""Shot layout plan (revision 2): per-piece virtual camera with roll correction, two zoom accents, slide transitions,
chapter slides. Writes work/layout.json and pipeline/gfx/timeline_data.js.

Framing is SOLVED, not hand-set: for each piece we take the speaker's face track over the spoken range and search the
widest crop (zoom s) that (1) stays inside the original frame after the roll correction (no generated pixels),
(2) keeps >= HEAD_MIN px above the top of her hair, (3) puts her face at the planned x (speaker left / centre / right)."""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from segments import SEGS
SCR = os.environ['SCR']; W = f'{SCR}/work'
T = json.load(open(f'{W}/timeline.json'))
P = {p['id']: p for p in T['pieces']}
FPS = 60

# roll correction (degrees, + = rotate picture clockwise) measured from the chair posts per segment (C142 was knocked
# between passes; C138-C141 are level within 1.5°, C140's floor line confirms ~0.8°).
ROT = {'S01a': 7.4, 'S01b': 6.3, 'S03': 3.8, 'S05a': 5.7, 'S06a': 5.7, 'S07c': 7.4, 'S08b': 9.1}
# speaker placement: R = face at x≈1210 (type on the left), L = face at x≈710 (type on the right), C = centre
SIDE = {'S01a': 'R', 'S01b': 'R', 'S02': 'R', 'S03': 'R', 'S04': 'R', 'S05a': 'L', 'S05b': 'R', 'S06a': 'C', 'S06b': 'R',
        'S07a': 'R', 'S07b': 'R', 'S07c': 'C', 'S07d': 'R', 'S08a': 'R', 'S08b': 'C', 'S08c': 'R'}
FX = {'R': 1215, 'L': 705, 'C': 960}
S_MIN = {'S02': 1.20, 'S04': 1.20, 'S05b': 1.22, 'S06b': 1.20, 'S07b': 1.20, 'S07d': 1.20, 'S08a': 1.18, 'S08c': 1.20}
# revision 5: the medium shots (C139-C141) come in 6 % tighter, so less of the office chair's arms shows in the lower
# corners. The close-ups (C142) stay as they are: they are already at the sharpness limit (S_MAX).
# Shots carrying a document/photo insert on her right (S02, S04, S06b, S07d) keep their framing: the inserts already sit
# right at her hair, and a tighter shot would push her under them.
MID_PUSH = 1.06
PUSHED = ('S05b', 'S07b', 'S08a', 'S08c')
S_MIN = {k: (round(v * MID_PUSH, 3) if k in PUSHED else v) for k, v in S_MIN.items()}
HEAD_MIN = 20          # output px between frame top and the top of her hair (median position)
HEAD_PEAK = -6         # ... and at her highest 3 % of frames (at most a hair-trim on her biggest nods)
# close-ups (MCU) may trim the crown slightly — standard close-up framing — in exchange for a more level picture
HEAD_MCU = {'S01a': (6, -20), 'S07c': (6, -20), 'S08b': (6, -20)}
MARGIN = 6             # source px kept inside the frame edge (stabilisation headroom)

def rotm(deg):
    a = np.radians(deg); return np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])

def face_track(pid):
    p = P[pid]; seg = p['seg']; d = np.load(f'{W}/face/{seg}.npz')
    k0 = int((p['a_in'] - SEGS[seg]['vin']) * 60); k1 = int((p['a_out'] - SEGS[seg]['vin']) * 60)
    ok = d['ok'][k0:k1]; L = d['lm'][k0:k1][ok][:, :, :2]
    ctr = L.mean(1)                                             # face centre
    eye = (L[:, 33] + L[:, 263]) / 2
    fh = L[:, 152, 1] - L[:, 10, 1]                             # forehead-top -> chin
    top = np.stack([L[:, 10, 0], L[:, 10, 1] - 0.28 * fh], 1)    # top of the hair (mesh stops at the upper forehead; measured ≈0.28·face height)
    return dict(ctr=np.median(ctr, 0), eye=np.median(eye, 0), top=top, ctr_all=ctr, fw=float(np.median(L[:, 454, 0] - L[:, 234, 0])))

def feasible_box(s, deg):
    """allowed crop centres c so that every output corner maps inside the source (with margin)."""
    R = rotm(deg); w, h = 1920 / s, 1080 / s
    offs = np.array([R.T @ np.array([x, y]) for x in (-w / 2, w / 2) for y in (-h / 2, h / 2)])   # source offsets of output corners
    return (MARGIN - offs[:, 0].min(), 1920 - MARGIN - offs[:, 0].max(), MARGIN - offs[:, 1].min(), 1080 - MARGIN - offs[:, 1].max())

def out_xy(pt, s, c, deg):
    return s * (rotm(deg) @ (np.asarray(pt) - c)) + np.array([960, 540])

S_MAX = 1.42           # beyond this the 1080p source gets visibly soft
# source-space regions that must stay outside the crop (camera monitor/stand at frame-left after C142 was re-aimed)
EXCLUDE = {'S08b': [(0, 560, 225, 1080)], 'S07c': [(0, 540, 150, 1080)]}
def crop_hits(pid, s, c, deg):
    R = rotm(deg)
    for (x0, y0, x1, y1) in EXCLUDE.get(pid, []):
        for yo in np.linspace(0, 1080, 25):
            for xo in (0.0,):
                p = c + R.T @ (np.array([xo, yo]) - np.array([960, 540])) / s
                if y0 <= p[1] <= y1 and p[0] <= x1: return x1 - p[0] + 2
    return 0.0
def solve(pid, s_from=None, side=None, deg_max=None, fixed_deg=None):
    """largest roll correction (<= measured) and widest zoom that keep her hair in frame; returns framing + residual tilt."""
    F = face_track(pid); deg_meas = ROT.get(pid, 0.0) if deg_max is None else deg_max; fx = FX[side or SIDE[pid]]
    s0 = s_from or S_MIN.get(pid, 1.22)
    smax = max(S_MAX, s0 + 0.001)
    best = None
    for deg in ([fixed_deg] if fixed_deg is not None else np.arange(deg_meas, -0.001, -0.25)):
        R = rotm(deg)
        for s in np.arange(s0, smax + 1e-6, 0.005):
            x0, x1, y0, y1 = feasible_box(s, deg)
            if x0 > x1 or y0 > y1: continue
            c = F['ctr'] - R.T @ (np.array([fx, 360.0]) - np.array([960, 540])) / s
            c = np.array([np.clip(c[0], x0, x1), np.clip(c[1], y0, y1)])
            for _ in range(6):
                dx_ = crop_hits(pid, s, c, deg)
                if dx_ <= 0: break
                c[0] = min(x1, c[0] + dx_)
            if crop_hits(pid, s, c, deg) > 0: continue
            tops = np.array([out_xy(t, s, c, deg)[1] for t in F['top'][::6]])
            head = float(np.median(tops)); peak = float(np.percentile(tops, 3))
            fxo = float(out_xy(F['ctr'], s, c, deg)[0]); eyo = float(out_xy(F['eye'], s, c, deg)[1])
            r = dict(s=round(float(s), 4), cx=round(float(c[0]), 2), cy=round(float(c[1]), 2), rot=round(float(deg), 2),
                     resid=round(float(deg_meas - deg), 2), head=round(head, 1), peak=round(peak, 1), fx=round(fxo, 1), ey=round(eyo, 1),
                     fw=round(F['fw'] * s, 1))
            hmin, hpeak = HEAD_MCU.get(pid, (HEAD_MIN, HEAD_PEAK))
            if head >= hmin and peak >= hpeak and abs(fxo - fx) < 110:
                return r
            if best is None or (r['head'] + r['peak']) > (best['head'] + best['peak']): best = r
    return best

FRAME = {pid: solve(pid) for pid in P}
FRAME['S07a'] = FRAME['S07b']
# ---- zoom accents (the only animated camera moves): intro push-in, and S06 「見學重在雙向交流」 -------------------
def tighter(pid, ds):
    f = FRAME[pid]
    return solve(pid, s_from=f['s'] + ds, fixed_deg=f['rot'])
ACCENTS = [
 ('S01a', 1.90, P['S01a']['tl_out'] + 0.1, FRAME['S01a'], tighter('S01a', 0.05)),
 ('S06a', P['S06a']['tl_in'] - 0.40, P['S06a']['tl_in'] + 2.40, FRAME['S06a'], tighter('S06a', 0.11)),
]
SHOT_END = T['shots'][-1]['tl_end']
END_CARD_T = [t for t in T['transitions'] if t['type'] == 'endcut'][0]['t0']
TOTAL = T['total']

layout = dict(fps=FPS, total=TOTAL, frame=FRAME, side=SIDE, accents=ACCENTS, chapters=T['chapters'], transitions=T['transitions'],
              end_card_t=END_CARD_T, shots=T['shots'], pieces=T['pieces'])
json.dump(layout, open(f'{W}/layout.json', 'w'), ensure_ascii=False, indent=1)

U = {}
for c in T['captions']:
    U.setdefault(c['sec'], []).append([round(c['t0'], 3), round(c['t1'], 3)])
data = dict(total=TOTAL, fps=FPS, captions=T['captions'], U=U, chapters=T['chapters'], transitions=T['transitions'],
            end_card_t=END_CARD_T, pieces={p['id']: dict(tl_in=p['tl_in'], tl_out=p['tl_out']) for p in T['pieces']},
            shots=[dict(id=s['id'], t0=s['tl_start'], t1=s['tl_end'], c0=s['clean0'], c1=s['clean1']) for s in T['shots']],
            frame=FRAME, side=SIDE)
open(os.path.join(os.path.dirname(__file__), 'gfx', 'timeline_data.js'), 'w').write('window.TL = ' + json.dumps(data, ensure_ascii=False) + ';')
print('total', TOTAL, 'end card at', END_CARD_T)
for pid, f in FRAME.items():
    print(f"{pid:5s} {SIDE[pid]} rot {f['rot']:4.1f} (resid {f['resid']:.1f})  s {f['s']:.3f}  c ({f['cx']:7.1f},{f['cy']:6.1f})  face x {f['fx']:6.1f}  eye y {f['ey']:5.1f}  hair-top med {f['head']:5.1f} peak {f['peak']:5.1f}  face w {f['fw']:.0f}")
for a in ACCENTS: print('accent', a[0], round(a[1], 2), round(a[2], 2), a[3]['s'], '->', a[4]['s'], 'head', a[4]['head'])
