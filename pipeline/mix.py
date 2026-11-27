"""Final audio mix.
usage: mix.py <bgm_file|none> <out.wav>
BGM is phrase-fitted to the edit (bar-aligned cut/loop, natural ending on the end card), filter-automated
(intro low-pass sweep opening on the first word, high-pass dips on chapter cards, outro low-pass roll-off), ducked
-20 dB under speech with gentle breathing in pauses, then the whole mix is loudness-normalised to -14 LUFS / -1 dBTP."""
import os, sys, json, subprocess, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, sosfilt_zi
SCR = os.environ['SCR']; W = f'{SCR}/work'; A = f'{W}/audio'
SR = 48000
T = json.load(open(f'{W}/timeline.json')); L = json.load(open(f'{W}/layout.json'))
N = int(round(T['total'] * SR)); TOT = N / SR

def read(path):
    x, sr = sf.read(path, dtype='float32')
    if x.ndim == 1: x = np.stack([x, x], 1)
    assert sr == SR, (path, sr); return x[:N] if len(x) >= N else np.vstack([x, np.zeros((N - len(x), 2), np.float32)])
def lufs(x):
    sf.write(f'{A}/_tmp.wav', x, SR, subtype='FLOAT')
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f'{A}/_tmp.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float([l for l in r.splitlines() if 'I:' in l][-1].split()[1])

dia = read(f'{A}/dialogue.wav'); rt = read(f'{A}/roomtone.wav'); sfx = read(f'{A}/sfx.wav')
dia *= 10 ** ((-16.5 - lufs(dia)) / 20)                       # dialogue anchor level

# ---------------- speech activity (for ducking) from the processed dialogue ----------------
hop = 480; nh = N // hop
e = 20 * np.log10(np.sqrt((dia[:nh * hop, 0].reshape(nh, hop) ** 2).mean(1)) + 1e-9)
act = (e > np.percentile(e, 20) + 16).astype(float)
act = np.convolve(act, np.ones(25) / 25, 'same') > .15          # bridge syllable gaps (~250 ms)

def envelope_db(target_db, attack, release):
    """one-pole smoothing of a per-hop dB target with separate attack/release (s)."""
    out = np.empty_like(target_db); g = target_db[0]
    aa = np.exp(-hop / SR / attack); ar = np.exp(-hop / SR / release)
    for i, tg in enumerate(target_db):
        c = aa if tg < g else ar
        g = c * g + (1 - c) * tg; out[i] = g
    return out

def sweep(x, cut_fn, kind, block=256):
    """time-varying 2nd-order Butterworth filter; cut_fn(t)->Hz (None = bypass)."""
    y = np.zeros_like(x); zi = None; prev = None
    for a in range(0, len(x), block):
        t = (a + block / 2) / SR; fc = cut_fn(t)
        if fc is None: y[a:a + block] = x[a:a + block]; zi = None; continue
        sos = butter(2, min(max(fc, 20), SR / 2 * .95), kind, fs=SR, output='sos')
        if zi is None: zi = np.stack([sosfilt_zi(sos)] * 2, -1) * x[a]
        blk, zi = sosfilt(sos, x[a:a + block], axis=0, zi=zi); y[a:a + block] = blk
    return y

