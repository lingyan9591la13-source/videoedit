"""Dialogue edit, room-tone bed and SFX stems on the output timeline (48 kHz).
Outputs work/audio/{dialogue_raw,dialogue,roomtone,sfx}.wav and work/audio/sfx_cues.json"""
import os, sys, json, subprocess, numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt
sys.path.insert(0, os.path.dirname(__file__))
SCR = os.environ['SCR']; W = f'{SCR}/work'; A = f'{W}/audio'; os.makedirs(A, exist_ok=True)
SR = 48000
T = json.load(open(f'{W}/timeline.json')); L = json.load(open(f'{W}/layout.json'))
N = int(round(T['total'] * SR))
_src = {}
from denoise import denoise
def src(clip):
    """the take's audio after light voice isolation (revision 5: its own noise profile, at most -9 dB, see denoise.py)."""
    if clip not in _src:
        x, sr = sf.read(f'{W}/audio48/{clip}.wav', dtype='float32'); assert sr == SR
        _src[clip] = denoise((x.mean(1) if x.ndim > 1 else x).astype(np.float64), SR)
    return _src[clip]
def fade(n, kind='in'):
    t = np.linspace(0, 1, n, dtype=np.float32); c = np.sin(t * np.pi / 2) ** 2      # equal-power-ish raised sine
    return c if kind == 'in' else c[::-1]

# ---------------- dialogue placement ----------------
dia = np.zeros(N, np.float32); speech = np.zeros(N, bool)
FADE_IN = {'default': .025}; FADE_OUT = {'default': .090, 'S07a': .012}
from audio_env import env as _env, noise_floor as _nf
def onset_pre(p, prev_tl_out):
    """soft-attack pre-roll: start of the first syllable (first run > floor+12 dB that connects to the line, then its
    attack > floor+6 dB), so glides like 「為」 are never clipped. Audio-only: the picture/caption timing is unchanged."""
    db, hop = _env(p['clip']); nf = _nf(p['clip'])
    i0 = int((p['a_in'] - .5) / hop); i1 = int((p['a_in'] + .3) / hop)
    run = 0; start = None
    for k in range(i1, i0, -1):                       # walk back from inside the first word
        if db[k] > nf + 12: start = k; run = 0
        else:
            run += 1
            if run >= 12: break
    if start is None: return 0.0
    k = start
    while k > i0 and db[k - 1] > nf + 6 and (start - k) * hop < .08: k -= 1
    pre = p['a_in'] - k * hop + .02
    return float(min(max(0.0, pre), max(0.0, p['tl_in'] - prev_tl_out - .06)))
PRE = {}
_prev = 0.0
for p in T['pieces']:
    PRE[p['id']] = onset_pre(p, _prev); _prev = p['tl_out']
print('onset pre-roll (s):', {k: round(v, 2) for k, v in PRE.items() if v > .025})
json.dump(PRE, open(f'{A}/onset_pre.json', 'w'))
# audio-only tail extension: the picture has already cut to the end card on 「員」, so the last line's audio runs on
# 0.2 s further and its fade-out falls on room tone, never on the trailing syllable
TAIL_EXT = {T['pieces'][-1]['id']: .20}
for p in T['pieces']:
    pre = PRE[p['id']]
    x = src(p['clip']); a, b = int(round((p['a_in'] - pre) * SR)), int(round((p['a_out'] + TAIL_EXT.get(p['id'], 0)) * SR))
    seg = x[a:b].copy()
    fi = int(FADE_IN['default'] * SR); fo = int(FADE_OUT.get(p['id'], FADE_OUT['default']) * SR)
    seg[:fi] *= fade(fi, 'in'); seg[-fo:] *= fade(fo, 'out')
    o = int(round((p['tl_in'] - pre) * SR)); dia[o:o + len(seg)] += seg
# clip-gain ride (dialogue editing): her closing 「委員」 trails off about 12 dB under 「謝謝」. Lift it 5 dB, with
# 40 ms ramps, so the last words still read over the music bed. Some of the natural fall is kept.
_last = T['captions'][-1]; _ch = _last['chars']
RIDE = []
if ''.join(o['c'] for o in _ch).endswith('委員'):
    RIDE.append((_ch[-2]['t'] - .03, _ch[-1]['t'] + .36, 5.0))
