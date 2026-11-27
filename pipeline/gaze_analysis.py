"""Per-frame gaze signal from MediaPipe iris landmarks, relative to head pose. Writes work/gaze/<seg>.npz and a plot."""
import os, sys, json, numpy as np
from scipy.ndimage import gaussian_filter1d
SCR = os.environ['SCR']; W = f'{SCR}/work'; os.makedirs(f'{W}/gaze', exist_ok=True)
# landmark ids (subject's right eye = image left)
R = dict(o=33, i=133, u=159, l=145, c=468, ring=[469, 470, 471, 472])
Lf = dict(o=263, i=362, u=386, l=374, c=473, ring=[474, 475, 476, 477])
def eye_metrics(lm, E):
    po, pi_, pu, pl, pc = lm[:, E['o'], :2], lm[:, E['i'], :2], lm[:, E['u'], :2], lm[:, E['l'], :2], lm[:, E['c'], :2]
    ax = pi_ - po; L = np.linalg.norm(ax, axis=1, keepdims=True); ax = ax / L
    ny = np.stack([-ax[:, 1], ax[:, 0]], 1)
    mid = (po + pi_) / 2
    x_img = ((pc - mid) * np.array([1, 0])).sum(1) / L[:, 0]        # horizontal iris offset in IMAGE x, / eye width
    y_img = (pc - mid)[:, 1] / L[:, 0]                                # vertical (down +), / eye width
    opn = np.linalg.norm(pu - pl, axis=1) / L[:, 0]
    rad = np.mean([np.linalg.norm(lm[:, r, :2] - pc, axis=1) for r in E['ring']], 0)
    return x_img, y_img, opn, L[:, 0], rad
def analyze(seg):
    d = np.load(f'{W}/face/{seg}.npz'); lm = d['lm']; ok = d['ok']; tm = d['tm']; bs = d['bs']; names = list(d['names'])
    xr, yr, orr, Lr, rr = eye_metrics(lm, R); xl, yl, ol, Ll, rl = eye_metrics(lm, Lf)
    gx = (xr + xl) / 2; gy = (yr + yl) / 2; opn = (orr + ol) / 2
    yaw = np.degrees(np.arctan2(tm[:, 0, 2], tm[:, 2, 2])); pitch = np.degrees(np.arcsin(np.clip(-tm[:, 1, 2], -1, 1)))
    blink = (bs[:, names.index('eyeBlinkLeft')] + bs[:, names.index('eyeBlinkRight')]) / 2
    # head-pose compensated gaze: regress gx on yaw, gy on pitch over open-eye frames
    good = ok & (blink < .35) & (opn > .22)
    A = np.stack([np.ones(good.sum()), yaw[good]], 1); cx_, *_ = np.linalg.lstsq(A, gx[good], rcond=None)
    A2 = np.stack([np.ones(good.sum()), pitch[good]], 1); cy_, *_ = np.linalg.lstsq(A2, gy[good], rcond=None)
    dx = gx - (cx_[0] + cx_[1] * yaw); dy = gy - (cy_[0] + cy_[1] * pitch)
    np.savez(f'{W}/gaze/{seg}.npz', gx=gx, gy=gy, dx=dx, dy=dy, opn=opn, blink=blink, yaw=yaw, pitch=pitch, ok=ok, good=good,
             Lr=Lr, Ll=Ll, rr=rr, rl=rl, coef_x=cx_, coef_y=cy_)
    dxs = gaussian_filter1d(dx, 2); 
    print(f'{seg}: frames {len(ok)}  gx mean {gx[good].mean():+.3f} sd {gx[good].std():.3f} | yaw sd {yaw[good].std():.1f}° coef {cx_[1]:+.4f}/deg | '
          f'dx sd {dx[good].std():.3f}  |dx|>0.05: {np.mean(np.abs(dxs[good])>.05)*100:.0f}%  | dy mean {dy[good].mean():+.3f} sd {dy[good].std():.3f} | '
          f'eye width {np.median(Lr[ok]):.0f}px iris r {np.median(rr[ok]):.1f}px | blinks {np.sum(np.diff((blink>.5).astype(int))==1)}')
if __name__ == '__main__':
    for seg in sys.argv[1:]: analyze(seg)
