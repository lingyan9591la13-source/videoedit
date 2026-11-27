"""RVM ResNet50 mattes for each segment -> work/matte/<seg>.mkv (FFV1 gray, frames from vin)."""
import os, sys, subprocess, numpy as np, onnxruntime as ort, time
sys.path.insert(0, os.path.dirname(__file__))
from segments import SEGS, decode_cmd
SCR = os.environ['SCR']; W = f'{SCR}/work'; os.makedirs(f'{W}/matte', exist_ok=True)
so = ort.SessionOptions(); so.intra_op_num_threads = int(os.environ.get('THREADS', '4'))
sess = ort.InferenceSession(f'{SCR}/models/rvm_resnet50_fp32.onnx', so, providers=['CPUExecutionProvider'])
segs = sys.argv[1:] or list(SEGS)
for seg in segs:
    s = SEGS[seg]; out = f'{W}/matte/{seg}.mkv'
    if os.path.exists(out): print('skip', seg); continue
    dec = subprocess.Popen(decode_cmd(seg), stdout=subprocess.PIPE, bufsize=1920*1080*3*4)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', '1920x1080', '-r', '60', '-i', '-',
                            '-c:v', 'ffv1', '-level', '3', out + '.tmp.mkv'], stdin=subprocess.PIPE)
    rec = [np.zeros([1, 1, 1, 1], np.float32)] * 4
    skip = round((s['vin'] - s['warm']) * 60); k = 0; t0 = time.time()
    while True:
        buf = dec.stdout.read(1920 * 1080 * 3)
        if len(buf) < 1920 * 1080 * 3: break
        f = np.frombuffer(buf, np.uint8).reshape(1080, 1920, 3)
        src = (f.astype(np.float32) / 255).transpose(2, 0, 1)[None]
        fgr, pha, *rec = sess.run(None, {'src': src, 'r1i': rec[0], 'r2i': rec[1], 'r3i': rec[2], 'r4i': rec[3],
                                         'downsample_ratio': np.array([0.25], np.float32)})
        if k >= skip:
            enc.stdin.write((np.clip(pha[0, 0], 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
        k += 1
    enc.stdin.close(); enc.wait(); os.rename(out + '.tmp.mkv', out)
    print(f'{seg}: {k} frames decoded, {k-skip} written, {time.time()-t0:.0f}s', flush=True)
