"""SFX stem: studio SFX (Mixkit, free licence) peak-aligned to the motion-graphics events."""
import os, sys, json, numpy as np, soundfile as sf
SCR = os.environ['SCR']; W = f'{SCR}/work'; A = f'{W}/audio'
SR = 48000
T = json.load(open(f'{W}/timeline.json')); L = json.load(open(f'{W}/layout.json'))
N = int(round(T['total'] * SR))
P = {p['id']: p for p in T['pieces']}
caps = {}
for c in T['captions']: caps.setdefault(c['sec'], []).append(c)
def U(sec, i): c = caps[sec][i]; return c['t0'], c['t1']
def CH(sec, i, ch, nth=0):
    c = caps[sec][i]; n = 0
    for o in c['chars']:
        if o['c'] == ch:
            if n == nth: return o['t']
            n += 1
    return c['t0']
# library: file id, peak position (s) inside the file, target peak level (dBFS)
LIB = {
 'air':    ('1489', .72, -21), 'soft': ('1471', .44, -24), 'short': ('168', .33, -26), 'wind': ('2632', .43, -25),
 'long':   ('1474', 1.17, -26), 'pop': ('3005', .03, -27), 'click': ('1120', .10, -33), 'tick': ('2568', .01, -33),
 'chime':  ('1107', .30, -30), 'paper': ('1530', .36, -27), 'page': ('1104', .14, -28), 'riser': ('790', 2.54, -25),
 'hit':    ('2299', .09, -19), 'impact': ('2903', .94, -24),
}
_cache = {}
def load(name):
    if name in _cache: return _cache[name]
    fid, pk, lvl = LIB[name]
    x, sr = sf.read(f'{SCR}/sfx48/{fid}.wav', dtype='float32'); assert sr == SR
    x = x if x.ndim > 1 else np.stack([x, x], 1)
    x = x * (10 ** (lvl / 20) / (np.abs(x).max() + 1e-9))
    _cache[name] = (x, pk); return _cache[name]
out = np.zeros((N, 2), np.float32); cues = []
PENDING = []
def cue(name, t, db=0.0, trim_to=None):
    PENDING.append((t, name, db, trim_to))
def place(name, t, db=0.0, trim_to=None):
    """place `name` so its peak lands at time t. db = extra gain. trim_to: max seconds before the peak (fades in)."""
    x, pk = load(name); x = x * 10 ** (db / 20)
    start = t - pk
    if trim_to is not None and pk > trim_to:
        cut = int((pk - trim_to) * SR); x = x[cut:].copy(); start = t - trim_to
        n = int(.05 * SR); x[:n] *= np.linspace(0, 1, n)[:, None]
    a = int(round(start * SR))
    if a < 0: x = x[-a:]; a = 0
    b = min(N, a + len(x)); out[a:b] += x[:b - a]; cues.append((round(t, 3), name, db))

# ---------- intro ----------
cue('riser', 1.70, -2, trim_to=1.60); cue('soft', .62); cue('soft', .92, -3); cue('tick', 1.12); cue('hit', 1.70, -2)
# ---------- S01 ----------
cue('pop', U('S01', 1)[0] + .1); cue('pop', U('S01', 2)[0]); cue('click', CH('S01', 2, '法')); cue('click', CH('S01', 2, '雙'))
cue('pop', U('S01', 3)[0], -2); cue('paper', U('S01', 4)[0] - .1); cue('pop', U('S01', 6)[0] - .05)
cue('short', CH('S01', 6, '足') + .1, -4); cue('hit', CH('S01', 6, '牽') + .05, -7); cue('short', U('S01', 7)[0])
cue('riser', CH('S01', 8, '科') - .05, -3, trim_to=1.8); cue('hit', CH('S01', 8, '科') + .05); cue('tick', U('S01', 8)[0])
cue('soft', 23.22, -4)
# ---------- S02 ----------
cue('pop', U('S02', 0)[0]); cue('click', U('S02', 1)[0]); cue('chime', CH('S02', 2, '通'), -2)
cue('pop', U('S02', 3)[0]); cue('click', CH('S02', 3, '優')); cue('click', CH('S02', 3, '佳'))
cue('pop', U('S02', 4)[0]); cue('pop', U('S02', 5)[0]); cue('tick', U('S02', 5)[0] + .15)
cue('soft', U('S02', 6)[0]); cue('click', CH('S02', 7, '比')); cue('click', CH('S02', 7, '轉'))
# ---------- chapter cards ----------
for c in L['chapters']:
    cue('air', c['t'] + .46); cue('hit', c['t'] + .50, -3); cue('short', c['t'] + 1.12, -3)
