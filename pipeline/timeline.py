"""Assemble the output timeline (revision 2): audio pieces, shot windows with picture-safe source ranges,
slide-style transitions, chapter slides and captions with per-character times.

Picture rule: a shot's source time is clamped to [safe_in, safe_out]. Outside that window the frame freezes, so the
viewer never sees her lean to the camera to start/stop the recording (it only happens during a moving transition)."""
import os, sys, json, re
sys.path.insert(0, os.path.dirname(__file__))
from script_data import SECTIONS
from align import load_tokens, align, sub_cost
from segments import SEGS

SCR = os.environ['SCR']; W = f'{SCR}/work'
FPS = 60
def q(t):  # quantize to frame grid
    return round(t * FPS) / FPS

# ---- audio pieces (source seconds) --------------------------------------------------------------------------
# a_out = where the last syllable has fully decayed (energy < noise floor + 6 dB), never into the next word.
# transition INTO each piece: lift (title), cut (camera switch inside a section), rise (new section), chapter / map
# (slide pushed in, then pushed out to the speaker), slide (speaker changes side), hidden (splice under a slide).
#  id      seg     sec    a_in     a_out    gap   safe_in  safe_out   transition
PIECES = [
 ('S01a', 'N01a', 'S01', 2.08,   5.74,   None, 1.10,   6.40,   'lift'),
 ('S01b', 'N01b', 'S01', 18.47,  36.62,  0.16, 17.80,  36.75,   'cut'),
 ('S02',  'S02',  'S02', 43.40,  64.00,  0.85, 42.95,  64.75,   'rise'),
 ('S03',  'S03',  'S03', 71.40,  94.10,  0.80, 70.80,  93.95,   'chapter'),
 ('S04',  'S04',  'S04', 211.53, 228.05, 0.65, 210.90, 227.95,  'map'),
 ('S05a', 'S05a', 'S05', 184.99, 201.56, 0.80, 184.40, 202.20,  'chapter'),
 ('S05b', 'N05b', 'S05', 295.69, 301.93, 0.35, 295.10, 301.92,  'slide'),
 ('S06a', 'N06a', 'S06', 245.83, 251.90, 0.85, 245.80, 252.60,  'rise'),
 ('S06b', 'S06',  'S06', 7.43,   14.70,  0.30, 7.00,   14.68,   'cut'),
 ('S07a', 'S07',  'S07', 62.05,  62.795, 0.80, 62.10,  62.80,   'chapter'),
 ('S07b', 'S07',  'S07', 64.40,  69.49,  0.12, 63.60,  70.20,   'hidden'),
 ('S07c', 'N07c', 'S07', 280.51, 285.96, 0.28, 280.00, 286.60,  'cut'),
 ('S07d', 'S07',  'S07', 75.95,  82.94,  0.28, 75.50,  82.95,   'cut'),
 ('S08a', 'S08',  'S08', 150.83, 162.90, 0.85, 150.30, 163.30,  'rise'),
 ('S08b', 'N08b', 'S08', 316.16, 323.20, 0.28, 315.75, 323.80,  'cut'),
 ('S08c', 'S08',  'S08', 170.44, 173.77, 0.28, 170.35, 175.60,  'cut'),
]
INTRO_LEAD = 2.45          # timeline time of the first word (title slide lifts away 1.9-2.75 s)
TITLE_LIFT = (1.90, 2.75)
OUTRO_HOLD = 1.60          # picture stays on her after 「謝謝委員」 has fully decayed, then the end card covers
END_CARD = 3.20            # seconds of end card (her last syllable finishes over it, then the music resolves)
DUR = {'rise': 0.75, 'chapter_out': 0.70, 'chapter_in': 0.70, 'map_out': 0.65, 'map_in': 0.65, 'slide': 0.50, 'cover': 0.90}
TAIL = 0.12                # section transitions start this long after the last syllable has decayed
# revision 5: chapter cards are crisp and land back on the speaker as she starts the next line. 0.52 s push out,
# a short hold, 0.50 s push back that starts 0.20 s before her first word (card 04 waits for the hidden splice).
# Her voice is never moved; only the card gets shorter.
CARD = dict(out_dur=.52, in_dur=.50, in_at=-.20)
CHAPTERS = {
 'S03':  dict(part='02', title='海外連結', en='OVERSEAS PARTNERS', sub='美西 UCSB　→　美東 Rutgers', **CARD),
 'S04':  dict(part='map', in_at=4.05),     # route map slide (美西 → 美東) during 「12 月下旬不離境，透過 J-1 同類別轉換」
 'S05a': dict(part='03', title='企劃內容', en='PLAN & METHODS', sub='行前準備　·　在美執行　·　雙向交流', **CARD),
 'S07a': dict(part='04', title='企劃成果', en='OUTCOMES & IMPACT', sub='公共轉譯　·　經費必要性', **CARD),
}
MIN_HOLD = .15             # seconds the chapter card stands still between its two pushes

