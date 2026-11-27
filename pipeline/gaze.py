"""Iris redirection warp (applied in source-frame coordinates before reframing)."""
import os, numpy as np, cv2
SCR = os.environ['SCR']; W = f'{SCR}/work'
# eye-opening contours (MediaPipe face mesh)
RIGHT = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
LEFT = [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]

def warp_eye(img, contour, d, ss=4, feather=2.6):
    """Shift the content of one eye opening by vector d (px) with a weight that is 1 inside and 0 on the lid line."""
    if abs(d[0]) < .05 and abs(d[1]) < .05: return
    x0, y0 = np.floor(contour.min(0) - 8).astype(int); x1, y1 = np.ceil(contour.max(0) + 8).astype(int)
    x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(img.shape[1] - 1, x1), min(img.shape[0] - 1, y1)
    h, w = y1 - y0 + 1, x1 - x0 + 1
    poly = ((contour - [x0, y0]) * ss).astype(np.int32)
    m = np.zeros((h * ss, w * ss), np.uint8); cv2.fillPoly(m, [poly], 255, lineType=cv2.LINE_AA)
    dist = cv2.distanceTransform((m > 127).astype(np.uint8), cv2.DIST_L2, 5) / ss
    wgt = np.clip(dist / feather, 0, 1); wgt = wgt * wgt * (3 - 2 * wgt)                  # smoothstep falloff to the lids
    wgt = cv2.resize(cv2.GaussianBlur(wgt, (0, 0), ss * .6), (w, h), interpolation=cv2.INTER_AREA)
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    mx = (gx - wgt * np.float32(d[0])).astype(np.float32); my = (gy - wgt * np.float32(d[1])).astype(np.float32)   # backward map
    roi = img[y0:y1 + 1, x0:x1 + 1].astype(np.float32)
    img[y0:y1 + 1, x0:x1 + 1] = np.clip(cv2.remap(roi, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT) + .5, 0, 255).astype(np.uint8)

class GazeCorrector:
    def __init__(self):
        z = np.load(f'{W}/gaze_plan.npz')
        self.dxr, self.dyr, self.dxl, self.dyl = z['dxr'], z['dyr'], z['dxl'], z['dyl']
    def apply(self, src, seg, k, face, t):
        f = int(round(t * 60))
        if f >= len(self.dxr): return src
        dr = (self.dxr[f], self.dyr[f]); dl = (self.dxl[f], self.dyl[f])
        if max(abs(dr[0]), abs(dr[1]), abs(dl[0]), abs(dl[1])) < .05 or not face['ok'][k]: return src
        lm = face['lm'][k][:, :2]
        out = src.copy()
        warp_eye(out, lm[RIGHT], dr); warp_eye(out, lm[LEFT], dl)
        return out