# ---------- S03 ----------
cue('pop', 45.80); cue('short', 46.4, -6); cue('click', CH('S03', 0, '至')); cue('click', CH('S03', 2, '保')); cue('click', CH('S03', 2, '線'))
cue('soft', CH('S03', 1, '見') - .1, -2); cue('hit', CH('S03', 1, '見') + .1, -4)
cue('pop', U('S03', 3)[0] - .1); cue('tick', CH('S03', 3, '天') - .6); cue('chime', CH('S03', 3, '確')); cue('click', U('S03', 4)[0])
cue('pop', U('S03', 5)[0] - .08); cue('hit', CH('S03', 5, '腦'), -8)
cue('pop', U('S03', 6)[0] - .08); cue('click', CH('S03', 6, '與')); cue('click', CH('S03', 6, '刑'))
# ---------- S04 (route map) ----------
mapT0 = P['S04']['tl_in'] - .2; mapT1 = U('S04', 2)[0] + .05
cue('air', mapT0 + .46, -1); cue('long', CH('S04', 0, '不') - .1 + 1.17, -2); cue('tick', CH('S04', 0, '不')); cue('tick', U('S04', 1)[0])
cue('chime', CH('S04', 1, '轉') - .1, -1); cue('short', mapT1 - .3, -2)
cue('pop', U('S04', 2)[0] + .1); cue('click', U('S04', 3)[0]); cue('chime', CH('S04', 2, '邀'), -3)
cue('pop', U('S04', 4)[0] - .08); cue('tick', CH('S04', 4, '天') - .9); cue('pop', U('S04', 5)[0] - .08); cue('click', U('S04', 6)[0])
# ---------- S05 ----------
cue('pop', 86.36); cue('click', U('S05', 1)[0]); cue('click', CH('S05', 1, '自'))
cue('pop', U('S05', 2)[0]); cue('click', CH('S05', 2, '定')); cue('click', CH('S05', 2, '旁')); cue('hit', U('S05', 3)[0] + .1, -8); cue('click', U('S05', 4)[0])
cue('short', P['S05b']['tl_in'], -2); cue('pop', P['S05b']['tl_in'] + .08); cue('click', U('S05', 5)[0] + .05); cue('click', U('S05', 6)[0]); cue('click', CH('S05', 6, '完'))
# ---------- S06 (zoom accent #2) ----------
cue('air', P['S06']['tl_in'] - .45, -1); cue('hit', CH('S06', 0, '雙') - .05, -1)
cue('pop', CH('S06', 1, '西') - .12); cue('pop', CH('S06', 1, '東') - .12); cue('short', CH('S06', 1, '東') + .35, -6)
cue('pop', U('S06', 2)[0]); cue('click', CH('S06', 2, '國')); cue('click', CH('S06', 2, '精')); cue('click', U('S06', 3)[0] + .05)
cue('pop', U('S06', 4)[0] - .08); cue('click', CH('S06', 4, '科')); cue('click', CH('S06', 4, '法')); cue('chime', CH('S06', 4, '視') - .1, -4)
# ---------- S07 ----------
s7 = P['S07b']['tl_in']
cue('page', s7 + .5); cue('chime', CH('S07', 0, '免'), -3)
cue('pop', U('S07', 2)[0] - .08); cue('tick', CH('S07', 2, '八') - .25); cue('hit', U('S07', 3)[0] + .1, -8)
cue('pop', U('S07', 4)[0] - .08); cue('click', CH('S07', 4, '兩')); cue('click', CH('S07', 4, '中')); cue('click', U('S07', 5)[0])
cue('pop', U('S07', 6)[0] - .08); cue('click', CH('S07', 6, '司')); cue('click', CH('S07', 6, '醫'))
# ---------- S08 ----------
s8 = P['S08']['tl_in']; out1 = U('S08', 2)[0] - .1
cue('pop', s8 + .18); cue('tick', CH('S08', 1, '五')); cue('tick', CH('S08', 1, '七')); cue('click', CH('S08', 1, '以'))
cue('pop', out1 + .08); cue('hit', U('S08', 3)[0] + .15, -7)
cue('riser', CH('S08', 4, '跨') - .05, -2, trim_to=2.0); cue('hit', CH('S08', 4, '跨') + .05); cue('soft', CH('S08', 4, '這'), -6)
cue('soft', CH('S08', 5, '法') - .05, -3); cue('chime', CH('S08', 5, '腦'), -4)
cue('pop', U('S08', 6)[0]); cue('chime', U('S08', 7)[0], -3)
# ---------- end card ----------
cue('air', L['end_card_t'] + .45, -1); cue('impact', L['end_card_t'] + .75, -2)
# de-clutter: small UI cues (click/tick) never sit within 0.5 s of any other cue; pops never within 0.35 s of a pop
PENDING.sort()
kept = []
for t, name, db, tr in PENDING:
    near = [k for k in kept if abs(k[0] - t) < (1.0 if name in ('click', 'tick') else .35 if name == 'pop' else 0)]
    if name in ('click', 'tick') and near: continue
    if name == 'pop' and any(k[1] == 'pop' for k in near): continue
    kept.append((t, name, db, tr))
for t, name, db, tr in kept: place(name, t, db, tr)
sf.write(f'{A}/sfx.wav', out, SR, subtype='FLOAT')
json.dump(sorted(cues), open(f'{A}/sfx_cues.json', 'w'), indent=0)
print(len(cues), 'cues; peak', round(20 * np.log10(np.abs(out).max() + 1e-9), 1), 'dBFS')
