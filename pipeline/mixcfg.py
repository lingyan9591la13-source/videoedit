"""Mix balance shared by sfx_build.py and mix.py (revision 4).

All levels are set relative to the dialogue anchor D = DIA_LUFS: the integrated loudness of the dialogue stem before
the master gain. Because the master gain moves everything together, each relationship below holds in the final mix."""
import numpy as np
from scipy.signal import lfilter

SR = 48000
DIA_LUFS = -16.5

# Music (BGM) relative to D, in LU, measured on the music stem with BS.1770 gating over the matching regions.
#   'speech' is calibrated exactly. The other values are duck offsets from the full level, so the measured
#   levels land near D-6 in pauses and D-1.5 on music-only moments.
MUSIC_UNDER_SPEECH = -12.0          # calibration reference: sets the music's full level (title, cards, end card as in v4)
DUCK = {'speech': -10.5, 'pause': -4.5, 'slide': 0.0, 'title': -0.5, 'end': 0.0}   # dB re. the music's full level
# revision 5: while she speaks the music drops a further 12 dB, so the bed sits about D-24 LU, a pure underlay that
# never competes with legal / medical terms. Its bass and kick are cut a further 8 dB below 150 Hz.
# The title, the three chapter cards and the end card keep their v4 level.
SPEECH_EXTRA_DUCK = -12.0
SPEECH_LOW_CUT = -8.0

# SFX per sound: (max 100 ms K-weighted loudness relative to D in LU, peak ceiling in dBFS before the master gain).
# Transition whooshes sit just above the ducked bed, hits a little higher. UI ear-candy (pops, clicks, page turns)
# plays under speech (33 pops alone), so it stays 14 to 18 LU below the voice. The peak ceiling stops very short transients snapping.
SFX_TGT = {
    'air': (-6, -9), 'soft': (-7, -10), 'wind': (-8, -10), 'long': (-8, -10), 'riser': (-8, -10),
    'hit': (-4, -7), 'impact': (-6, -8),
    'pop': (-16, -17), 'click': (-16, -19), 'tick': (-16, -19), 'chime': (-15, -17), 'paper': (-18, -18),
    'page': (-14, -16), 'short': (-16, -17),
}

# BS.1770 K-weighting at 48 kHz (pre-filter high shelf, then RLB high-pass)
_KS = ([1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585])
_KH = ([1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621])

def kw(x):
    """K-weighted copy of an (n,) or (n, ch) float signal."""
    x = np.asarray(x, np.float64)
    if x.ndim == 1: x = x[:, None]
    return lfilter(*_KH, lfilter(*_KS, x, axis=0), axis=0)

def block_power(x, win=.4, hop=.1):
    """mean-square K-weighted power per block (summed over channels) and block centre times."""
    y = kw(x); p = (y ** 2).sum(1)
    c = np.concatenate([[0.0], np.cumsum(p)])
    w, h = int(win * SR), int(hop * SR)
    st = np.arange(0, max(1, len(p) - w + 1), h)
    z = (c[st + w] - c[st]) / w
    return z, (st + w / 2) / SR

def to_lufs(z):
    return -0.691 + 10 * np.log10(np.maximum(z, 1e-20))

def gated(z):
    """BS.1770 integrated loudness of a set of 400 ms block powers (absolute -70 LUFS and relative -10 LU gates)."""
    z = np.asarray(z)
    z = z[to_lufs(z) > -70]
    if len(z) == 0: return -99.0
    rel = to_lufs(z.mean()) - 10
    z = z[to_lufs(z) > rel]
    return float(to_lufs(z.mean())) if len(z) else -99.0

def lufs(x):
    return gated(block_power(x)[0])

def l100(x):
    """max short-window loudness: K-weighted power over 100 ms windows, 10 ms hop."""
    z, _ = block_power(x, .1, .01)
    return float(to_lufs(z.max()))