def build():
    pieces = []
    for i, (pid, seg, sec, a_in, a_out, gap, s_in, s_out, tr) in enumerate(PIECES):
        tl_in = q(INTRO_LEAD) if i == 0 else q(pieces[-1]['tl_out'] + gap)
        tl_out = q(tl_in + (a_out - a_in))
        S = SEGS[seg]
        s_in, s_out = max(s_in, S['vin']), min(s_out, S['vout'] - 1 / 60)
        pieces.append(dict(id=pid, seg=seg, sec=sec, clip=S['clip'], a_in=a_in, a_out=a_out, tl_in=tl_in, tl_out=tl_out,
                           off=tl_in - a_in, safe_in=s_in, safe_out=s_out, tr=tr))
    P_ = {p['id']: p for p in pieces}
    def out_start(a):   # after her last syllable has decayed, but before she leans to the camera
        return q(min(a['tl_out'] + TAIL, a['safe_out'] + a['off'] - 0.05))
    trans = [dict(type='lift', t0=TITLE_LIFT[0], t1=TITLE_LIFT[1], a='slide:title', b=pieces[0]['id'])]
    chapters = [dict(id='slide:title', part='title', t0=0.0, t1=TITLE_LIFT[1])]
    for i in range(1, len(pieces)):
        a, b = pieces[i - 1], pieces[i]
        if b['tr'] == 'hidden':
            continue
        if b['tr'] == 'cut':                                     # camera switch: a few frames before her next syllable
            tc = q(max(b['tl_in'] - 0.05, a['tl_out'] + 0.02))
            trans.append(dict(type='cut', t0=tc, t1=tc, a=a['id'], b=b['id']))
        elif b['tr'] in ('rise', 'slide'):
            d = DUR[b['tr']]; t0 = out_start(a); trans.append(dict(type=b['tr'], t0=t0, t1=q(t0 + d), a=a['id'], b=b['id']))
        elif b['tr'] in ('chapter', 'map'):
            c = dict(CHAPTERS[b['id']]); k = 'map' if b['tr'] == 'map' else 'chapter'
            nxt = pieces[i + 1] if (i + 1 < len(pieces) and pieces[i + 1]['tr'] == 'hidden') else b
            t0 = out_start(a)
            d_out = c.pop('out_dur', DUR[k + '_out']); d_in = c.pop('in_dur', DUR[k + '_in']); in_at = c.get('in_at', 0.45)
            if nxt is not b:                 # a hidden splice follows: the card covers it, the push starts just before it
                t_in0 = q(nxt['tl_in'] + min(in_at, 0.05))
            else:
                t_in0 = q(b['tl_in'] + in_at)
            t_in0 = q(max(t_in0, t0 + d_out + MIN_HOLD))
            trans.append(dict(type=k + '_out', t0=t0, t1=q(t0 + d_out), a=a['id'], b='slide:' + c['part']))
            trans.append(dict(type=k + '_in', t0=t_in0, t1=q(t_in0 + d_in), a='slide:' + c['part'], b=nxt['id']))
            c.update(t0=t0, t1=q(t_in0 + d_in), id='slide:' + c['part'], sec=b['sec']); chapters.append(c)
    # freezes may only happen while the picture is moving (never on a cut)
    for t in trans:
        d = t['t1'] - t['t0']
        if d <= 0: continue
        lo = (P_[t['a']]['safe_out'] + P_[t['a']]['off'] - 0.05) if t['a'] in P_ else 1e9    # must start by this
        hi = (P_[t['b']]['safe_in'] + P_[t['b']]['off'] + 0.05) if t['b'] in P_ else -1e9    # must end after this
        t0 = min(t['t0'], lo); t1 = max(t0 + d, hi)
        if t1 - t0 > d and t0 + d >= hi: t1 = t0 + d
        if t0 < t['t0'] and t1 - d > t0 and hi < t0 + d: t1 = t0 + d
        t['t0'], t['t1'] = q(t0), q(t1)
    for c in chapters:
        if c['id'] == 'slide:title': continue
        c['t0'] = [t['t0'] for t in trans if t['b'] == c['id']][0]; c['t1'] = [t['t1'] for t in trans if t['a'] == c['id']][0]
    last = pieces[-1]
    # ending: the picture cuts straight to the end card as she starts 「員」; the audio finishes the word over the card
    toks = [t for t in load_tokens(last['clip'], last['a_in'], last['a_out']) if t['ch'] == '員']
    t_end0 = q(toks[-1]['s'] + last['off'] - 0.03) if toks else q(last['tl_out'] + OUTRO_HOLD)
    trans.append(dict(type='endcut', t0=t_end0, t1=t_end0, a=last['id'], b='slide:end'))
    total = q(t_end0 + END_CARD)
    chapters.append(dict(id='slide:end', part='end', t0=t_end0, t1=total))
    # ---- shot windows: from the start of the transition that brings it in, to the end of the one that takes it out
    shots = []
    audio_only = {pieces[i - 1]['id'] for i in range(1, len(pieces)) if pieces[i]['tr'] == 'hidden'}   # picture never shown (S07a)
    for p in pieces:
        if p['id'] in audio_only:
            continue
        tin = [t for t in trans if t['b'] == p['id']]; tout = [t for t in trans if t['a'] == p['id']]
        t0 = tin[0]['t0'] if tin else 0.0
        t1 = tout[0]['t1'] if tout else total
        shots.append(dict(id=p['id'], seg=p['seg'], clip=p['clip'], tl_start=t0, tl_end=t1, src_at_tl0=p['a_in'] - p['tl_in'],
                          safe_in=p['safe_in'], safe_out=p['safe_out'],
                          clean0=tin[0]['t1'] if tin else 0.0, clean1=tout[0]['t0'] if tout else total))
    # S07a (audio only) shares the S07 take; S07b's picture covers the splice under the chapter slide
    # ---- tokens on the timeline (per section) and caption alignment -------------------------------------------
    caps = []
    for sec in ['S01', 'S02', 'S03', 'S04', 'S05', 'S06', 'S07', 'S08']:
        toks = []
        for p in pieces:
            if p['sec'] != sec: continue
            for t in load_tokens(p['clip'], p['a_in'], p['a_out']):
                if p['a_in'] - 0.05 <= t['s'] <= p['a_out']:
                    t = dict(t); t['s'] += p['off']; t['e'] = min(t['e'] + p['off'], p['tl_out']); toks.append(t)
        toks.sort(key=lambda t: t['s'])
        units = SECTIONS[sec]
        S, amap, cost, extras = align(units, toks)
        n = len(S); times = [None] * n
        for k in range(n):
            if amap[k] is not None: times[k] = toks[amap[k]]['s']
        known = [k for k in range(n) if times[k] is not None]
        for k in range(n):
            if times[k] is None:
                lo = max([j for j in known if j < k], default=None); hi = min([j for j in known if j > k], default=None)
                if lo is None: times[k] = times[hi] - 0.18 * (hi - k)
                elif hi is None: times[k] = times[lo] + 0.18 * (k - lo)
                else: times[k] = times[lo] + (times[hi] - times[lo]) * (k - lo) / (hi - lo)
        for ui, (disp, spoken) in enumerate(units):
            ks = [k for k in range(n) if S[k][0] == ui]
            sp_times = [times[k] for k in ks]
            last_ = [amap[k] for k in ks if amap[k] is not None]
            t_end = toks[max(last_)]['e'] if last_ else sp_times[-1] + 0.25
            dchars = []; sp = spoken; j = 0; run = []
            for c in disp:
                if re.match(r'[一-鿿]', c):
                    k = sp.find(c, j)
                    if k < 0: k = j
                    tt = sp_times[min(k, len(sp_times) - 1)]
                    for r in run: dchars.append((r, sp_times[min(j, len(sp_times) - 1)]))
                    run = []
                    dchars.append((c, tt)); j = k + 1
                else:
                    run.append(c)
            for r in run: dchars.append((r, sp_times[min(j, len(sp_times) - 1)] if j < len(sp_times) else t_end))
            caps.append(dict(sec=sec, unit=ui, text=disp, t0=sp_times[0], t1=t_end, chars=[{'c': c, 't': round(t, 3)} for c, t in dchars]))
    caps.sort(key=lambda c: c['t0'])
    for i, c in enumerate(caps):
        c['show'] = round(c['t0'] - 0.12, 3)
        nxt = caps[i + 1]['t0'] - 0.12 if i + 1 < len(caps) else c['t1'] + 0.6
        c['hide'] = round(min(c['t1'] + 0.55, nxt), 3)
    return dict(pieces=pieces, shots=shots, transitions=trans, chapters=chapters, captions=caps, total=total, fps=FPS)

