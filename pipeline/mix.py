"""Final audio mix (revision 4: balanced as a mix).
usage: mix.py <bgm_file|none> <out.wav>
Everything is set relative to the dialogue anchor D (mixcfg.DIA_LUFS):
  music under speech   D-12 LU (calibrated on the music stem over the speech blocks)
  music in pauses      about D-6, only after a 0.35 s hold, so it never pumps between phrases (0.6 s release)
  music-only moments   about D-1.5 (title, chapter cards, map, end card)
The bed is carved as well as turned down. While she speaks, a speech-keyed dynamic EQ dips the music's mid channel at
2.6 kHz (-4.5 dB) and 350 Hz (-2 dB), dips the side channel at 2.6 kHz (-2 dB), and takes the mid down a further
2.5 dB. The voice gets the centre and the presence band; the music keeps its width and low end.
EQ automation: intro low-pass that opens with the title hit, high-pass dips on the chapter cards, outro low-pass after
the last word. SFX levels come from sfx_build.py (per-class targets, same anchor). Then linear gain to -14 LUFS
integrated and a 4x-oversampled limiter (true peak <= -1 dBTP)."""
import os, sys, json, subprocess, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, sosfilt_zi, iirpeak, lfilter
from scipy.ndimage import binary_closing
sys.path.insert(0, os.path.dirname(__file__))
from mixcfg import SR, DIA_LUFS, MUSIC_UNDER_SPEECH, DUCK, SPEECH_EXTRA_DUCK, SPEECH_LOW_CUT, block_power, gated, lufs, l100, to_lufs
SCR = os.environ['SCR']; W = f'{SCR}/work'; A = f'{W}/audio'
T = json.load(open(f'{W}/timeline.json')); L = json.load(open(f'{W}/layout.json'))
N = int(round(T['total'] * SR)); TOT = N / SR

def read(path):
    x, sr = sf.read(path, dtype='float32')
    if x.ndim == 1: x = np.stack([x, x], 1)
    assert sr == SR, (path, sr); return x[:N] if len(x) >= N else np.vstack([x, np.zeros((N - len(x), 2), np.float32)])

dia = read(f'{A}/dialogue.wav'); rt = read(f'{A}/roomtone.wav'); sfx = read(f'{A}/sfx.wav')
dia *= 10 ** ((DIA_LUFS - lufs(dia)) / 20)                    # dialogue anchor level

# ---------------- speech key (side-chain) from the processed dialogue ----------------
hop = 480; nh = N // hop
e = 20 * np.log10(np.sqrt((dia[:nh * hop, 0].reshape(nh, hop) ** 2).mean(1)) + 1e-9)
ii = np.arange(nh); tt = np.arange(nh) * hop / SR
act = e > np.percentile(e, 20) + 16
# the energy detector misses soft trailing syllables (her closing 「委員」 is only 5-8 dB above the room), so every
# caption's words also key the duck: from its first character to 0.32 s after the start of its last one
for c_ in T['captions']:
    act |= (tt >= c_['chars'][0]['t'] - .05) & (tt <= c_['chars'][-1]['t'] + .32)
act = binary_closing(act, structure=np.ones(25))              # bridge syllable gaps (< 250 ms)
def dilate(a, look, hold):
    """key on from `look` hops before speech until `hold` hops after it."""
    c_ = np.concatenate([[0], np.cumsum(a)])
    return (c_[np.minimum(nh, ii + look + 1)] - c_[np.maximum(0, ii - hold)]) > 0
first_word = T['captions'][0]['t0']; last_word = T['captions'][-1]['t1']; endc = L['end_card_t']
SL = [c for c in L['chapters'] if c['id'] not in ('slide:title', 'slide:end')]   # chapter + map slides
# within a line: 220 ms look-ahead, 350 ms hold, so the bed never pumps between phrases. On the chapter cards and the
# end card the gaps are short (0.65-0.85 s) and the music should answer the cut: 150 ms look-ahead, 100 ms hold.
zone = tt > endc
for c in SL: zone |= (tt > c['t0'] - .3) & (tt < c['t1'] + .3)
key = np.where(zone, dilate(act, 15, 10), dilate(act, 22, 35))

