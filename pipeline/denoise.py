"""Light voice isolation (revision 5): stationary spectral noise reduction with the clip's own noise profile.

The room noise in these takes is mostly low rumble (below 200 Hz it sits only 1-4 dB under her voice) plus a little
broadband hiss (about 20 dB under speech at 1-4 kHz). Per frequency bin we estimate the noise power from the quietest 10 %
of frames of the clip and apply a Wiener-style gain, then:
  - floor the gain at -9 dB (light: the room is still there, just quieter, so nothing sounds processed),
  - smooth the gain across frequency (5 bins) and over time (fast attack 15 ms, slower release 60 ms),
    so isolated time-frequency cells cannot flicker on and off ("musical noise", the robotic artefact).
Speech-dominated bins have gain close to 1, so her voice is not touched."""
import numpy as np
from scipy.signal import stft, istft
from scipy.ndimage import uniform_filter1d

def denoise(x, sr=48000, floor_db=-9.0, over=1.6, nfft=2048, hop=512):
    f, t, X = stft(x, sr, nperseg=nfft, noverlap=nfft - hop, boundary='even')
    P = np.abs(X) ** 2
    fr = P.sum(0); q = fr <= np.percentile(fr, 10)
    N = P[:, q].mean(1, keepdims=True) + 1e-20                    # noise power per bin
    G = np.clip(1 - over * N / (P + 1e-20), 0, 1)                # power-subtraction gain
    gmin = 10 ** (floor_db / 20)
    G = np.maximum(np.sqrt(G), gmin)                              # amplitude gain, floored
    G = uniform_filter1d(G, 5, axis=0)                            # smooth across frequency
    a_att = np.exp(-hop / sr / .015); a_rel = np.exp(-hop / sr / .060)
    Gs = np.empty_like(G); g = G[:, 0].copy()
    for i in range(G.shape[1]):                                   # smooth over time: gain rises fast, falls slowly
        up = G[:, i] > g
        g = np.where(up, a_att * g + (1 - a_att) * G[:, i], a_rel * g + (1 - a_rel) * G[:, i]); Gs[:, i] = g
    _, y = istft(X * Gs, sr, nperseg=nfft, noverlap=nfft - hop, boundary=True)
    y = y[:len(x)]
    if len(y) < len(x): y = np.concatenate([y, np.zeros(len(x) - len(y))])
    return y.astype(np.float32)
