"""Whole-take face/gaze track at 30 fps -> work/gaze_full/<clip>.npz
fields: t, ok, ex (head-compensated horizontal gaze, eye widths), ey, blink, opn, nose(x,y), fw (face width px), move (nose px/frame), good"""
import os, sys, subprocess, numpy as np
from scipy.ndimage import gaussian_filter1d
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
SCR = os.environ['SCR']; W = f'{SCR}/work'; os.makedirs(f'{W}/gaze_full', exist_ok=True)
REPO = '/home/user/videoedit'
clip = sys.argv[1]
path = REPO + '/' + [f for f in os.listdir(REPO) if f.endswith(f'_{clip}.mov')][0]
opts = vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=f'{SCR}/models/face_landmarker.task'),
    running_mode=vision.RunningMode.VIDEO, num_faces=1, output_face_blendshapes=True, output_facial_transformation_matrixes=True,
    min_face_detection_confidence=.3, min_tracking_confidence=.3)
lm_ = vision.FaceLandmarker.create_from_options(opts)
FB = 960 * 540 * 3
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-an', '-vf', 'fps=30,zscale=w=960:h=540:filter=spline36:matrixin=709:rangein=limited:matrix=709:range=full,format=rgb24',
                      '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, bufsize=FB * 4)
T, OK, GX, GY, BL, OP, NO, FW, YAW, PIT = [], [], [], [], [], [], [], [], [], []
k = 0
while True:
    b = p.stdout.read(FB)
    if len(b) < FB: break
    img = np.frombuffer(b, np.uint8).reshape(540, 960, 3)
    r = lm_.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=img), int(k * 1000 / 30))
    T.append(k / 30)
    if r.face_landmarks:
        L = np.array([[q.x * 1920, q.y * 1080] for q in r.face_landmarks[0]], np.float32)
        def eye(o, i, c):
            ax = L[i] - L[o]; Lw = np.linalg.norm(ax) + 1e-6; mid = (L[o] + L[i]) / 2
            return (L[c][0] - mid[0]) / Lw, (L[c][1] - mid[1]) / Lw, Lw
        xr, yr, wr = eye(33, 133, 468); xl, yl, wl = eye(263, 362, 473)
        opn = (np.linalg.norm(L[159] - L[145]) / wr + np.linalg.norm(L[386] - L[374]) / wl) / 2
        bs = {c.category_name: c.score for c in r.face_blendshapes[0]}
        tm = np.array(r.facial_transformation_matrixes[0])
        OK.append(True); GX.append((xr + xl) / 2); GY.append((yr + yl) / 2); OP.append(opn); BL.append((bs['eyeBlinkLeft'] + bs['eyeBlinkRight']) / 2)
        NO.append(L[1]); FW.append(L[454, 0] - L[234, 0]); YAW.append(np.degrees(np.arctan2(tm[0, 2], tm[2, 2]))); PIT.append(np.degrees(np.arcsin(np.clip(-tm[1, 2], -1, 1))))
    else:
        OK.append(False); GX.append(0); GY.append(0); OP.append(0); BL.append(1); NO.append(np.array([0, 0], np.float32)); FW.append(0); YAW.append(0); PIT.append(0)
    k += 1
T, OK, GX, GY, OP, BL, NO, FW, YAW, PIT = map(np.array, (T, OK, GX, GY, OP, BL, NO, FW, YAW, PIT))
good = OK & (BL < .35) & (OP > .2)
c1 = np.polyfit(YAW[good], GX[good], 1)[0] if good.sum() > 50 else -0.005
gxs = gaussian_filter1d(GX, .7); ex = gxs - c1 * YAW
d1 = np.polyfit(PIT[good], GY[good], 1) if good.sum() > 50 else [0, 0]
ey = gaussian_filter1d(GY, .7) - (d1[0] * PIT + d1[1])
move = np.r_[0, np.linalg.norm(np.diff(NO, axis=0), axis=1)]; move[~OK] = 99
np.savez(f'{W}/gaze_full/{clip}.npz', t=T, ok=OK, ex=ex, ey=ey, blink=BL, opn=OP, nose=NO, fw=FW, move=move, good=good, yaw=YAW, c1=c1)
print(clip, len(T), 'frames', round(float(OK.mean()) * 100, 1), '% face', 'c1', round(float(c1), 4), flush=True)
