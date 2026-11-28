"""Side-by-side gaze comparison on one segment: original / current Eye-to-Lens (iris shift) / LivePortrait full face /
LivePortrait eyes only. Same correction target per frame (the Eye-to-Lens plan), same colour/framing pipeline.
usage: lp_compare.py <f0> <f1> <out.mp4>"""
import os, sys, json, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
from segments import SEGS, decode_cmd
import composite as C
from gaze import GazeCorrector
from lp_gaze import LP
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
from PIL import Image, ImageDraw, ImageFont
SCR = os.environ['SCR']; W = f'{SCR}/work'
f0, f1, OUT = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
VC = C.VC; plan = np.load(f'{W}/gaze_plan.npz')
lm_det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=mpt.BaseOptions(model_asset_path=f'{SCR}/models/face_landmarker.task'), num_faces=1))
def iris(im):
    r = lm_det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(im)))
    L = np.array([[q.x * 1920, q.y * 1080] for q in r.face_landmarks[0]]); return (L[468] + L[473]) / 2
lp = LP(); gz = GazeCorrector()
els = [VC['frames'][f]['el'][0] for f in range(f0, f1)]
pid, seg = els[0][1], els[0][2]
ks = [e[3] for e in els]; k0 = min(ks)
s = SEGS[seg]; skip = round((s['vin'] - s['warm']) * 60)
dec = C.Stream(decode_cmd(seg), 1920 * 1080 * 3, skip + k0); dec.k = k0 - 1
face = np.load(f'{W}/face/{seg}.npz')
# calibration on the most open-eyed frame of the window (the window opens on a blink: iris landmarks are meaningless
# with the lids shut, and calibrating there made the v1 test push every frame's lids down). Only horizontal gaze is
# corrected; LivePortrait's small vertical reconstruction drift is left alone (a vertical pupil push drags the lids).
def ear(L): return (np.linalg.norm(L[159] - L[145]) + np.linalg.norm(L[386] - L[374])) / (np.linalg.norm(L[33] - L[133]) + np.linalg.norm(L[362] - L[263]))
kc = max(range(k0, max(ks) + 1), key=lambda k: ear(face['lm'][k][:, :2]) if face['ok'][k] else 0)
dc = C.Stream(decode_cmd(seg), 1920 * 1080 * 3, skip + kc); dc.k = kc - 1
img0 = np.frombuffer(dc.get(kc), np.uint8).reshape(1080, 1920, 3).copy(); dc.close()
base = iris(img0)
I, M = lp.render(img0, 0, 0); d0 = iris(lp.paste_full(img0, I, M)) - base
I, M = lp.render(img0, 8, 0); gxp = (iris(lp.paste_full(img0, I, M)) - base - d0)[0] / 8
I, M = lp.render(img0, -8, 0); gxn = (iris(lp.paste_full(img0, I, M)) - base - d0)[0] / -8
print(f'calibration on frame k={kc} (eye openness {ear(face["lm"][kc][:, :2]):.3f}): reconstruction drift {d0.round(2)} px, '
      f'gain x {gxp:.3f} (+) / {gxn:.3f} (-) px per unit', flush=True)
def pupil_for(dx):
    u = (dx - d0[0]) / (gxp if dx - d0[0] > 0 else gxn)
    return float(np.clip(u, -15, 15))
crop = None; panels = {k: [] for k in ('og', 'eye', 'lpf', 'lpe')}
def out_frame(src8, e):
    s8 = C.relight8(cv2.LUT(src8, C.lut_for(e[1])), (face['lm'][e[3]] if face['ok'][e[3]] else None), np.ones((1080, 1920), np.float32))
    M_, _ = C.frame_matrix(e)
    return cv2.warpAffine(s8, M_[:2], (1920, 1080), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
for i, f in enumerate(range(f0, f1)):
    e = els[i]; k = e[3]; t = f / 60
    src = np.frombuffer(dec.get(k), np.uint8).reshape(1080, 1920, 3).copy()
    eye = gz.apply(src, seg, k, face, t)
    want_dx = (plan['dxr'][f] + plan['dxl'][f]) / 2                  # same target as the Eye-to-Lens master
    I, M = lp.render(src, pupil_for(want_dx), 0.0)
    lpf = lp.paste_full(src, I, M)
    mask = lp.eye_mask(face['lm'][k][:, :2], src.shape) if face['ok'][k] else np.zeros((1080, 1920, 1), np.float32)
    lpe = (src * (1 - mask) + lpf * mask).astype(np.uint8)
    outs = {'og': out_frame(src, e), 'eye': out_frame(eye, e), 'lpf': out_frame(lpf, e), 'lpe': out_frame(lpe, e)}
    if crop is None:
        L = face['lm'][k][:, :2]; Mo, _ = C.frame_matrix(e)
        c = Mo[:2] @ np.array([L[:, 0].mean(), (L[33, 1] + L[263, 1]) / 2 + 40, 1.0])
        cw, ch = 760, 428; x0 = int(np.clip(c[0] - cw / 2, 0, 1920 - cw)); y0 = int(np.clip(c[1] - ch / 2, 0, 1080 - ch)); crop = (x0, y0, cw, ch)
    x0, y0, cw, ch = crop
    for key, im in outs.items():
        panels[key].append(cv2.resize(im[y0:y0 + ch, x0:x0 + cw], (960, 540), interpolation=cv2.INTER_LANCZOS4))
    if i % 10 == 0: print(f'frame {i + 1}/{f1 - f0}  want dx {want_dx:+.2f} px  pupil_x {pupil_for(want_dx):+.2f}', flush=True)
dec.close()
font = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 34)
LAB = {'og': '原始畫面（OG）', 'eye': '目前 EyeToLens：虹膜平移', 'lpf': 'LivePortrait：整張臉重繪', 'lpe': 'LivePortrait：只取眼睛區域'}
def label(im, txt):
    p = Image.fromarray(im); d = ImageDraw.Draw(p)
    d.rectangle([0, 0, 960, 54], fill=(14, 36, 30)); d.text((18, 6), txt, font=font, fill=(240, 220, 170)); return np.array(p)
grid = [np.vstack([np.hstack([label(panels['og'][i], LAB['og']), label(panels['eye'][i], LAB['eye'])]),
                   np.hstack([label(panels['lpf'][i], LAB['lpf']), label(panels['lpe'][i], LAB['lpe'])])]) for i in range(f1 - f0)]
tmp = OUT + '.v.mp4'
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', '60', '-i', '-',
                        '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
for g in grid: enc.stdin.write(g.tobytes())                                   # normal speed
for g in grid: enc.stdin.write(g.tobytes()); enc.stdin.write(g.tobytes())     # then half speed
enc.stdin.close(); enc.wait()
dur = (f1 - f0) / 60
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-ss', f'{f0 / 60:.3f}', '-t', f'{dur:.3f}', '-i', f'{W}/audio/final_mix.wav',
                '-filter_complex', f'[1:a]apad=pad_dur={2 * dur:.3f}[a]', '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                '-shortest', '-movflags', '+faststart', OUT], check=True)
os.remove(tmp); print('wrote', OUT)
