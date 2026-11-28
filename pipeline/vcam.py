"""Per-output-frame virtual camera + slide-transition placements (revision 2).
frames[f] = {'el': [element, ...] back-to-front, 'mb': horizontal motion-blur length (px), 'tr': transition type | None}
  shot element : ['shot', pid, seg, k, s, cx, cy, rot, ox, sc]   output = Place(ox, sc) · [s·R(rot)·(p - c) + (960,540)]
  slide element: ['slide', id, ox, sc]                           (chapter slides / end card, rendered by the browser)
Place(ox, sc): scale by sc about the frame centre, then shift by ox (px)."""
import os, sys, json, math, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from segments import SEGS
SCR = os.environ['SCR']; W = f'{SCR}/work'
L = json.load(open(f'{W}/layout.json'))
FPS = L['fps']; N = int(round(L['total'] * FPS))
pieces = {p['id']: p for p in L['pieces']}
shots = {s['id']: s for s in L['shots']}
TR = L['transitions']
# element = [..., ox, sc, oy, op, br, mbx, mby]: placement (shift x, scale about centre, shift y), opacity, brightness,
# per-element motion blur (px, 180° shutter). Draw order = list order (back to front).
def ease(x): x = min(1, max(0, x)); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def sine(x): x = min(1, max(0, x)); return -(math.cos(math.pi * x) - 1) / 2

def cam(pid, t):
    fr = dict(L['frame'][pid])
    for (apid, t0, t1, a, b) in L['accents']:
        if apid == pid and t < t1:
            e = ease((t - t0) / (t1 - t0))
            fr = dict(fr, **{k: a[k] + (b[k] - a[k]) * e for k in ('s', 'cx', 'cy')})
    return fr['s'], fr['cx'], fr['cy'], fr['rot']

def shot_el(pid, t, pl=(0.0, 1.0, 0.0, 1.0, 1.0, 0.0, 0.0)):
    sh = shots[pid]; seg = sh['seg']
    src_t = min(max(t + sh['src_at_tl0'], sh['safe_in']), sh['safe_out'])       # freeze outside the picture-safe range
    k = int(round((src_t - SEGS[seg]['vin']) * 60)); k = max(0, min(k, int((SEGS[seg]['vout'] - SEGS[seg]['vin']) * 60) - 2))
    s, cx, cy, rot = cam(pid, t)
    return ['shot', pid, seg, k, round(s, 5), round(cx, 3), round(cy, 3), rot] + [round(v, 4) for v in pl]

def el(ident, t, pl=(0.0, 1.0, 0.0, 1.0, 1.0, 0.0, 0.0)):
    return ['slide', ident] + [round(v, 4) for v in pl] if ident.startswith('slide:') else shot_el(ident, t, pl)

def placements(tr, t):
    """placement tuples for (A = outgoing, B = incoming) and the draw order."""
    p = (t - tr['t0']) / (tr['t1'] - tr['t0']); p = min(1, max(0, p)); e = ease(p); ty = tr['type']
    if ty in ('chapter_out', 'chapter_in', 'slide', 'rise'):
        dip, gut = {'slide': (.03, 28), 'rise': (.06, 48)}.get(ty, (.07, 64))
        sc = 1 - dip * math.sin(math.pi * p)
        if ty == 'rise':
            D = (1080 + gut) * sc; return (0, sc, -e * D, 1, 1), (0, sc, -e * D + D, 1, 1), 'AB', 'y'
        D = (1920 + gut) * sc; return (-e * D, sc, 0, 1, 1), (-e * D + D, sc, 0, 1, 1), 'AB', 'x'
    if ty in ('map_out', 'map_in'):                     # zoom-fade: dive into / out of the map
        f = sine(p); return (0, 1 + .09 * e, 0, 1, 1), (0, .94 + .06 * e, 0, f, 1), 'AB', None
    if ty == 'lift':                                    # title slide lifts away, revealing the speaker settling in
        return (0, 1, -e * 1110, 1, 1), (0, 1.05 - .05 * e, 0, 1, .55 + .45 * e), 'BA', 'yA'
    if ty == 'cover':                                   # end card rises over the last shot
        return (0, 1 - .04 * e, 0, 1, 1 - .35 * e), (0, 1, (1 - e) * 1110, 1, 1), 'AB', 'yB'
    raise ValueError(ty)

