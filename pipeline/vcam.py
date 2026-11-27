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
# transition styles: scale dip at mid-move (the "slide deck" feel), gutter between slides (px)
STYLE = {'push': (0.035, 28), 'deck': (0.085, 64), 'chapter_out': (0.07, 64), 'chapter_in': (0.07, 64), 'end': (0.085, 64)}

def ease(x): x = min(1, max(0, x)); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2

def cam(pid, t):
    fr = dict(L['frame'][pid])
    for (apid, t0, t1, a, b) in L['accents']:
        if apid == pid and t < t1:
            e = ease((t - t0) / (t1 - t0))
            fr = dict(fr, **{k: a[k] + (b[k] - a[k]) * e for k in ('s', 'cx', 'cy')})
    return fr['s'], fr['cx'], fr['cy'], fr['rot']

def shot_el(pid, t, ox=0.0, sc=1.0):
    sh = shots[pid]; seg = sh['seg']
    src_t = min(max(t + sh['src_at_tl0'], sh['safe_in']), sh['safe_out'])       # freeze outside the picture-safe range
    k = int(round((src_t - SEGS[seg]['vin']) * 60)); k = max(0, min(k, int((SEGS[seg]['vout'] - SEGS[seg]['vin']) * 60) - 2))
    s, cx, cy, rot = cam(pid, t)
    return ['shot', pid, seg, k, round(s, 5), round(cx, 3), round(cy, 3), rot, round(ox, 3), round(sc, 5)]

def el(ident, t, ox=0.0, sc=1.0):
    return ['slide', ident, round(ox, 3), round(sc, 5)] if ident.startswith('slide:') else shot_el(ident, t, ox, sc)

def placement(tr, t):
    dip, gut = STYLE[tr['type']]
    p = (t - tr['t0']) / (tr['t1'] - tr['t0']); p = min(1, max(0, p))
    sc = 1 - dip * math.sin(math.pi * p)
    D = (1920 + gut) * sc
    x = -ease(p) * D
    return x, x + D, sc

frames = []
for f in range(N):
    t = f / FPS
    tr = next((x for x in TR if x['t0'] <= t < x['t1']), None)
    if tr is not None:
        xa, xb, sc = placement(tr, t)
        xa2, _, _ = placement(tr, t + 1 / FPS); xa0, _, _ = placement(tr, t - 1 / FPS)
        mb = 0.5 * abs(xa2 - xa0) / 2                                         # 180° shutter
        els = [el(tr['a'], t, xa, sc), el(tr['b'], t, xb, sc)]
        frames.append(dict(el=els, mb=round(mb, 2), tr=tr['type']))
        continue
    # chapter slide holding, end card, or a single shot
    ch = next((c for c in L['chapters'] if c['t0'] <= t < c['t1']), None)
    if ch is not None and not any(s['tl_start'] <= t < s['tl_end'] for s in shots.values()):
        frames.append(dict(el=[['slide', ch['id'], 0.0, 1.0]], mb=0, tr=None)); continue
    if ch is not None and ch['id'] == 'slide:end' and t >= [x for x in TR if x['type'] == 'end'][0]['t1']:
        frames.append(dict(el=[['slide', 'slide:end', 0.0, 1.0]], mb=0, tr=None)); continue
    sh = next((s for s in L['shots'] if s['tl_start'] <= t < s['tl_end']), None)
    if sh is None:
        frames.append(dict(el=[['slide', ch['id'] if ch else 'slide:end', 0.0, 1.0]], mb=0, tr=None)); continue
    frames.append(dict(el=[shot_el(sh['id'], t)], mb=0, tr=None))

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
        _, pid, seg, k, s, cx, cy, rot, ox, sc = e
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