for r0, r1, gdb in RIDE:
    a, b = int(r0 * SR), int(r1 * SR); n = int(.04 * SR)
    env = np.ones(b - a + 2 * n, np.float32); env[:n] = fade(n, 'in'); env[-n:] = fade(n, 'out')
    dia[a - n:b + n] *= 1 + (10 ** (gdb / 20) - 1) * env
print('clip-gain rides:', [(round(a, 2), round(b, 2), g) for a, b, g in RIDE])
sf.write(f'{A}/dialogue_raw.wav', dia, SR, subtype='FLOAT')

# ---------------- pause attenuation (breaths / mouth noise between phrases) ----------------
# speech regions from the aligned captions (char times) refined with the energy envelope of the edited track
hop = int(.01 * SR); nh = N // hop
sos = butter(4, 90, 'hp', fs=SR, output='sos')
e = 20 * np.log10(np.sqrt((sosfiltfilt(sos, dia)[:nh * hop].reshape(nh, hop) ** 2).mean(1)) + 1e-9)
nf = np.percentile(e[e > -90], 10)
loud = e > nf + 17
active = np.zeros(nh, bool)
for c in T['captions']:
    t0 = c['chars'][0]['t'] - .12; t1 = c['t1'] + .10
    active[max(0, int(t0 / .01)):min(nh, int(t1 / .01))] = True
active |= loud & np.convolve(active, np.ones(41), 'same').astype(bool)     # extend into adjacent voiced energy
soft = e > nf + 7                                                          # word tails / soft decays near speech are kept
active |= soft & np.convolve(active, np.ones(71), 'same').astype(bool)
# hangover / pre-roll so word onsets & tails are never touched
k = np.ones(9); act = np.convolve(active.astype(float), k, 'same') > 0
gain_db = np.where(act, 0.0, -10.0)
# smooth gain (40 ms) and upsample
g = np.convolve(gain_db, np.ones(4) / 4, 'same'); g = np.repeat(10 ** (g / 20), hop)
g = np.concatenate([g, np.full(N - len(g), g[-1])])
dia_g = dia * g.astype(np.float32)
sf.write(f'{A}/dialogue_gated.wav', dia_g, SR, subtype='FLOAT')

# ---------------- room-tone bed (seamless, from the quietest windows of several takes) ----------------
windows = [('C139', 40.90), ('C140', 25.40), ('C141', 18.30), ('C138', 89.75), ('C142', 212.15)]
pieces = []
for clip, t in windows:
    x = src(clip)[int(t * SR):int((t + 2.0) * SR)].copy()
    x -= x.mean(); pieces.append(x)
xf = int(.4 * SR); bed = pieces[0]
for pc in pieces[1:]:
    bed = np.concatenate([bed[:-xf], bed[-xf:] * fade(xf, 'out') + pc[:xf] * fade(xf, 'in'), pc[xf:]])
reps = int(np.ceil(N / (len(bed) - xf))) + 1; rt = bed
for _ in range(reps):
    rt = np.concatenate([rt[:-xf], rt[-xf:] * fade(xf, 'out') + bed[:xf] * fade(xf, 'in'), bed[xf:]])
rt = sosfiltfilt(butter(2, 70, 'hp', fs=SR, output='sos'), rt[:N]).astype(np.float32)
sf.write(f'{A}/roomtone.wav', rt * .55, SR, subtype='FLOAT')     # ~-5 dB under the native floor: fills gaps, never noticeable

# ---------------- dialogue processing chain (ffmpeg) ----------------
# revision 5: 4-pole high-pass at 90 Hz (the room rumble; her voice has nothing below ~150 Hz) and a broad presence
# lift centred on 3.2 kHz (covers 2.5-4 kHz, where consonants of the legal / medical terms live)
chain = ('highpass=f=90:poles=2,highpass=f=90:poles=2,'
         'equalizer=f=260:t=q:w=1.0:g=-2.0,equalizer=f=3200:t=q:w=1.4:g=2.5,equalizer=f=11000:t=q:w=0.8:g=1.0,'
         'deesser=i=0.35:m=0.5:f=0.5,'
         'acompressor=threshold=-26dB:ratio=2.6:attack=6:release=140:knee=4:makeup=1,'
         'alimiter=limit=0.89:attack=3:release=60:level=false')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{A}/dialogue_gated.wav', '-af', chain, '-ar', str(SR), '-c:a', 'pcm_f32le', f'{A}/dialogue.wav'], check=True)
print('dialogue + roomtone built; noise floor', round(float(nf), 1), 'dB; attenuated pause time', round(float((~act).sum() * .01), 1), 's')
