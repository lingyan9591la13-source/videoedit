"""Shot layout plan: virtual camera per piece, zoom accents, split windows, chapter cards.
Writes work/layout.json and pipeline/gfx/timeline_data.js (consumed by the browser renderer)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
SCR = os.environ['SCR']; W = f'{SCR}/work'
T = json.load(open(f'{W}/timeline.json'))
P = {p['id']: p for p in T['pieces']}
FPS = 60

# Framing targets in OUTPUT pixels: s = zoom vs source, fx = face-centre x, ey = eye-line y.
FRAME = {
 # Framing in OUTPUT px with NO background extension: s = zoom, fx = face-centre x, y0 = crop top in SOURCE px (>= 0, margin for stabilisation)
 'S01':  dict(s=1.22, fx=1050, y0=18),
 'S02':  dict(s=1.25, fx=1180, y0=18),
 'S03':  dict(s=1.25, fx=720,  y0=18),
 'S04':  dict(s=1.25, fx=1150, y0=18),
 'S05a': dict(s=1.25, fx=730,  y0=18),
 'S05b': dict(s=1.32, fx=1130, y0=18),   # reframe (speaker right, slightly tighter) hides the same-take cut
 'S06':  dict(s=1.28, fx=960,  y0=18),
 'S07a': dict(s=1.25, fx=1170, y0=18),   # hidden under PART 04 card
 'S07b': dict(s=1.25, fx=1170, y0=18),
 'S08':  dict(s=1.20, fx=1120, y0=18),
}
# Zoom accents (the only animated camera moves), cubic in-out; both stay inside the original frame
ACCENTS = [
 ('S01', 0.0, 3.6, dict(s=1.08, fx=960, y0=18), FRAME['S01']),
 ('S06', P['S06']['tl_in'] - 0.567, P['S06']['tl_in'] + 2.30, dict(s=1.17, fx=960, y0=18), FRAME['S06']),
]
# Split-window layout: window rect (x0,y0,x1,y1) in output px, internal zoom sw (video px per source px), face pos inside window
SPLIT_RECT = [996, 104, 1836, 976]
WINDOW = {
 'S05b': dict(s=1.0, fx=(996 + 1836) / 2, ey=104 + 0.33 * 872),
 'S08':  dict(s=1.0, fx=(996 + 1836) / 2, ey=104 + 0.33 * 872),
}
# split factor k(t): 0 full frame -> 1 split window. (t0,t1,k_from,k_to)
SPLIT = []   # split-window layouts removed: full-frame speaker throughout
# Chapter cards (full-screen, front layer): (part, title, subtitle, t_in) — hold computed in browser
CHAPTERS = [
 dict(part='02', title='海外連結', en='OVERSEAS PARTNERS', sub='美西 UCSB　→　美東 Rutgers', t=P['S03']['tl_in'] - 0.30),
 dict(part='03', title='企劃內容', en='PLAN & METHODS', sub='行前準備　·　在美執行　·　雙向交流', t=P['S05a']['tl_in'] - 0.30),
 dict(part='04', title='企劃成果', en='OUTCOMES & IMPACT', sub='公共轉譯　·　經費必要性', t=P['S07a']['tl_in'] - 0.10),
]
SHOT_END = T['shots'][-1]['tl_end']
END_CARD_T = SHOT_END - 0.35       # end card wipes in slightly before the last video frame
TOTAL = T['total']

layout = dict(fps=FPS, total=TOTAL, frame=FRAME, accents=ACCENTS, split_rect=SPLIT_RECT, window=WINDOW, split=SPLIT,
              chapters=CHAPTERS, end_card_t=END_CARD_T, shots=T['shots'], pieces=T['pieces'])
json.dump(layout, open(f'{W}/layout.json', 'w'), ensure_ascii=False, indent=1)

# unit times for the browser: U[sec] = [[t0,t1],...]
U = {}
for c in T['captions']:
    U.setdefault(c['sec'], []).append([round(c['t0'], 3), round(c['t1'], 3)])
data = dict(total=TOTAL, fps=FPS, captions=T['captions'], U=U, split=SPLIT, split_rect=SPLIT_RECT, chapters=CHAPTERS,
            end_card_t=END_CARD_T, pieces={p['id']: dict(tl_in=p['tl_in'], tl_out=p['tl_out']) for p in T['pieces']},
            shots=[dict(id=s['id'], t0=s['tl_start'], t1=s['tl_end']) for s in T['shots']], frame=FRAME, accents=ACCENTS)
open(os.path.join(os.path.dirname(__file__), 'gfx', 'timeline_data.js'), 'w').write('window.TL = ' + json.dumps(data, ensure_ascii=False) + ';')
print('total', TOTAL, 'end card at', END_CARD_T)
for c in CHAPTERS: print('chapter', c['part'], round(c['t'], 2))
