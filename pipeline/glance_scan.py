import os, sys, json, numpy as np
from scipy.ndimage import gaussian_filter1d
SCR = os.environ['SCR']; W = f'{SCR}/work'
VC = json.load(open(f'{W}/vcam.json'))
L = json.load(open(f'{W}/layout.json'))
end_full = L['end_card_t'] + 0.72
G = {}
def gz(seg):
    if seg not in G:
        g = np.load(f'{W}/gaze/{seg}.npz'); gx = gaussian_filter1d(np.nan_to_num(g['gx']), 1)
        ex = gx - (0 + g['coef_x'][1] * g['yaw']); G[seg] = (ex, g)
    return G[seg]
runs = []; cur = None
for f, fr in enumerate(VC['frames']):
    if f / 60 >= end_full: break
    pid, seg, k = fr[:3]
    ex, g = gz(seg); k = min(k, len(ex) - 1)
    big = abs(ex[k]) > 0.085 and g['blink'][k] < .4 and g['opn'][k] > .2
    if big and cur is None: cur = [f, f, pid, seg, k, k, ex[k]]
    elif big: cur[1] = f; cur[5] = k; cur[6] = ex[k] if abs(ex[k]) > abs(cur[6]) else cur[6]
    elif cur is not None: runs.append(cur); cur = None
for r in runs:
    print(f"tl {r[0]/60:7.2f}-{r[1]/60:7.2f} ({(r[1]-r[0]+1)/60:.2f}s)  {r[2]:5s} k{r[4]}-{r[5]}  peak dev {r[6]:+.3f} eye-widths")
