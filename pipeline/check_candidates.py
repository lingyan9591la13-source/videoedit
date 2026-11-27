import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from script_data import SECTIONS
from align import load_tokens, unit_timing

CANDS = {
 'S01': [('C138', 10.0, 31.5), ('C142', 15.5, 37.5), ('C139', 5.5, 30.0)],
 'S02': [('C139', 43.0, 64.5), ('C142', 42.0, 66.0)],
 'S03': [('C142', 71.5, 95.5), ('C139', 137.3, 159.5)],
 'S04': [('C142', 101.3, 122.0), ('C142', 124.3, 135.0), ('C139', 211.4, 228.5)],
 'S05': [('C142', 214.0, 238.5), ('C142', 185.0, 209.8), ('C139', 278.7, 302.3)],
 'S06': [('C140', 1.5, 15.0), ('C142', 245.6, 261.5)],
 'S07': [('C141', 62.1, 83.2), ('C142', 267.5, 296.8)],
 'S08': [('C141', 150.8, 173.8), ('C142', 303.3, 327.7)],
}
for sec, cands in CANDS.items():
    for clip, a, b in cands:
        toks = load_tokens(clip, a, b)
        res, ncost, extras = unit_timing(SECTIONS[sec], toks)
        print(f'### {sec} {clip} [{a}-{b}]  norm_cost={ncost:.3f}  extra_tokens_inside={"".join(toks[x]["ch"] for x in extras)}')
        for r in res:
            t0 = f"{r['t0']:7.2f}" if r['t0'] is not None else '   None'
            t1 = f"{r['t1']:7.2f}" if r['t1'] is not None else '   None'
            print(f"   {t0}-{t1}  m={r['match']:.2f}  {r['disp']}  <= {r['heard']}")
