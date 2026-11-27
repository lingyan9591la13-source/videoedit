"""Per-segment camera solve on the background wall (person excluded via RVM matte).
Output work/cam/<seg>.npy : array [N,4] of similarity (a,b,tx,ty) mapping REFERENCE(frame 0 = vin) coords -> frame k coords:
   x_k = a*x - b*y + tx ;  y_k = b*x + a*y + ty
"""
import os, sys, subprocess, numpy as np, cv2, time
sys.path.insert(0, os.path.dirname(__file__))
from segments import SEGS, decode_cmd
SCR = os.environ['SCR']; W = f'{SCR}/work'; os.makedirs(f'{W}/cam', exist_ok=True)
FB = 1920 * 1080

def mats(seg):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f'{W}/matte/{seg}.mkv', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(FB)
        if len(b) < FB: break
        yield np.frombuffer(b, np.uint8).reshape(1080, 1920)

def frames(seg):
    s = SEGS[seg]
    p = subprocess.Popen(decode_cmd(seg, pix='gray'), stdout=subprocess.PIPE, bufsize=FB * 4)
    skip = round((s['vin'] - s['warm']) * 60); k = 0
    while True:
        b = p.stdout.read(FB)
        if len(b) < FB: break
        if k >= skip: yield np.frombuffer(b, np.uint8).reshape(1080, 1920)
        k += 1

def to_mat(p):
    a, b, tx, ty = p
    return np.array([[a, -b, tx], [b, a, ty], [0, 0, 1]], np.float64)

def solve(seg):
    t0 = time.time()
    lk = dict(winSize=(21, 21), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
    border = np.zeros((1080, 1920), np.uint8); border[24:-24, 24:-24] = 255
    kern = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61))
    T = [np.eye(3)]; prev = None; pts = None; ninl = []
    for k, (f, m) in enumerate(zip(frames(seg), mats(seg))):
        g = cv2.GaussianBlur(f, (3, 3), 0)
        bg = cv2.bitwise_and(border, 255 - cv2.dilate((m > 8).astype(np.uint8) * 255, kern))
        if prev is not None:
            nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, pts, None, **lk)
            back, st2, _ = cv2.calcOpticalFlowPyrLK(g, prev, nxt, None, **lk)
            fb = np.linalg.norm((back - pts).reshape(-1, 2), axis=1)
            ok = (st.ravel() == 1) & (st2.ravel() == 1) & (fb < 0.5)
            # drop points that fell onto the person in the new frame
            q = nxt.reshape(-1, 2)
            inside = (q[:, 0] >= 0) & (q[:, 0] < 1920) & (q[:, 1] >= 0) & (q[:, 1] < 1080)
            ok &= inside
            qi = np.clip(q.astype(int), 0, [1919, 1079])
            ok &= bg[qi[:, 1], qi[:, 0]] > 0
            M, inl = cv2.estimateAffinePartial2D(pts[ok], nxt[ok], method=cv2.RANSAC, ransacReprojThreshold=0.8, maxIters=4000, confidence=0.999)
            if M is None: M = np.array([[1, 0, 0], [0, 1, 0]], float); inl = np.zeros(1)
            ninl.append(int(inl.sum()))
            T.append(np.vstack([M, [0, 0, 1]]) @ T[-1])
            pts = nxt[ok][inl.ravel() == 1].reshape(-1, 1, 2) if inl is not None else None
        if pts is None or len(pts) < 600 or k % 15 == 0:
            new = cv2.goodFeaturesToTrack(g, maxCorners=2500, qualityLevel=0.003, minDistance=9, mask=bg, blockSize=7)
            pts = new.astype(np.float32)
        prev = g
    P = np.array([[t[0, 0], t[1, 0], t[0, 2], t[1, 2]] for t in T])
    np.save(f'{W}/cam/{seg}.npy', P)
    sc = np.hypot(P[:, 0], P[:, 1]); rot = np.degrees(np.arctan2(P[:, 1], P[:, 0]))
    print(f'{seg}: {len(P)} frames {time.time()-t0:.0f}s  inliers min/med {min(ninl)}/{int(np.median(ninl))}  '
          f'tx[{P[:,2].min():.1f},{P[:,2].max():.1f}] ty[{P[:,3].min():.1f},{P[:,3].max():.1f}] '
          f'scale[{sc.min():.4f},{sc.max():.4f}] rot[{rot.min():.2f},{rot.max():.2f}]', flush=True)

if __name__ == '__main__':
    for seg in sys.argv[1:]: solve(seg)