def smooth(target, up, down):
    """one-pole smoothing with separate time constants (s) for rising and falling values."""
    out = np.empty_like(target, dtype=float); g = float(target[0])
    au = np.exp(-hop / SR / np.broadcast_to(up, target.shape)); ad = np.exp(-hop / SR / np.broadcast_to(down, target.shape))
    for i, tg in enumerate(target):
        c = au[i] if tg > g else ad[i]
        g = c * g + (1 - c) * tg; out[i] = g
    return out
def per_sample(v):
    v = np.repeat(v, hop); return np.concatenate([v, np.full(N - len(v), v[-1])])

def sweep(x, cut_fn, kind, block=256):
    """time-varying 2nd-order Butterworth filter; cut_fn(t)->Hz (None = bypass)."""
    y = np.zeros_like(x); zi = None
    for a in range(0, len(x), block):
        t = (a + block / 2) / SR; fc = cut_fn(t)
        if fc is None: y[a:a + block] = x[a:a + block]; zi = None; continue
        sos = butter(2, min(max(fc, 20), SR / 2 * .95), kind, fs=SR, output='sos')
        if zi is None: zi = np.stack([sosfilt_zi(sos)] * 2, -1) * x[a]
        blk, zi = sosfilt(sos, x[a:a + block], axis=0, zi=zi); y[a:a + block] = blk
    return y
