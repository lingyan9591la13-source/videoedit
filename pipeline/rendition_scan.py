"""Find EVERY rendition of every caption unit across all takes and score it:
fluency (match, restarts/extra tokens, mid-phrase hesitations), script-reading (gaze deviation), motion.
Output work/renditions.json"""
import os, sys, json, re, subprocess, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from script_data import SECTIONS
from align import py, sub_cost
SCR = os.environ['SCR']; W = f'{SCR}/work'
CLIPS = ['C138', 'C139', 'C140', 'C141', 'C142']

def take_tokens(clip):
    segs = json.load(open(f'{W}/asr/{clip}.json')); out = []
    for s in segs:
        tk = s['tokens']
        for i, t in enumerate(tk):
            txt = t['t'].strip()
            if not txt: continue
            nxt = tk[i + 1]['s'] if i + 1 < len(tk) else s['end']
            if re.match(r'^[一-鿿]+$', txt):
                for ch in txt: out.append(dict(ch=ch, s=t['s'], e=min(nxt, t['s'] + .45), p=py(ch)))
            else:
                if out and out[-1]['p'] == '#': out[-1]['e'] = min(nxt, t['s'] + .45); out[-1]['ch'] += txt
                else: out.append(dict(ch=txt, s=t['s'], e=min(nxt, t['s'] + .45), p='#'))
    return out

def local_align(q, toks):
    """Smith-Waterman: best local alignment of query pinyin list q in token list; returns list of (score, i0, i1, matches, extras)."""
    n, m = len(q), len(toks)
    H = np.zeros((n + 1, m + 1)); Bk = np.zeros((n + 1, m + 1), np.int8)
    MATCH, MIS, GAP = 2.0, -1.2, -1.0
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            c = sub_cost(q[i - 1], toks[j - 1]['p'])
            d = H[i - 1, j - 1] + (MATCH if c == 0 else (0.4 if c < 1 else MIS))
            u = H[i - 1, j] + GAP; l = H[i, j - 1] + (GAP * .5 if q[i - 1] == '#' else GAP)
            best = max(0, d, u, l); H[i, j] = best; Bk[i, j] = 0 if best == 0 else (1 if best == d else (2 if best == u else 3))
    hits = []
    # collect several non-overlapping strong local maxima (multiple renditions in one take)
    Hc = H.copy()
    for _ in range(8):
        i, j = np.unravel_index(np.argmax(Hc[n:n + 1, :]) + n * (m + 1), H.shape) if False else (n, int(np.argmax(H[n])))
        # use row n (whole query consumed) maxima
        row = H[n].copy()
        for (a, b) in [(h[1], h[2]) for h in hits]: row[max(0, a):b + 2] = 0
        j = int(np.argmax(row)); sc = row[j]
        if sc < 2.0 * n * .55: break
        ii, jj = n, j; matched = 0; extras = 0
        while ii > 0 and jj > 0 and H[ii, jj] > 0:
            bk = Bk[ii, jj]
            if bk == 1:
                if sub_cost(q[ii - 1], toks[jj - 1]['p']) == 0: matched += 1
                ii -= 1; jj -= 1
            elif bk == 2: ii -= 1
            elif bk == 3: extras += 1; jj -= 1
            else: break
        hits.append((float(sc), jj, j - 1, matched, extras, ii))
    return hits

G = {}
def gaze_window(clip, t0, t1):
    """head-compensated gaze deviation stats for a source time window, using the full-take landmark track if present."""
    p = f'{W}/gaze_full/{clip}.npz'
    if not os.path.exists(p): return None
    if clip not in G: G[clip] = np.load(p)
    g = G[clip]; t = g['t']
    sel = (t >= t0) & (t <= t1) & g['good']
    if sel.sum() < 10: return None
    ex = g['ex'][sel]
    return dict(rms=float(np.sqrt(np.mean(ex ** 2))), p95=float(np.percentile(np.abs(ex), 95)), sacc=float(np.mean(np.abs(np.diff(ex)) > .02) * 60),
                move=float(np.percentile(g['move'][sel], 95)))

if __name__ == '__main__':
    TK = {c: take_tokens(c) for c in CLIPS}
    res = {}
    for sec, units in SECTIONS.items():
        for ui, (disp, spoken) in enumerate(units):
            q = [py(ch) for ch in spoken]
            rows = []
            for c in CLIPS:
                toks = TK[c]
                for sc, j0, j1, matched, extras, qi in local_align(q, toks):
                    if j0 > j1: continue
                    t0, t1 = toks[j0]['s'], toks[j1]['e']
                    times = [toks[k]['s'] for k in range(j0, j1 + 1)]
                    gaps = np.diff(times) if len(times) > 1 else np.array([0])
                    rows.append(dict(clip=c, t0=round(t0, 3), t1=round(t1, 3), match=round(matched / len(q), 3), extras=int(extras),
                                     maxgap=round(float(gaps.max()), 3), dur=round(t1 - t0, 3), heard=''.join(toks[k]['ch'] for k in range(j0, j1 + 1)),
                                     gaze=gaze_window(c, t0, t1)))
            rows.sort(key=lambda r: (-r['match'], r['extras']))
            res[f'{sec}:{ui}'] = dict(text=disp, renditions=rows)
    json.dump(res, open(f'{W}/renditions.json', 'w'), ensure_ascii=False, indent=1)
    for k, v in res.items():
        print(f"\n## {k} {v['text']}")
        for r in v['renditions'][:6]:
            gz = r['gaze']; gs = f"gaze rms {gz['rms']:.3f} p95 {gz['p95']:.3f} move {gz['move']:.1f}" if gz else 'gaze n/a'
            print(f"  {r['clip']} {r['t0']:7.2f}-{r['t1']:7.2f} match {r['match']:.2f} extra {r['extras']} maxgap {r['maxgap']:.2f}  {gs}  [{r['heard']}]")
