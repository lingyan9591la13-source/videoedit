"""SFX stem: studio SFX (Mixkit, free licence) peak-aligned to the motion-graphics events.
Revision 4: levels are set as a mix. Each sound is normalised by its measured short-window loudness (max 100 ms,
K-weighted, BS.1770) to a per-class target relative to the dialogue anchor (mixcfg.SFX_TGT), with a peak ceiling so
very short transients never snap. Per-cue offsets below are small trims from that target."""
import os, sys, json, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
from mixcfg import DIA_LUFS, SFX_TGT, l100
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
# library: file id, peak position (s) inside the file
LIB = {
 'air':    ('1489', .72), 'soft': ('1471', .44), 'short': ('168', .33), 'wind': ('2632', .43),
 'long':   ('1474', 1.17), 'pop': ('3005', .03), 'click': ('1120', .10), 'tick': ('2568', .01),
 'chime':  ('1107', .30), 'paper': ('1530', .36), 'page': ('1104', .14), 'riser': ('790', 2.54),
 'hit':    ('2299', .09), 'impact': ('2903', .94),
}
_cache = {}
GAIN = {}
def load(name):
    if name in _cache: return _cache[name]
    fid, pk = LIB[name]
    x, sr = sf.read(f'{SCR}/sfx48/{fid}.wav', dtype='float32'); assert sr == SR
    x = x if x.ndim > 1 else np.stack([x, x], 1)
    tgt, cap = SFX_TGT[name]
    peak = 20 * np.log10(np.abs(x).max() + 1e-9)
    g = min(DIA_LUFS + tgt - l100(x), cap - peak)          # loudness target, unless that would push the peak past the ceiling
    GAIN[name] = (round(float(g), 1), 'peak-capped' if cap - peak < DIA_LUFS + tgt - l100(x) else 'loudness')
    x = x * 10 ** (g / 20)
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

# ---------- transitions (priority cues: whoosh peaks at the moment of fastest motion) ----------
PRI = []
def pcue(name, t, db=0.0, trim_to=None): PRI.append((t, name, db, trim_to))
LAST_WORD = T['captions'][-1]['t1']
for tr in T['transitions']:
    mid = (tr['t0'] + tr['t1']) / 2; ty = tr['type']
    if ty == 'cut': continue                                               # camera switch: no sound
    if ty == 'rise': pcue('air', mid, 0)
    elif ty == 'slide': pcue('soft', mid, 0)
    elif ty == 'chapter_out': pcue('air', mid, +1); pcue('hit', tr['t1'] - .04, 0)
    elif ty == 'chapter_in': pcue('wind', mid, 0)
    elif ty in ('map_out', 'map_in'): pcue('soft', mid, -1)
    elif ty == 'lift': pcue('air', mid, -1)
    elif ty == 'cover': pcue('long', tr['t1'] + .2, 0); pcue('impact', tr['t1'] + .4, 0)
    elif ty == 'endcut':
        # hard cut to the end card on 「員」 while her voice carries over: nothing may sit on the word, so the
        # button lands after 謝謝委員 is finished, on the music's last hit (its 0.9 s swell is trimmed so it starts after the word)
        fit = json.load(open(f'{A}/bgm_fit.json')) if os.path.exists(f'{A}/bgm_fit.json') else {}
        b = fit.get('final_accent')
        if b is not None and LAST_WORD + .25 <= b <= T['total'] - .8:
            pcue('impact', b, 0, trim_to=.10)                    # lock the button to the track's own final hit
        else:
            pcue('impact', LAST_WORD + .12, 0, trim_to=.10)
# keep transition sounds off the first syllable of every line: peaks land >= 0.28 s before the first word
PRE = json.load(open(f'{A}/onset_pre.json')) if os.path.exists(f'{A}/onset_pre.json') else {}
firsts = [p['tl_in'] - PRE.get(p['id'], 0) for p in T['pieces']]
fixed = []
for (t, name, db, tr) in PRI:
    for fw in firsts:
        if fw - .28 < t < fw + .35:
            t, db = fw - .28, db - 3                     # pull it ahead of the word and soften it
    fixed.append((t, name, db, tr))
PRI[:] = fixed
# opening title slide: riser into the title landing, soft settle
pcue('riser', .62, 0, trim_to=.45); pcue('hit', .64, -1); pcue('soft', 1.05, -5)
# ---------- graphics events exported by the motion-graphics engine (gfx/cues.js) ----------
EV = json.load(open(f'{W}/gfx_cues.json'))
MAP = {'photo': ('page', 0), 'block': ('pop', 0), 'hero': ('hit', -6), 'count': ('tick', 0), 'check': ('chime', 0), 'item': ('click', 0),
       'pop': ('pop', -2), 'mark': ('paper', 0), 'wipe': ('short', 0), 'draw': ('short', 0)}
for e in EV:
    if e['type'] not in MAP: continue
    name, db = MAP[e['type']]
    if e['type'] == 'hero': cue('soft', e['t'] - .05, -4)
    cue(name, e['t'] + (.08 if e['type'] in ('block', 'wipe') else 0), db)
# de-clutter: small UI cues (click/tick) never sit within 0.5 s of any other cue; pops never within 0.35 s of a pop
PENDING.sort()
kept = list(PRI)
for t, name, db, tr in PENDING:
    if any(abs(t - k[0]) < .45 for k in PRI): continue                 # never compete with a transition whoosh
    near = [k for k in kept if abs(k[0] - t) < (.6 if name in ('click', 'tick') else .5 if name in ('paper', 'short') else .35 if name == 'pop' else 0)]
    if name in ('click', 'tick', 'paper', 'short') and near: continue
    if name == 'pop' and any(k[1] == 'pop' for k in near): continue
    kept.append((t, name, db, tr))
for t, name, db, tr in kept: place(name, t, db, tr)
sf.write(f'{A}/sfx.wav', out, SR, subtype='FLOAT')
json.dump(sorted(cues), open(f'{A}/sfx_cues.json', 'w'), indent=0)
print(len(cues), 'cues; peak', round(20 * np.log10(np.abs(out).max() + 1e-9), 1), 'dBFS')
print('class gains (dB):', {k: v for k, v in sorted(GAIN.items())})
json.dump(GAIN, open(f'{A}/sfx_gains.json', 'w'))
