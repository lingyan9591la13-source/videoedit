"""RMS envelope helpers for precise dialogue cut points."""
import numpy as np, soundfile as sf, os
SCR = os.environ.get('SCR', '')
_cache = {}
def env(clip, hop=0.01):
    if clip in _cache: return _cache[clip]
    x, sr = sf.read(f'{SCR}/work/audio48/{clip}.wav', dtype='float32')
    if x.ndim > 1: x = x.mean(1)
    # high-pass ~80 Hz to ignore rumble
    from scipy.signal import butter, sosfilt
    x = sosfilt(butter(4, 80, 'hp', fs=sr, output='sos'), x)
    h = int(hop * sr); n = len(x) // h
    r = np.sqrt(np.mean(x[:n*h].reshape(n, h) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(r + 1e-9)
    _cache[clip] = (db, hop)
    return db, hop
def noise_floor(clip):
    db, hop = env(clip)
    return float(np.percentile(db, 8))
def onset_before(clip, t, look=0.8, above=14):
    """last silence->speech rise before token time t."""
    db, hop = env(clip); nf = noise_floor(clip); thr = nf + above
    i = int(t / hop)
    j0 = max(0, i - int(look / hop))
    k = i
    while k > j0 and db[k] > thr: k -= 1
    return k * hop
def offset_after(clip, t, look=1.0, above=14):
    db, hop = env(clip); nf = noise_floor(clip); thr = nf + above
    i = int(t / hop); j1 = min(len(db) - 1, i + int(look / hop))
    # find first run of 8 frames (80ms) below threshold
    k = i
    while k < j1:
        if np.all(db[k:k+8] < thr): return k * hop
        k += 1
    return j1 * hop
def ascii(clip, t0, t1, step=0.02):
    db, hop = env(clip); nf = noise_floor(clip)
    s = ''
    for t in np.arange(t0, t1, step):
        v = db[int(t / hop)] - nf
        s += ' ' if v < 6 else ('.' if v < 12 else (':' if v < 20 else ('|' if v < 30 else '#')))
    return s
