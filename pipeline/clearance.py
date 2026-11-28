"""Where is the speaker on screen? Text/person clearance tools (revision 5).

  python3 clearance.py extent <shot_id> [t0 t1]      person mask extent per 40 px row band, union over the window
  python3 clearance.py overlap <f0> <f1> [step]      text pixels (front + back layers) that touch or sit under the person

The person matte (RVM) of each source frame is warped with the same matrix the compositor uses, so the numbers are in
final output pixels. 'overlap' dilates the person by MARGIN px: text closer than that to her hair counts as touching."""
import os, sys, json, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
from segments import SEGS
import composite as C
SCR = os.environ['SCR']; W = f'{SCR}/work'; GFX = f'{W}/gfx'
VC = C.VC
MARGIN = 14

class Matte:
    """sequential reader of a segment's matte, seekable forward."""
    def __init__(self, seg, k0):
        self.seg = seg; self.k = k0 - 1
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f'{W}/matte/{seg}.mkv', '-vf', f'select=gte(n\\,{k0})', '-vsync', '0',
                                   '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE)
    def get(self, k):
        while self.k < k:
            b = self.p.stdout.read(1920 * 1080); self.k += 1
            if len(b) < 1920 * 1080: raise EOFError
            self.last = b
        return np.frombuffer(self.last, np.uint8).reshape(1080, 1920).astype(np.float32) / 255
    def close(self): self.p.kill()

def person_out(f, mats):
    """warped person alpha for output frame f (None if no single shot on screen)."""
    fr = VC['frames'][f]
    if fr['tr'] is not None or len(fr['el']) != 1 or fr['el'][0][0] != 'shot': return None
    e = fr['el'][0]; seg, k = e[2], e[3]
    if seg not in mats or mats[seg].k > k:
        if seg in mats: mats[seg].close()
        mats[seg] = Matte(seg, k)
    a = mats[seg].get(k)
    M, _ = C.frame_matrix(e)
    return cv2.warpAffine(a, M[:2], (1920, 1080), flags=cv2.INTER_LINEAR)

def extent(pid, t0=None, t1=None):
    sh = [s for s in VC_SHOTS if s['id'] == pid][0]
    t0 = sh['clean0'] if t0 is None else t0; t1 = sh['clean1'] if t1 is None else t1
    mats = {}; L = np.full(27, 1920.0); R = np.full(27, -1.0)
    for f in range(int(t0 * 60), int(t1 * 60), 12):
        a = person_out(f, mats)
        if a is None: continue
        m = a > float(os.environ.get("THR", ".4"))
        for b in range(27):
            rows = m[b * 40:(b + 1) * 40]
            cols = np.where(rows.any(0))[0]
            if len(cols): L[b] = min(L[b], cols.min()); R[b] = max(R[b], cols.max())
    for s in mats.values(): s.close()
    print(f'{pid} {t0:.2f}-{t1:.2f}s  person extent (union), per 40 px band:')
    for b in range(27):
        if R[b] >= 0: print(f'  y {b * 40:4d}-{b * 40 + 39:4d}: x {L[b]:6.0f} .. {R[b]:6.0f}')
    return L, R

def rgba(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None or im.ndim < 3 or im.shape[2] < 4: return None
    return im[..., 3].astype(np.float32) / 255

def overlap(f0, f1, step=2):
    mats = {}; ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * MARGIN + 1, 2 * MARGIN + 1))
    rows = []
    for f in range(f0, f1, step):
        a = person_out(f, mats)
        if a is None: continue
        person = cv2.dilate((a > .5).astype(np.uint8), ker) > 0
        for lay in ('front', 'back'):
            ta = rgba(f'{GFX}/{lay}/{f:05d}.png')
            if ta is None: continue
            hit = (ta > .25) & person
            n = int(hit.sum())
            if n:
                ys, xs = np.where(hit); rows.append((f, lay, n, int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())))
    for s in mats.values(): s.close()
    return rows

T = json.load(open(f'{W}/timeline.json')); VC_SHOTS = T['shots']
if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'extent':
        extent(sys.argv[2], *(float(x) for x in sys.argv[3:5]))
    elif mode == 'overlap':
        f0, f1 = int(sys.argv[2]), int(sys.argv[3]); step = int(sys.argv[4]) if len(sys.argv) > 4 else 2
        rows = overlap(f0, f1, step)
        from itertools import groupby
        print(f'frames {f0}-{f1} step {step}: {len(rows)} frame/layer hits (text within {MARGIN} px of the person or under her)')
        for r in rows[:400]: print(f'  f {r[0]} ({r[0] / 60:7.2f}s) {r[1]:5s} {r[2]:6d} px  x {r[3]}-{r[4]} y {r[5]}-{r[6]}')
