"""ASR every take: Silero VAD segmentation + SenseVoice (sherpa-onnx) with token timestamps.
Outputs work/asr/<clip>.json with absolute-time segments and per-token timing (Traditional Chinese)."""
import json, sys, os, glob
import numpy as np, soundfile as sf, sherpa_onnx
from opencc import OpenCC

S = os.environ['SCR']
M = f'{S}/models'
W = f'{S}/work'
os.makedirs(f'{W}/asr', exist_ok=True)
cc = OpenCC('s2twp')

rec = sherpa_onnx.OfflineRecognizer.from_sense_voice(
    model=f'{M}/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/model.onnx',
    tokens=f'{M}/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/tokens.txt',
    num_threads=4, use_itn=False, language='zh', debug=False)

def vad_segments(x, sr=16000):
    cfg = sherpa_onnx.VadModelConfig()
    cfg.silero_vad.model = f'{M}/silero_vad.onnx'
    cfg.silero_vad.threshold = 0.45
    cfg.silero_vad.min_silence_duration = 0.35
    cfg.silero_vad.min_speech_duration = 0.20
    cfg.silero_vad.max_speech_duration = 25
    cfg.sample_rate = sr
    vad = sherpa_onnx.VoiceActivityDetector(cfg, buffer_size_in_seconds=600)
    segs = []
    win = cfg.silero_vad.window_size
    for i in range(0, len(x), win):
        vad.accept_waveform(x[i:i+win])
        while not vad.empty():
            s = vad.front; segs.append((s.start, s.start + len(s.samples))); vad.pop()
    vad.flush()
    while not vad.empty():
        s = vad.front; segs.append((s.start, s.start + len(s.samples))); vad.pop()
    return segs

for path in sorted(glob.glob(f'{W}/audio16/*.wav')):
    clip = os.path.basename(path)[:-4]
    x, sr = sf.read(path, dtype='float32')
    out = []
    for a, b in vad_segments(x, sr):
        pad = int(0.15 * sr)
        a2, b2 = max(0, a - pad), min(len(x), b + pad)
        st = rec.create_stream(); st.accept_waveform(sr, x[a2:b2]); rec.decode_stream(st)
        r = st.result
        toks = [{'t': cc.convert(t), 's': round(a2 / sr + ts, 3)} for t, ts in zip(r.tokens, r.timestamps)]
        out.append({'start': round(a / sr, 3), 'end': round(b / sr, 3), 'text': cc.convert(r.text), 'tokens': toks})
    json.dump(out, open(f'{W}/asr/{clip}.json', 'w'), ensure_ascii=False, indent=1)
    print(f'== {clip}  ({len(x)/sr:.1f}s, {len(out)} segs)')
    for s in out:
        print(f"  [{s['start']:7.2f}-{s['end']:7.2f}] {s['text']}")
    sys.stdout.flush()
