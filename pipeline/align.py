"""Pinyin DP alignment of ASR tokens (with timestamps) to the spoken script."""
import json, os, re
from pypinyin import lazy_pinyin, Style

SCR = os.environ.get('SCR', '')
W = f'{SCR}/work'

def py(ch):
    if re.match(r'[一-鿿]', ch):
        p = lazy_pinyin(ch, style=Style.NORMAL)[0]
        # merge common Taiwanese-Mandarin / ASR confusions (zh/z, ch/c, sh/s, n/l, -ng/-n)
        p = re.sub(r'^zh', 'z', p); p = re.sub(r'^ch', 'c', p); p = re.sub(r'^sh', 's', p)
        p = re.sub(r'ng$', 'n', p); p = re.sub(r'^n', 'l', p)
        return p
    return '#'  # latin / digits wildcard

def load_tokens(clip, t0, t1):
    segs = json.load(open(f'{W}/asr/{clip}.json'))
    toks = []
    for s in segs:
        tk = s['tokens']
        for i, t in enumerate(tk):
            if t0 <= t['s'] <= t1:
                txt = t['t'].strip()
                if not txt: continue
                nxt = tk[i+1]['s'] if i + 1 < len(tk) else s['end']
                for j, ch in enumerate(txt) if re.match(r'^[一-鿿]+$', txt) else [(0, txt)]:
                    toks.append({'ch': ch, 's': t['s'], 'e': min(nxt, t['s'] + 0.45), 'p': py(ch[0]) if re.match(r'[一-鿿]', ch) else '#'})
    # collapse consecutive latin tokens into one wildcard
    out = []
    for t in toks:
        if t['p'] == '#' and out and out[-1]['p'] == '#':
            out[-1]['e'] = t['e']; out[-1]['ch'] += t['ch']
        else:
            out.append(dict(t))
    return out

def sub_cost(a, b):
    if a == b: return 0.0
    if a == '#' or b == '#': return 0.6
    # same final or same initial -> partial
    if a[-2:] == b[-2:] or a[:1] == b[:1]: return 0.55
    return 1.0

def align(script_units, toks):
    """Semi-global alignment: whole script must align, ASR tokens may have free leading/trailing extras."""
    S = []
    for ui, (disp, spoken) in enumerate(script_units):
        for ch in spoken:
            S.append((ui, ch, py(ch)))
    n, m = len(S), len(toks)
    INF = 1e9
    D = [[INF] * (m + 1) for _ in range(n + 1)]
    B = [[None] * (m + 1) for _ in range(n + 1)]
    for j in range(m + 1): D[0][j] = 0.0  # free leading ASR tokens
    for i in range(1, n + 1):
        D[i][0] = D[i-1][0] + 1.0; B[i][0] = 'U'
    for i in range(1, n + 1):
        si = S[i-1][2]
        for j in range(1, m + 1):
            c1 = D[i-1][j-1] + sub_cost(si, toks[j-1]['p'])
            # '#' script wildcard may absorb several latin-ish tokens: allow cheap insertion when script char is '#'
            c2 = D[i-1][j] + 1.0          # script char missing in ASR
            c3 = D[i][j-1] + (0.3 if si == '#' else 1.0)  # extra ASR token
            best = min(c1, c2, c3)
            D[i][j] = best; B[i][j] = 'D' if best == c1 else ('U' if best == c2 else 'L')
    j = min(range(m + 1), key=lambda jj: D[n][jj])  # free trailing ASR tokens
    cost = D[n][j]
    i = n; amap = [None] * n; extras = []
    while i > 0:
        b = B[i][j]
        if b == 'D': amap[i-1] = j - 1; i -= 1; j -= 1
        elif b == 'U': i -= 1
        else: extras.append(j - 1); j -= 1
    return S, amap, cost, sorted(extras)

def unit_timing(script_units, toks):
    S, amap, cost, extras = align(script_units, toks)
    res = []
    for ui, (disp, spoken) in enumerate(script_units):
        idx = [k for k, s in enumerate(S) if s[0] == ui]
        mapped = [amap[k] for k in idx if amap[k] is not None]
        exact = sum(1 for k in idx if amap[k] is not None and sub_cost(S[k][2], toks[amap[k]]['p']) == 0)
        if mapped:
            t0 = toks[min(mapped)]['s']; t1 = toks[max(mapped)]['e']
            heard = ''.join(toks[x]['ch'] for x in range(min(mapped), max(mapped) + 1))
        else:
            t0 = t1 = None; heard = ''
        res.append({'unit': ui, 'disp': disp, 't0': t0, 't1': t1, 'match': exact / max(1, len(idx)), 'heard': heard})
    # extra ASR tokens inside the aligned span = spoken deviations
    span = [a for a in amap if a is not None]
    inner_extras = [x for x in extras if span and min(span) < x < max(span)]
    return res, cost / max(1, len(S)), inner_extras
