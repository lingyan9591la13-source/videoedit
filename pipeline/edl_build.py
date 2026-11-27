"""Build the edit decision list with audio-snapped in/out points."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from script_data import SECTIONS
from align import load_tokens, unit_timing
from audio_env import onset_before, offset_after, ascii, env, noise_floor

# (seg_id, section, clip, search_t0, search_t1, unit_range)  unit_range = slice of the section's caption units
PLAN = [
 ('S01',  'S01', 'C138', 10.0, 31.5,   (0, 9)),
 ('S02',  'S02', 'C139', 43.0, 64.5,   (0, 8)),
 ('S03',  'S03', 'C142', 71.3, 95.5,   (0, 7)),
 ('S04',  'S04', 'C139', 211.3, 228.6, (0, 7)),
 ('S05a', 'S05', 'C142', 184.8, 202.2, (0, 5)),
 ('S05b', 'S05', 'C142', 231.2, 238.6, (5, 7)),
 ('S06',  'S06', 'C140', 1.3, 15.0,    (0, 5)),
 ('S07',  'S07', 'C141', 61.9, 83.3,   (0, 7)),
 ('S08',  'S08', 'C141', 150.7, 174.0, (0, 8)),
]
out = []
for seg, sec, clip, a, b, (u0, u1) in PLAN:
    units = SECTIONS[sec][u0:u1]
    toks = load_tokens(clip, a, b)
    res, ncost, extras = unit_timing(units, toks)
    t_first = res[0]['t0']; t_last = res[-1]['t1']
    on = onset_before(clip, t_first + 0.05)
    off = offset_after(clip, t_last - 0.05)
    print(f'## {seg} {clip}  tokens {t_first:.2f}-{t_last:.2f}  audio on={on:.2f} off={off:.2f}  dur={off-on:.2f}s  ncost={ncost:.3f}')
    print('   ', ascii(clip, on - 0.3, off + 0.3, 0.05))
    out.append({'seg': seg, 'sec': sec, 'clip': clip, 'on': on, 'off': off, 'units': [dict(r, unit=u0 + r['unit']) for r in res]})
json.dump(out, open(os.environ['SCR'] + '/work/edl_raw.json', 'w'), ensure_ascii=False, indent=1)
print('TOTAL speech', round(sum(o['off'] - o['on'] for o in out), 2))
