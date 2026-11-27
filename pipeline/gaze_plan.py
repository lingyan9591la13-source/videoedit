"""Plan selective Eye-to-Lens correction on the OUTPUT timeline.
Target gaze (looking into the lens): iris centred between the eye corners when the head faces the camera, plus the measured
vestibulo-ocular compensation for head yaw (gx_target = c1 * yaw). Vertical: only reading saccades are removed (no offset).
Writes work/gaze_plan.npz (per output frame corrections in source px for each eye) and deliverables gaze log."""
import os, sys, json, numpy as np
from scipy.ndimage import gaussian_filter1d, uniform_filter1d
SCR = os.environ['SCR']; W = f'{SCR}/work'
VC = json.load(open(f'{W}/vcam.json')); L = json.load(open(f'{W}/layout.json'))
FPS = 60; N = VC['N']
THR = 0.040          # rolling RMS deviation (eye widths) ≈ 3.5° of eye rotation: beyond the ~4° gaze cone viewers read as eye contact
STRENGTH = 0.85      # keep 15% of the motion: natural micro-movements survive, no frozen stare
CAP_X, CAP_Y = 0.12, 0.06

# frames where no single shot is on screen (slides, pushes): never corrected
hidden = np.array([not (fr['tr'] is None and len(fr['el']) == 1 and fr['el'][0][0] == 'shot') for fr in VC['frames']])

G = {}
def gz(seg):
    if seg in G: return G[seg]
    g = np.load(f'{W}/gaze/{seg}.npz')
    gx = gaussian_filter1d(np.nan_to_num(g['gx']), 1.0); gy = gaussian_filter1d(np.nan_to_num(g['gy']), 1.0)
    ex = gx - g['coef_x'][1] * g['yaw']
    ey = gy - (g['coef_y'][0] + g['coef_y'][1] * g['pitch'])
    G[seg] = dict(ex=ex, ey=ey, opn=np.nan_to_num(g['opn']), blink=g['blink'], Lr=g['Lr'], Ll=g['Ll'], ok=g['ok'])
    return G[seg]

def prim(fr):
    e = [x for x in fr['el'] if x[0] == 'shot']
    return e[0] if e else None
_pr = [prim(fr) for fr in VC['frames']]
_last = next(e for e in _pr if e is not None)
for i, e in enumerate(_pr):                      # slide-only frames borrow the nearest shot (they are masked as hidden anyway)
    if e is None: _pr[i] = _last
    else: _last = e
seg_of = [e[2] for e in _pr]; k_of = [e[3] for e in _pr]; pid_of = [e[1] for e in _pr]
ex = np.zeros(N); ey = np.zeros(N); opn = np.zeros(N); blink = np.zeros(N); Lr = np.zeros(N); Ll = np.zeros(N); okf = np.zeros(N, bool)
for f in range(N):
    g = gz(seg_of[f]); k = min(k_of[f], len(g['ex']) - 1)
    ex[f], ey[f], opn[f], blink[f], Lr[f], Ll[f], okf[f] = g['ex'][k], g['ey'][k], g['opn'][k], g['blink'][k], g['Lr'][k], g['Ll'][k], g['ok'][k]

# rolling score within each shot (never across cuts)
score = np.zeros(N); active = np.zeros(N, bool)
bounds = [(int(round(s['clean0'] * FPS)), int(round(s['clean1'] * FPS))) for s in L['shots']]
for a, b in bounds:
    b = min(b, N)
    dev = np.sqrt(ex[a:b] ** 2 + (0.6 * ey[a:b]) ** 2)
    dev[(blink[a:b] > .45) | (opn[a:b] < .15)] = 0
    sc = np.sqrt(uniform_filter1d(dev ** 2, size=int(.8 * FPS), mode='nearest'))
    score[a:b] = sc
    on = sc > THR
    # keep runs >= 0.4 s, bridge gaps < 0.5 s, pad 0.2 s
    idx = np.where(on)[0]
    runs = []
    for i in idx:
        if runs and i - runs[-1][1] <= int(.5 * FPS): runs[-1][1] = i
        else: runs.append([i, i])
    for r0, r1 in runs:
        if r1 - r0 >= int(.4 * FPS):
            active[a + max(0, r0 - 12):a + min(b - a, r1 + 12)] = True
