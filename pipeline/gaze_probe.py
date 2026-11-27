"""Sample frames, run MediaPipe FaceLandmarker (iris), compute gaze ratios + head pose."""
import os, sys, json, subprocess, numpy as np, cv2
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

SCR = os.environ['SCR']; M = f'{SCR}/models'
opts = vision.FaceLandmarkerOptions(
    base_options=mpt.BaseOptions(model_asset_path=f'{M}/face_landmarker.task'),
    running_mode=vision.RunningMode.IMAGE, num_faces=1,
    output_face_blendshapes=True, output_facial_transformation_matrixes=True)
lm = vision.FaceLandmarker.create_from_options(opts)

# landmark ids (MediaPipe canonical mesh)
R_OUT, R_IN, R_UP, R_LO = 33, 133, 159, 145     # subject's right eye (image left)
L_IN, L_OUT, L_UP, L_LO = 362, 263, 386, 374     # subject's left eye (image right)
R_IRIS, L_IRIS = 468, 473

def gaze_metrics(pts):
    def eye(o, i, u, l, c):
        po, pi, pu, pl, pc = pts[o], pts[i], pts[u], pts[l], pts[c]
        ax = pi - po; L = np.linalg.norm(ax); ax /= L
        ny = np.array([-ax[1], ax[0]])
        mid = (po + pi) / 2
        h = np.dot(pc - po, ax) / L            # 0 = outer corner, 1 = inner corner
        v = np.dot(pc - mid, ny) / L           # + = down (image coords)
        open_ = np.linalg.norm(pu - pl) / L
        return h, v, open_, L
    rh, rv, ro, rL = eye(R_OUT, R_IN, R_UP, R_LO, R_IRIS)
    lh, lv, lo, lL = eye(L_OUT, L_IN, L_UP, L_LO, L_IRIS)
    # convert to common "image x" direction: for right eye outer->inner is +x; for left eye outer->inner is -x
    gx = ((rh - 0.5) - (lh - 0.5)) / 2       # + = iris toward image-right? (see note)
    gy = (rv + lv) / 2
    return dict(rh=rh, lh=lh, rv=rv, lv=lv, open=(ro + lo) / 2, gx=gx, gy=gy, eyeL=(rL + lL) / 2)

def frame_at(path, t):
    cmd = ['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', path, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    buf = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(buf, np.uint8).reshape(1080, 1920, 3)

def analyze(clip, t0, t1, step):
    path = [f for f in os.listdir('/home/user/videoedit') if f.endswith(f'_{clip}.mov')][0]
    out = []
    for t in np.arange(t0, t1, step):
        img = frame_at(f'/home/user/videoedit/{path}', t)
        res = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(img)))
        if not res.face_landmarks: out.append({'t': float(t), 'face': False}); continue
        pts = np.array([[p.x * 1920, p.y * 1080] for p in res.face_landmarks[0]])
        g = gaze_metrics(pts)
        T = np.array(res.facial_transformation_matrixes[0])
        yaw = np.degrees(np.arctan2(T[0, 2], T[2, 2])); pitch = np.degrees(np.arcsin(-T[1, 2]))
        bs = {c.category_name: c.score for c in res.face_blendshapes[0]}
        g.update(t=float(t), face=True, yaw=float(yaw), pitch=float(pitch),
                 lookDown=(bs['eyeLookDownLeft'] + bs['eyeLookDownRight']) / 2,
                 lookUp=(bs['eyeLookUpLeft'] + bs['eyeLookUpRight']) / 2,
                 lookInL=bs['eyeLookInLeft'], lookOutL=bs['eyeLookOutLeft'],
                 lookInR=bs['eyeLookInRight'], lookOutR=bs['eyeLookOutRight'],
                 blink=(bs['eyeBlinkLeft'] + bs['eyeBlinkRight']) / 2,
                 face_box=[float(pts[:, 0].min()), float(pts[:, 1].min()), float(pts[:, 0].max()), float(pts[:, 1].max())])
        out.append({k: (float(v) if isinstance(v, (np.floating, float)) else v) for k, v in g.items()})
    return out

if __name__ == '__main__':
    clip, t0, t1, step = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
    res = analyze(clip, t0, t1, step)
    for r in res:
        if not r['face']: print(f"{r['t']:7.2f} noface"); continue
        print(f"{r['t']:7.2f} gx={r['gx']:+.3f} gy={r['gy']:+.3f} open={r['open']:.2f} yaw={r['yaw']:+5.1f} pitch={r['pitch']:+5.1f} "
              f"dn={r['lookDown']:.2f} up={r['lookUp']:.2f} inL={r['lookInL']:.2f} outL={r['lookOutL']:.2f} inR={r['lookInR']:.2f} outR={r['lookOutR']:.2f} blink={r['blink']:.2f} eyeL={r['eyeL']:.0f} box={[int(x) for x in r['face_box']]}")