bgm_path = sys.argv[1]; out_path = sys.argv[2]
REPORT = {}
mix = dia + rt + sfx
if bgm_path != 'none':
    bgm = read(f'{A}/bgm_fit.wav')                              # bgm_fit.py: spliced and fitted to the edit
    FIT = json.load(open(f'{A}/bgm_fit.json'))
    bgm = sosfilt(butter(2, 35, 'hp', fs=SR, output='sos'), bgm, axis=0)          # sub rumble only costs headroom
    chap = [c['t0'] + .46 for c in SL]
    TITLE_HIT = .64                                          # the title lands with the riser + hit
    BUTTON = FIT.get('final_accent')                          # the track's own last hit, after 謝謝委員 (bgm_fit.py)
    out0 = max(last_word + .5, (BUTTON or 0) + .3, TOT - 1.4) # outro roll-off: after her last word and the button
    def lp_fn(t):                                            # intro & outro low-pass
        if t < TITLE_HIT - .1: return 650.0
        if t < TITLE_HIT + .7:
            k = (t - (TITLE_HIT - .1)) / .8; return 650.0 * (20000 / 650.0) ** (k * k * (3 - 2 * k))
        if t > out0:
            k = min(1, (t - out0) / (TOT - out0)); return 20000 * (260 / 20000) ** (k ** .8)
        return None
    def hp_fn(t):                                            # chapter-card high-pass dips (the hit lands in the gap)
        for c in chap:
            if c - .45 <= t <= c + .85:
                k = (t - (c - .45)) / 1.3; s = np.sin(np.pi * k) ** 2; return 20 * (450 / 20) ** s
        return None
    bgm = sweep(bgm, lp_fn, 'lowpass'); bgm = sweep(bgm, hp_fn, 'highpass')
    # ---- ducking (fader ride) ----
    tgt = np.where(key, DUCK['speech'], DUCK['pause'])
    for c in SL: tgt[(tt > c['t0']) & (tt < c['t1']) & ~key] = DUCK['slide']
    tgt[(tt < first_word) & ~key] = DUCK['title']; tgt[(tt > endc) & ~key] = DUCK['end']
    # the closing 謝謝委員 is spoken softly: the bed dips a further 5 dB under it, then blooms for the end card
    _c = T['captions'][-1]
    tgt[(tt > _c['chars'][0]['t'] - .15) & (tt < _c['chars'][-1]['t'] + .36)] = DUCK['speech'] - 5
    g_db = smooth(tgt, up=np.where(zone, .14, .6), down=.12)  # 0.12 s attack into the duck; release 0.6 s (0.14 s on the ~1.2 s chapter cards)
    gs = per_sample(10 ** (g_db / 20))[:, None]
    # ---- speech-keyed carve: dynamic EQ (parallel band-pass form, so it can move without phasing) + mid dip ----
    sp = per_sample(smooth(key.astype(float), up=.08, down=.45))
    mid = (bgm[:, 0] + bgm[:, 1]) / 2; side = (bgm[:, 0] - bgm[:, 1]) / 2
    b1, a1 = iirpeak(2600, .9, fs=SR); b2, a2 = iirpeak(350, 1.2, fs=SR)
    k1, k2, k3 = 10 ** (-4.5 / 20) - 1, 10 ** (-2 / 20) - 1, 10 ** (-2 / 20) - 1
    mid = (mid + sp * (k1 * lfilter(b1, a1, mid) + k2 * lfilter(b2, a2, mid))) * 10 ** (-2.5 * sp / 20)
    side = side + sp * k3 * lfilter(b1, a1, side)
    bgm = np.stack([mid + side, mid - side], 1)
    fade_in = np.clip(np.arange(N) / (.35 * SR), 0, 1)[:, None]
    fade_out = np.clip((N - np.arange(N)) / (.9 * SR), 0, 1)[:, None] ** 1.5      # the track decays on its own
    bgm = bgm * gs * fade_in * fade_out
    # ---- calibrate: the bed under speech sits exactly MUSIC_UNDER_SPEECH below the dialogue ----
    zb, tb = block_power(bgm); zd, _ = block_power(dia)
    hb = np.minimum(nh - 1, (tb * SR / hop).astype(int))
    # region masks per 400 ms block (whole block inside the region)
    def inside(mask):
        m = mask.astype(float); c2 = np.concatenate([[0], np.cumsum(m)])
        a0 = np.maximum(0, hb - 20); a1_ = np.minimum(nh, hb + 20)
        return (c2[a1_] - c2[a0]) >= (a1_ - a0)
    in_sl = np.zeros(nh, bool)
    for c in SL: in_sl |= (tt > c['t0']) & (tt < c['t1'])
    R = {'speech': inside(act),
         'pause': inside(~key & ~in_sl & (tt > first_word) & (tt < endc)),
         'slides': inside(~key & in_sl),
         'title': inside(~key & (tt < first_word)),
         'end card': inside(~key & (tt > endc) & (tt < TOT - .9))}
    corr = DIA_LUFS + MUSIC_UNDER_SPEECH - gated(zb[R['speech']])
    bgm *= 10 ** (corr / 20); zb = zb * 10 ** (corr / 10)
    # ---- fader ride: hold the bed under every line near the target, against that line's own voice, in spite of the
    #      track's quiet bridge and decaying outro. Moves happen in the gaps between lines; 80 % of each deviation. ----
    pts = []
    for p in T['pieces']:
        m = R['speech'] & (tb > p['tl_in']) & (tb < p['tl_out'])
        if m.sum() < 3: continue
        dev = gated(zb[m]) - gated(zd[m]) - MUSIC_UNDER_SPEECH
        pts.append((p['tl_in'] - .1, p['tl_out'], float(np.clip(-.8 * dev, -3, 4)) if abs(dev) > .8 else 0.0, p['id']))
    ride = np.interp(tt, [x for a, b, r, _ in pts for x in (a, b)], [r for a, b, r, _ in pts for _ in (0, 1)])
    ride = np.where(tt > last_word, np.interp(tt, [last_word, (BUTTON or last_word + .4)], [pts[-1][2], 0.0]), ride)
    ride = np.convolve(ride, np.ones(21) / 21, 'same')
    REPORT['ride_db'] = {pid: round(r, 1) for a, b, r, pid in pts}
    bgm = bgm * per_sample(10 ** (ride / 20))[:, None]
    zb, _ = block_power(bgm)
    corr2 = DIA_LUFS + MUSIC_UNDER_SPEECH - gated(zb[R['speech']])
    bgm *= 10 ** (corr2 / 20); zb = zb * 10 ** (corr2 / 10)
    print(f'music bed calibration: {corr:+.2f} dB, then {corr2:+.2f} dB after the per-line ride')
    # ---- revision 5: a pure underlay while she speaks. From her first word to her last the bed drops a further
    #      SPEECH_EXTRA_DUCK dB (between lines too, so it never swells in short gaps) and its bass / kick below 150 Hz
    #      drop SPEECH_LOW_CUT dB more. Only the title, the three chapter cards and the end card keep the full level. ----
    span = (tt > first_word - .25) & (tt < last_word + .4)
    xt = np.where(span & ~zone, SPEECH_EXTRA_DUCK, 0.0)
    xt = np.where(zone & key & span, SPEECH_EXTRA_DUCK, xt)            # on the cards: down only while her voice is there
    xd = smooth(xt, up=np.where(zone, .14, .6), down=.12)
    spk = per_sample(np.clip(xd / SPEECH_EXTRA_DUCK, 0, 1))[:, None]
    bw_lo = butter(2, 150, 'low', fs=SR, output='sos'); bw_hi = butter(2, 150, 'high', fs=SR, output='sos')
    lo = sosfilt(bw_lo, sosfilt(bw_lo, bgm, axis=0), axis=0); hi = sosfilt(bw_hi, sosfilt(bw_hi, bgm, axis=0), axis=0)   # LR4 split
    bgm = (hi + lo * 10 ** (SPEECH_LOW_CUT * spk / 20)) * per_sample(10 ** (xd / 20))[:, None]
    zb, _ = block_power(bgm)
    for k, m in R.items():
        REPORT[k] = dict(music=round(gated(zb[m]) - DIA_LUFS, 1), seconds=round(m.sum() * .1, 1))
    # per-piece check: the bed under each line, so no line gets a louder patch of the track
    per = {}
    for p in T['pieces']:
        m = R['speech'] & (tb > p['tl_in']) & (tb < p['tl_out'])
        if m.sum() >= 3: per[p['id']] = round(gated(zb[m]) - gated(zd[m]), 1)
    REPORT['music_minus_voice_per_piece'] = per
    sf.write(f'{A}/bgm_stem.wav', bgm.astype(np.float32), SR, subtype='FLOAT')
    mix = mix + bgm
