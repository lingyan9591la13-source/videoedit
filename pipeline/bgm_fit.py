"""Fit the BGM to the edit: whole-bar splice at a section change of the track (BGM_CUT_END), a speed change of a few
cents so the track's own ending lands on the last frame, and the time of the track's final accent (the end-card button).
usage: bgm_fit.py <bgm_file>   ->  work/audio/bgm_fit.wav, work/audio/bgm_fit.json"""
import os, sys, json, numpy as np, soundfile as sf
SCR = os.environ['SCR']; W = f'{SCR}/work'; A = f'{W}/audio'
SR = 48000
T = json.load(open(f'{W}/timeline.json'))
N = int(round(T['total'] * SR)); TOT = N / SR
INFO = {}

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
            # land the splice on the beat at the section change, and jump a whole number of bars so the groove keeps
            # its downbeat (the v3 splice jumped 21 beats, which put the downbeat on beat 2 after the cut)
            ib_ = int(np.argmin(np.abs(beats - pref))); bb = beats[ib_]
            cand = [(abs((bb - beats[j]) - need), float(beats[j])) for j in range(ib_ - bar, -1, -bar) if beats[j] >= 25]
            if cand: best = (min(cand)[1], float(bb))
        if best is None:
            for i, a in enumerate(bl):
                if a < 25: continue                       # keep at least the intro of the track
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
            INFO['splice'] = [round(float(a), 3), round(float(b), 3)]; print(f'BGM edit: cut {a:.2f}s -> {b:.2f}s ({round((b - a) / (60 / float(np.atleast_1d(tempo)[0])))} beats), length {len(out)/SR:.2f}s')
            if out.shape[0] != N and abs(out.shape[0] - N) < .01 * N:
                # whole-bar splices rarely land on the exact length: a tiny speed change (well under the ~10-cent
                # threshold of hearing a pitch change) makes the track's real ending land exactly on the last frame
                from scipy.signal import resample
                cents = 1200 * np.log2(out.shape[0] / N)
                out = resample(out, N, axis=0).astype(np.float32)
                INFO['speed_cents'] = round(float(cents), 2); print(f'BGM speed change to fit: {cents:+.1f} cents')
    else:
        # loop a bar-aligned section from the middle until long enough, keep the ending
        bl = beats[::bar]; loop_a, loop_b = bl[len(bl) // 3], bl[2 * len(bl) // 3]
        ia, ib = int(loop_a * SR), int(loop_b * SR); body = raw[:ib]
        while len(body) + (len(raw) - ib) < N + SR:
            body = np.concatenate([body, raw[ia:ib]])
        out = np.concatenate([body, raw[ib:]])
    if len(out) < N: out = np.vstack([out, np.zeros((N - len(out), 2), np.float32)])
    return out[:N]


out = fit_bgm(sys.argv[1])
sf.write(f'{A}/bgm_fit.wav', out, SR, subtype='FLOAT')
# the track's final accent after her last word: the strongest onset between the last word and the fade to black
import librosa
last_word = T['captions'][-1]['t1']
a0 = int((last_word + .2) * SR); a1 = int((TOT - .8) * SR)
on = librosa.onset.onset_strength(y=out[a0:a1].mean(1), sr=SR, hop_length=480)
if len(on):
    i = int(np.argmax(on)); INFO['final_accent'] = round(float(last_word + .2 + i * 480 / SR), 3)
    INFO['final_accent_strength'] = round(float(on[i] / (np.median(on) + 1e-9)), 1)
json.dump(INFO, open(f'{A}/bgm_fit.json', 'w')); print(INFO)