active &= ~hidden
# smooth strength envelope (0.25 s cosine ramps), blink/closure suppression
env = gaussian_filter1d(active.astype(float), .25 * FPS / 2.5)
env = np.clip(env * 1.15, 0, 1) * active.astype(float) + env * (~active)
open_fac = np.clip((opn - .17) / .10, 0, 1) * (1 - np.clip((blink - .30) / .25, 0, 1))
strength = STRENGTH * env * open_fac * okf
dx = -strength * np.clip(ex, -CAP_X, CAP_X); dy = -strength * 0.6 * np.clip(ey, -CAP_Y, CAP_Y)
for a, b in bounds:                                  # temporal smoothing of the correction within shots
    b = min(b, N); dx[a:b] = gaussian_filter1d(dx[a:b], 1.5); dy[a:b] = gaussian_filter1d(dy[a:b], 1.5)
np.savez(f'{W}/gaze_plan.npz', dxr=dx * Lr, dyr=dy * Lr, dxl=dx * Ll, dyl=dy * Ll, strength=strength, score=score, active=active,
         seg=np.array(seg_of), k=np.array(k_of))

def tc(f):
    t = f / FPS; return f'{int(t // 60):02d}:{t % 60:05.2f}'
rows = []; f = 0
while f < N:
    if active[f]:
        g0 = f
        while f < N and active[f]: f += 1
        g1 = f - 1
        mag = np.abs(dx[g0:g1 + 1] * Lr[g0:g1 + 1]); dev = score[g0:g1 + 1]
        rows.append((tc(g0), tc(g1), (g1 - g0 + 1) / FPS, pid_of[g0], float(dev.mean()), float(mag.mean()), float(mag.max())))
    f += 1
out = os.environ.get('LOGDIR', f'{W}')
with open(f'{out}/EyeToLens_gaze_log.md', 'w', encoding='utf-8') as fh:
    fh.write('# Eye-to-Lens 視線校正紀錄（Video_Master_EyeToLens.mp4）\n\n')
    fh.write('方法：MediaPipe 虹膜特徵點 → 以頭部轉向補償後的視線偏差偵測「看稿」片段；僅在偏差持續 ≥0.4 秒的片段內，以 0.25 秒漸入漸出、'
             f'{int(STRENGTH*100)}% 強度將虹膜在眼裂內平移向鏡頭方向（保留 {100-int(STRENGTH*100)}% 自然微動）；眨眼時自動停用；大幅移開視線只做部分修正（上限 {CAP_X} 眼寬）。眼瞼、睫毛與眨眼完全不動。\n\n')
    fh.write('| # | 開始 | 結束 | 長度 (秒) | 片段 | 平均偏差 (眼寬) | 平均修正 (px) | 最大修正 (px) |\n|---|---|---|---|---|---|---|---|\n')
    for i, r in enumerate(rows, 1):
        fh.write(f'| {i} | {r[0]} | {r[1]} | {r[2]:.2f} | {r[3]} | {r[4]:.3f} | {r[5]:.2f} | {r[6]:.2f} |\n')
    tot = sum(r[2] for r in rows)
    fh.write(f'\n合計 {len(rows)} 段、{tot:.1f} 秒（全片 {N/FPS:.1f} 秒的 {tot/(N/FPS)*100:.0f}%）。其餘時間維持原始視線。\n')
print(f'{len(rows)} corrected segments, {sum(r[2] for r in rows):.1f}s total')
for r in rows: print(f'  {r[0]} - {r[1]}  ({r[2]:.2f}s) {r[3]:5s} dev {r[4]:.3f}  shift mean {r[5]:.2f}px max {r[6]:.2f}px')
