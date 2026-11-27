"""Assemble the output timeline: audio pieces, video shots, captions with per-character times."""
import os, sys, json, re
sys.path.insert(0, os.path.dirname(__file__))
from script_data import SECTIONS
from align import load_tokens, align, sub_cost
from audio_env import onset_before, offset_after
from segments import SEGS

SCR = os.environ['SCR']; W = f'{SCR}/work'
FPS = 60
def q(t):  # quantize to frame grid
    return round(t * FPS) / FPS

# ---- audio pieces (source seconds). gap_before = silence on timeline before this piece's audio in-point.
PIECES = [
 # id,    seg,   sec,  a_in,   a_out,  gap_before, units(section slice)
 ('S01',  'S01', 'S01', 10.07,  31.29,  None, (0, 9)),
 ('S02',  'S02', 'S02', 43.40,  64.19,  0.30, (0, 8)),
 ('S03',  'S03', 'S03', 71.40,  94.16,  0.70, (0, 7)),
 ('S04',  'S04', 'S04', 211.53, 228.23, 0.45, (0, 7)),
 ('S05a', 'S05a','S05', 185.02, 201.61, 0.70, (0, 5)),
 ('S05b', 'S05b','S05', 231.44, 238.34, 0.35, (5, 7)),
 ('S06',  'S06', 'S06', 1.48,   14.76,  0.55, (0, 5)),
 ('S07a', 'S07', 'S07', 62.10,  62.795, 0.70, None),
 ('S07b', 'S07', 'S07', 64.40,  83.08,  0.30, None),
 ('S08',  'S08', 'S08', 150.95, 173.75, 0.50, (0, 8)),
]
INTRO_SRC = 8.30          # S01 video starts here (tl 0)
OUTRO_HOLD_SRC = 175.25   # S08 video runs until here, then end card
END_CARD = 2.6            # seconds of end card after the S08 video

def build():
    pieces = []; tl = 0.0
    for i, (pid, seg, sec, a_in, a_out, gap, us) in enumerate(PIECES):
        if i == 0:
            tl_in = q(a_in - INTRO_SRC)
        else:
            tl_in = q(pieces[-1]['tl_out'] + gap)
        tl_out = q(tl_in + (a_out - a_in))
        pieces.append(dict(id=pid, seg=seg, sec=sec, clip=SEGS[seg]['clip'], a_in=a_in, a_out=a_out, tl_in=tl_in, tl_out=tl_out,
                           off=tl_in - a_in))
    # ---- video shots: each piece's picture runs from previous cut to next cut; cut = next piece tl_in (picture leads by 0)
    # picture cuts lead the incoming audio by CUT_LEAD seconds (L-cut); default 0 = cut on the first syllable
    CUT_LEAD = {'S06': 0.567}   # cut before S05b's post-line look-away; S06 picture (head settle + blink) leads her first word
    cut = lambda q: q['tl_in'] - CUT_LEAD.get(q['id'], 0.0)
    shots = []
    for i, p in enumerate(pieces):
        v_start = 0.0 if i == 0 else cut(pieces[i])
        if i + 1 < len(pieces): v_end = cut(pieces[i + 1])
        else: v_end = q(p['tl_in'] + (OUTRO_HOLD_SRC - p['a_in']))
        shots.append(dict(id=p['id'], seg=p['seg'], clip=p['clip'], tl_start=v_start, tl_end=v_end, src_at_tl0=p['a_in'] - p['tl_in']))
    total = shots[-1]['tl_end'] + END_CARD
    # ---- tokens on the timeline (per section) and caption alignment
    caps = []
    for sec in ['S01', 'S02', 'S03', 'S04', 'S05', 'S06', 'S07', 'S08']:
        toks = []
        for p in pieces:
            if p['sec'] != sec: continue
            for t in load_tokens(p['clip'], p['a_in'], p['a_out']):
                if p['a_in'] - 0.05 <= t['s'] <= p['a_out']:
                    t = dict(t); t['s'] += p['off']; t['e'] = min(t['e'] + p['off'], p['tl_out']); toks.append(t)
        units = SECTIONS[sec]
        S, amap, cost, extras = align(units, toks)
        # per spoken-char time
        n = len(S); times = [None] * n
        for k in range(n):
            if amap[k] is not None: times[k] = toks[amap[k]]['s']
        # interpolate gaps
        known = [k for k in range(n) if times[k] is not None]
        for k in range(n):
            if times[k] is None:
                lo = max([j for j in known if j < k], default=None); hi = min([j for j in known if j > k], default=None)
                if lo is None: times[k] = times[hi] - 0.18 * (hi - k)
                elif hi is None: times[k] = times[lo] + 0.18 * (k - lo)
                else: times[k] = times[lo] + (times[hi] - times[lo]) * (k - lo) / (hi - lo)
        # unit timing
        for ui, (disp, spoken) in enumerate(units):
            ks = [k for k in range(n) if S[k][0] == ui]
            sp_times = [times[k] for k in ks]
            # end time: token end of last mapped char
            last = [amap[k] for k in ks if amap[k] is not None]
            t_end = toks[max(last)]['e'] if last else sp_times[-1] + 0.25
            # map display chars -> spoken chars by CJK anchors
            dchars = []
            si = 0
            sp = spoken
            j = 0; run = []
            for c in disp:
                if re.match(r'[一-鿿]', c):
                    # advance spoken pointer to this char
                    k = sp.find(c, j)
                    if k < 0: k = j
                    tt = sp_times[min(k, len(sp_times) - 1)]
                    # flush pending non-CJK run with times between j..k
                    for r in run: dchars.append((r, sp_times[min(j, len(sp_times) - 1)]))
                    run = []
                    dchars.append((c, tt)); j = k + 1
                else:
                    run.append(c)
            for r in run: dchars.append((r, sp_times[min(j, len(sp_times) - 1)] if j < len(sp_times) else t_end))
            caps.append(dict(sec=sec, unit=ui, text=disp, t0=sp_times[0], t1=t_end, chars=[{'c': c, 't': round(t, 3)} for c, t in dchars]))
    # caption display windows: appear slightly before speech, hold until next caption or +0.5s
    caps.sort(key=lambda c: c['t0'])
    for i, c in enumerate(caps):
        c['show'] = round(c['t0'] - 0.12, 3)
        nxt = caps[i + 1]['t0'] - 0.12 if i + 1 < len(caps) else c['t1'] + 0.6
        c['hide'] = round(min(c['t1'] + 0.55, nxt), 3)
    return dict(pieces=pieces, shots=shots, captions=caps, total=total, fps=FPS)

if __name__ == '__main__':
    T = build()
    json.dump(T, open(f'{W}/timeline.json', 'w'), ensure_ascii=False, indent=1)
    for p in T['pieces']: print(f"{p['id']:5s} {p['clip']} src {p['a_in']:7.2f}-{p['a_out']:7.2f} -> tl {p['tl_in']:7.3f}-{p['tl_out']:7.3f}")
    print('TOTAL', round(T['total'], 2), 's')
    for c in T['captions']:
        print(f"{c['show']:7.2f}-{c['hide']:7.2f} [{c['sec']}] {c['text']}   first:{c['chars'][0]['t']:.2f} last:{c['chars'][-1]['t']:.2f}")