# master fade with the picture's fade to black (room tone and SFX tails end with the music)
nf_ = int(.8 * SR); mix[-nf_:] *= (np.cos(np.linspace(0, np.pi / 2, nf_)) ** 2)[:, None]
sf.write(f'{A}/mix_pre.wav', mix.astype(np.float32), SR, subtype='FLOAT')
# SFX: each cue's loudness against the dialogue anchor, and against whatever plays under it
cues = json.load(open(f'{A}/sfx_cues.json'))
bed = dia + rt + (bgm if bgm_path != 'none' else 0)
rows = []
for t, name, db in cues:
    a, b = int(max(0, t - .25) * SR), int(min(TOT, t + .25) * SR)
    zs, _ = block_power(sfx[a:b], .1, .01); zq, _ = block_power(bed[a:b], .1, .01)
    rows.append((t, name, round(float(to_lufs(zs.max())) - DIA_LUFS, 1), round(float(to_lufs(zs.max()) - to_lufs(np.median(zq))), 1)))
REPORT['sfx'] = rows
# loudness: linear gain to -14 LUFS integrated, then a 4x-oversampled peak limiter so true peak stays <= -1 dBTP
import re
def measure(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return (float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1]), float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r)[-1]),
            float(re.findall(r'LRA:\s+(-?[\d.]+) LU', r)[-1]))
gain = 0.0
for it in range(4):
    sf.write(f'{A}/mix_gain.wav', (mix * 10 ** (gain / 20)).astype(np.float32), SR, subtype='FLOAT')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{A}/mix_gain.wav', '-af',
                    'aresample=192000,alimiter=limit=0.85:attack=0.8:release=60:level=false:latency=1,aresample=48000',
                    '-ar', str(SR), '-c:a', 'pcm_s24le', out_path], check=True)
    I, TP, LRA = measure(out_path)
    print(f'pass {it}: gain {gain:+.2f} dB -> {I:.2f} LUFS, true peak {TP:.2f} dBTP, LRA {LRA:.1f} LU')
    if abs(I + 14.0) < .1 and TP <= -1.0: break
    gain += -14.0 - I
REPORT['master'] = dict(lufs=I, true_peak=TP, lra=LRA, gain_db=round(gain, 2))
json.dump(REPORT, open(f'{A}/mix_report.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in REPORT.items() if k != 'sfx'}, ensure_ascii=False))
from collections import defaultdict
agg = defaultdict(list)
for t, name, rel_d, rel_bed in rows: agg[name].append((rel_d, rel_bed))
for name, v in sorted(agg.items()):
    v = np.array(v); print(f'  sfx {name:7s} n={len(v):2d}  vs voice {v[:, 0].mean():+5.1f} LU   vs bed under it {v[:, 1].mean():+5.1f} LU')