if __name__ == '__main__':
    T = build()
    json.dump(T, open(f'{W}/timeline.json', 'w'), ensure_ascii=False, indent=1)
    for p in T['pieces']:
        print(f"{p['id']:5s} {p['clip']} src {p['a_in']:7.2f}-{p['a_out']:7.2f} -> tl {p['tl_in']:7.3f}-{p['tl_out']:7.3f}  safe [{p['safe_in']:.2f},{p['safe_out']:.2f}]  {p['tr']}")
    print('--- shots')
    for s in T['shots']:
        a = s['tl_start'] + s['src_at_tl0']; b = s['tl_end'] + s['src_at_tl0']
        fr0 = max(0, s['safe_in'] - a); fr1 = max(0, b - s['safe_out'])
        print(f"{s['id']:5s} tl {s['tl_start']:7.3f}-{s['tl_end']:7.3f} clean {s['clean0']:7.3f}-{s['clean1']:7.3f} src {a:7.2f}-{b:7.2f}  freeze head {fr0:.2f}s tail {fr1:.2f}s")
    print('--- transitions')
    for t in T['transitions']: print(f"{t['type']:12s} {t['t0']:7.3f}-{t['t1']:7.3f}  {t['a']} -> {t['b']}")
    print('TOTAL', round(T['total'], 2), 's')
    for c in T['captions'][:4] + T['captions'][-3:]:
        print(f"{c['show']:7.2f}-{c['hide']:7.2f} [{c['sec']}] {c['text']}")
