"""Per-shot colour match: measure the wall (person masked out by the RVM matte) inside each shot's final crop and
derive gentle linear-light RGB gains so intercut takes/passes share one wall colour and exposure.
Writes work/shotmatch.json {pid: {gains:[r,g,b], wall:[r,g,b]}}."""
import os, sys, json, math, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
from segments import SEGS, decode_cmd
SCR = os.environ['SCR']; W = f'{SCR}/work'
L = json.load(open(f'{W}/layout.json')); FB = 1920 * 1080
def frame_at(seg, k):
    s = SEGS[seg]; t = s['vin'] + k / 60
    b = subprocess.run(decode_cmd(seg, start=t, dur=1 / 60 + .001), capture_output=True).stdout[:FB * 3]
    m = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{W}/matte/{seg}.mkv', '-vf', f'select=eq(n\\,{k})', '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
    return np.frombuffer(b, np.uint8).reshape(1080, 1920, 3), np.frombuffer(m[:FB], np.uint8).reshape(1080, 1920)
res = {}
for sh in L['shots']:
    pid, seg = sh['id'], sh['seg']; f = L['frame'][pid]
    a = math.radians(f['rot']); s = f['s']
    M = np.array([[s * math.cos(a), -s * math.sin(a), 0], [s * math.sin(a), s * math.cos(a), 0]])
    M[:, 2] = np.array([960, 540]) - M[:, :2] @ np.array([f['cx'], f['cy']])
    acc = []
    for q in np.linspace(.15, .85, 5):
        t = sh['clean0'] + q * (sh['clean1'] - sh['clean0']) + sh['src_at_tl0']
        k = int(round((min(max(t, sh['safe_in']), sh['safe_out']) - SEGS[seg]['vin']) * 60))
        img, mat = frame_at(seg, k)
        o = cv2.warpAffine(img, M, (1920, 1080), flags=cv2.INTER_AREA)
        om = cv2.warpAffine(mat, M, (1920, 1080), flags=cv2.INTER_LINEAR, borderValue=255)
        bg = (om < 10)
        bg[:, :] &= True
        lin = (o.astype(np.float32) / 255) ** 2.2
        acc.append(lin[bg].mean(0))
    res[pid] = dict(wall=np.mean(acc, 0).tolist())
walls = np.array([r['wall'] for r in res.values()])
# target: median wall chroma (grey balance) at the median wall luminance
tgt = np.median(walls, 0); Y = lambda c: .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
for pid, r in res.items():
    w = np.array(r['wall'])
    chroma = (tgt / Y(tgt)) / (w / Y(w))                 # neutralise colour differences toward the median balance
    expo = (Y(tgt) / Y(w)) ** .5                           # match exposure halfway (keeps each shot's natural light)
    g = 1 + .75 * (chroma - 1)
    r['gains'] = (g * expo).tolist()
json.dump(res, open(f'{W}/shotmatch.json', 'w'), indent=1)
for pid, r in res.items():
    w = np.array(r['wall']) ** (1 / 2.2) * 255
    print(f"{pid:5s} wall sRGB ({w[0]:5.1f},{w[1]:5.1f},{w[2]:5.1f})  gains ({r['gains'][0]:.3f},{r['gains'][1]:.3f},{r['gains'][2]:.3f})")
print('target sRGB', np.round(tgt ** (1 / 2.2) * 255, 1))