frames = []
for f in range(N):
    t = f / FPS
    tr = next((x for x in TR if x['t0'] <= t < x['t1']), None)
    if tr is not None:
        pa, pb, order, ax = placements(tr, t)
        na, nb, _, _ = placements(tr, min(tr['t1'], t + 1 / FPS)); qa, qb, _, _ = placements(tr, max(tr['t0'], t - 1 / FPS))
        def blur(cur, nx, pv, axis):
            if axis is None: return 0.0, 0.0
            dx = .5 * abs(nx[0] - pv[0]) / 2; dy = .5 * abs(nx[2] - pv[2]) / 2
            return (dx, 0.0) if axis == 'x' else (0.0, dy)
        mba = blur(pa, na, qa, None if ax in (None, 'yB') else ('x' if ax == 'x' else 'y'))
        mbb = blur(pb, nb, qb, None if ax in (None, 'yA') else ('x' if ax == 'x' else 'y'))
        A = el(tr['a'], t, tuple(pa) + mba); B = el(tr['b'], t, tuple(pb) + mbb)
        frames.append(dict(el=[A, B] if order == 'AB' else [B, A], tr=tr['type']))
        continue
    ch = next((c for c in L['chapters'] if c['t0'] <= t < c['t1']), None)
    if ch is not None and not any(s_['tl_start'] <= t < s_['tl_end'] for s_ in shots.values()):
        frames.append(dict(el=[el(ch['id'], t)], tr=None)); continue
    if ch is not None and ch['id'] == 'slide:end' and t >= [x for x in TR if x['type'] == 'endcut'][0]['t1']:
        frames.append(dict(el=[el('slide:end', t)], tr=None)); continue
    sh = next((s_ for s_ in L['shots'] if s_['tl_start'] <= t < s_['tl_end']), None)
    if sh is None:
        frames.append(dict(el=[el(ch['id'] if ch else 'slide:end', t)], tr=None)); continue
    frames.append(dict(el=[shot_el(sh['id'], t)], tr=None))

json.dump(dict(N=N, fps=FPS, frames=frames), open(f'{W}/vcam.json', 'w'))
# browser copy: the camera of the (single) visible shot, for world-anchored type
def prim(fr):
    s = [e for e in fr['el'] if e[0] == 'shot']
    return s[0] if s else None
js = os.path.join(os.path.dirname(__file__), 'gfx', 'vcam_data.js')
P_ = [prim(fr) for fr in frames]
open(js, 'w').write('window.VCAM = ' + json.dumps({'s': [p[4] if p else 1 for p in P_], 'cx': [p[5] if p else 960 for p in P_],
                                                  'cy': [p[6] if p else 540 for p in P_], 'r': [p[7] if p else 0 for p in P_],
                                                  'p': [p[1] if p else '' for p in P_], 'tr': [1 if fr['tr'] else 0 for fr in frames]}) + ';')
# ---- coverage check: every output pixel of every visible shot must come from inside the source frame --------
bad = 0; worst = 0.0
for fr in frames:
    for e in fr['el']:
        if e[0] != 'shot': continue
        pid, seg, k, s, cx, cy, rot = e[1:8]
        a = math.radians(rot); Rt = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
        for xo, yo in ((0, 0), (1920, 0), (0, 1080), (1920, 1080)):
            p = np.array([cx, cy]) + Rt @ (np.array([xo - 960, yo - 540]) / s)
            o = max(-p[0], p[0] - 1920, -p[1], p[1] - 1080)
            if o > 0.5: bad += 1; worst = max(worst, o)
print('frames', N, 'transitions', len(TR), '| corners outside source:', bad, 'worst', round(worst, 1), 'px')
fz = sum(1 for fr in frames for e in fr['el'] if e[0] == 'shot' and fr['tr'] is None and
         not (shots[e[1]]['safe_in'] - 1e-6 <= (frames.index(fr) / FPS + shots[e[1]]['src_at_tl0']) <= shots[e[1]]['safe_out'] + 1e-6)) if False else 0
# frozen frames outside transitions (should be ~0 except the title-slide head of the intro)
frozen = []
for f, fr in enumerate(frames):
    if fr['tr']: continue
    for e in fr['el']:
        if e[0] != 'shot': continue
        sh = shots[e[1]]; st = f / FPS + sh['src_at_tl0']
        if st < sh['safe_in'] - 1e-6 or st > sh['safe_out'] + 1e-6: frozen.append((f, e[1]))
from itertools import groupby
runs = [(k, len(list(g))) for k, g in groupby([x[1] for x in frozen])]
print('frozen frames outside transitions:', len(frozen), runs[:10])
