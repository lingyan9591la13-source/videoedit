"""Face landmarks for every frame of every segment (iris, eye corners, face box) -> work/face/<seg>.npz"""
import os, sys, subprocess, numpy as np, time
sys.path.insert(0, os.path.dirname(__file__))
from segments import SEGS, decode_cmd
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
SCR = os.environ['SCR']; W = f'{SCR}/work'; os.makedirs(f'{W}/face', exist_ok=True)
opts = vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=f'{SCR}/models/face_landmarker.task'),
    running_mode=vision.RunningMode.VIDEO, num_faces=1, output_face_blendshapes=True, output_facial_transformation_matrixes=True,
    min_face_detection_confidence=0.3, min_tracking_confidence=0.3)
FB = 1920 * 1080 * 3
for seg in sys.argv[1:]:
    out = f'{W}/face/{seg}.npz'
    if os.path.exists(out): continue
    lm = vision.FaceLandmarker.create_from_options(opts)
    s = SEGS[seg]; skip = round((s['vin'] - s['warm']) * 60)
    p = subprocess.Popen(decode_cmd(seg), stdout=subprocess.PIPE, bufsize=FB * 2)
    L, BS, TM, OK = [], [], [], []
    k = 0; t0 = time.time()
    while True:
        b = p.stdout.read(FB)
        if len(b) < FB: break
        if k >= skip:
            img = np.frombuffer(b, np.uint8).reshape(1080, 1920, 3)
            r = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=img), int((k - skip) * 1000 / 60))
            if r.face_landmarks:
                L.append(np.array([[q.x * 1920, q.y * 1080, q.z * 1920] for q in r.face_landmarks[0]], np.float32))
                BS.append(np.array([c.score for c in r.face_blendshapes[0]], np.float32))
                TM.append(np.array(r.facial_transformation_matrixes[0], np.float32)); OK.append(True)
            else:
                L.append(np.zeros((478, 3), np.float32)); BS.append(np.zeros(52, np.float32)); TM.append(np.eye(4, dtype=np.float32)); OK.append(False)
        k += 1
    names = [c.category_name for c in r.face_blendshapes[0]] if r.face_blendshapes else []
    np.savez_compressed(out, lm=np.array(L), bs=np.array(BS), tm=np.array(TM), ok=np.array(OK), names=np.array(names))
    lm.close()
    print(f'{seg}: {len(L)} frames, {sum(OK)} with face, {time.time()-t0:.0f}s', flush=True)