def fit_bgm(path):
    import librosa
    raw, sr0 = librosa.load(path, sr=SR, mono=False)
    raw = raw if raw.ndim == 2 else np.stack([raw, raw]); raw = raw.T.astype(np.float32)
    mono = raw.mean(1)
    tempo, beats = librosa.beat.beat_track(y=mono, sr=SR, units='time')
    beats = np.asarray(beats); bar = 4
    dur = len(raw) / SR
    print(f'BGM: {dur:.1f}s, tempo {float(np.atleast_1d(tempo)[0]):.1f} bpm, {len(beats)} beats')
    if dur >= TOT:
        # keep the head and the real ending; remove a middle span at bar boundaries (same beat phase) with a 1-beat crossfade
        need = dur - TOT                                  # seconds to remove
        bl = beats[::bar]                                 # bar starts
        best = None
        pref = float(os.environ.get('BGM_CUT_END', '0'))  # preferred splice point: a section boundary of the track
        if pref > 0:
            bb = beats[np.argmin(np.abs(beats - pref))]   # land the splice on the beat at the section change
            cand = [(abs((bb - a) - need), a) for a in beats if 25 <= a < bb]
            err, a = min(cand)
            if err < 0.45: best = (float(a), float(bb))
        for i, a in enumerate(bl):
            if a < 25: continue                           # keep at least the intro of the track
            for b in bl[i + 1:]:
                d = b - a
                if abs(d - need) < 0.6 and (best is None or abs(d - need) < abs(best[1] - best[0] - need)): best = (a, b)
        if best is None:                                  # fallback: just take the head and fade
            out = raw[:N].copy()
        else:
            a, b = best; xf = int(60 / max(float(np.atleast_1d(tempo)[0]), 60) * SR)
            ia, ib = int(a * SR), int(b * SR)
            fo = np.cos(np.linspace(0, np.pi / 2, xf))[:, None] ** 2; fi = 1 - fo
            out = np.concatenate([raw[:ia], raw[ia:ia + xf] * fo + raw[ib:ib + xf] * fi, raw[ib + xf:]])
            print(f'BGM edit: cut {a:.2f}s -> {b:.2f}s (bar-aligned), length {len(out)/SR:.2f}s')
    else:
        # loop a bar-aligned section from the middle until long enough, keep the ending
        bl = beats[::bar]; loop_a, loop_b = bl[len(bl) // 3], bl[2 * len(bl) // 3]
        ia, ib = int(loop_a * SR), int(loop_b * SR); body = raw[:ib]
        while len(body) + (len(raw) - ib) < N + SR:
            body = np.concatenate([body, raw[ia:ib]])
        out = np.concatenate([body, raw[ib:]])
    if len(out) < N: out = np.vstack([out, np.zeros((N - len(out), 2), np.float32)])
    return out[:N]

bgm_path = sys.argv[1]; out_path = sys.argv[2]
mix = dia + rt + sfx * 10 ** (float(os.environ.get('SFX_DB', '0')) / 20)
if bgm_path != 'none':
    bgm = fit_bgm(bgm_path)
    bgm *= 10 ** ((-17.0 - lufs(bgm)) / 20)                    # nominal (un-ducked) music level ≈ dialogue level
    first_word = T['captions'][0]['t0']; endc = L['end_card_t']
    SL = [c for c in L['chapters'] if c['id'] not in ('slide:title', 'slide:end')]   # chapter + map slides
    chap = [c['t0'] + .46 for c in SL]
    def lp_fn(t):                                            # intro & outro low-pass
        if t < first_word - .15: return 380.0
        if t < first_word + 1.0:
            k = (t - (first_word - .15)) / 1.15; return 380.0 * (20000 / 380.0) ** (k * k * (3 - 2 * k))
        if t > endc + .4:
            k = min(1, (t - (endc + .4)) / (TOT - endc - .4)); return 20000 * (260 / 20000) ** (k ** .8)
        return None
    def hp_fn(t):                                            # chapter-card high-pass dips (pattern interrupts)
        for c in chap:
            if c - .45 <= t <= c + .85:
                k = (t - (c - .45)) / 1.3; s = np.sin(np.pi * k) ** 2; return 20 * (700 / 20) ** s
        return None
    bgm = sweep(bgm, lp_fn, 'lowpass'); bgm = sweep(bgm, hp_fn, 'highpass')
    # ducking: -20 dB under speech, breathe to -9 dB in pauses, -5 dB on full-screen transitions with no speech
    tgt = np.where(act, -20.0, -9.0)
    tt = np.arange(nh) * hop / SR
    for c in SL: tgt[(tt > c['t0']) & (tt < c['t1']) & ~act] = -5.0
    tgt[tt < first_word - .2] = -4.0; tgt[(tt > endc + .2) & ~act] = -3.0
    g = envelope_db(tgt, attack=.12, release=.45)
    gs = np.repeat(10 ** (g / 20), hop); gs = np.concatenate([gs, np.full(N - len(gs), gs[-1])])[:, None]
    fade_in = np.clip(np.arange(N) / (.35 * SR), 0, 1)[:, None]
    fade_out = np.clip((N - np.arange(N)) / (1.6 * SR), 0, 1)[:, None] ** 1.5
    mix = mix + bgm * gs * fade_in * fade_out
sf.write(f'{A}/mix_pre.wav', mix.astype(np.float32), SR, subtype='FLOAT')
# loudness: linear gain to -14 LUFS integrated, then a 4x-oversampled peak limiter so true peak stays <= -1 dBTP
def measure(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    import re
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1]), float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r)[-1])
gain = 0.0
for it in range(3):
    sf.write(f'{A}/mix_gain.wav', (mix * 10 ** (gain / 20)).astype(np.float32), SR, subtype='FLOAT')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{A}/mix_gain.wav', '-af',
                    'aresample=192000,alimiter=limit=0.85:attack=0.8:release=60:level=false:latency=1,aresample=48000',
                    '-ar', str(SR), '-c:a', 'pcm_s24le', out_path], check=True)
    I, TP = measure(out_path)
    print(f'pass {it}: gain {gain:+.2f} dB -> {I:.2f} LUFS, true peak {TP:.2f} dBTP')
    if abs(I + 14.0) < .1 and TP <= -1.0: break
    gain += -14.0 - I
