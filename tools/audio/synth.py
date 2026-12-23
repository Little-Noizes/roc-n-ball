"""Tiny 1987-arcade style synthesiser for ROC N' BALL (24 Dec 2026, sample pack for Castro).
Everything is generated from code: pulse, triangle and noise voices with envelopes, like the sound
chips of the time. 44.1 kHz float buffers, written as 16-bit WAV."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, sosfiltfilt

SR = 44100
rng = np.random.default_rng(1987)


def t_(dur):
    return np.arange(int(round(dur * SR))) / SR


def note_hz(name):
    """'A4', 'F#5', 'Bb3' -> Hz."""
    names = {'C': -9, 'D': -7, 'E': -5, 'F': -4, 'G': -2, 'A': 0, 'B': 2}
    n = names[name[0]]
    i = 1
    if name[i] in '#b':
        n += 1 if name[i] == '#' else -1
        i += 1
    octave = int(name[i:])
    return 440.0 * 2 ** ((n + 12 * (octave - 4)) / 12)


def phase(freq, dur):
    f = np.broadcast_to(np.asarray(freq, float), (int(round(dur * SR)),))
    return np.cumsum(f) / SR


def pulse(freq, dur, duty=0.5):
    p = phase(freq, dur) % 1.0
    return np.where(p < duty, 1.0, -1.0) - (2 * duty - 1)    # zero mean, no DC offset


def tri(freq, dur):
    p = phase(freq, dur) % 1.0
    return 4 * np.abs(p - 0.5) - 1


def sine(freq, dur):
    return np.sin(2 * np.pi * phase(freq, dur))


def noise(dur):
    return rng.uniform(-1, 1, int(round(dur * SR)))


def env(dur, a=0.005, d=0.1, s=0.0, r=0.05, hold=None):
    """ADSR; hold = time before release (defaults to dur - r)."""
    n = int(round(dur * SR)); t = np.arange(n) / SR
    hold = dur - r if hold is None else hold
    e = np.where(t < a, t / max(a, 1e-6), 1.0)
    dec = np.exp(-(t - a) / max(d, 1e-6)) * (1 - s) + s
    e = np.where(t >= a, dec, e)
    rel = np.clip(1 - (t - hold) / max(r, 1e-6), 0, 1)
    return e * np.where(t > hold, rel, 1.0)


def expdecay(dur, tau):
    return np.exp(-t_(dur) / tau)


def lp(x, hz, order=2):
    return sosfilt(butter(order, hz, 'low', fs=SR, output='sos'), x)


def hp(x, hz, order=2):
    return sosfilt(butter(order, hz, 'high', fs=SR, output='sos'), x)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], 'band', fs=SR, output='sos'), x)


def mix(*parts):
    n = max(len(p) for p in parts)
    out = np.zeros(n)
    for p in parts:
        out[:len(p)] += p
    return out


def place(buf, x, at, loop=False):
    """Add x into buf at sample 'at'; with loop, whatever runs past the end wraps to the start."""
    i = int(round(at))
    n = len(buf)
    if loop:
        idx = (np.arange(len(x)) + i) % n
        np.add.at(buf, idx, x)
    else:
        j = min(n, i + len(x))
        buf[i:j] += x[:j - i]


def level(x, rms_db=-16.0, peak_db=-1.0, fade=0.01):
    """Even loudness for effects: DC removed, set to an RMS level, peaks softly limited, short fade-out."""
    x = hp(x - np.mean(x), 25)
    x = x / (np.sqrt(np.mean(x ** 2)) or 1.0) * 10 ** (rms_db / 20)
    ceil = 10 ** (peak_db / 20)
    x = np.tanh(x / ceil) * ceil
    n = min(len(x), int(fade * SR))
    if n:
        x[-n:] *= np.linspace(1, 0, n)
    return x


def normalise(x, peak_db=-1.0):
    m = np.max(np.abs(x)) or 1.0
    return x / m * 10 ** (peak_db / 20)


def softclip(x, drive=1.2):
    return np.tanh(x * drive) / np.tanh(drive)


def write(path, x, stereo=False):
    x = np.clip(x, -1, 1)
    data = (x * 32767).astype(np.int16)
    if stereo and data.ndim == 1:
        data = np.stack([data, data], 1)
    wavfile.write(path, SR, data)


def reverb(x, room=0.25, mix_=0.18):
    """Small feedback-delay reverb (a few comb filters), enough for a 'tail'."""
    out = x.copy()
    tail = np.zeros(len(x) + int(SR * 0.8))
    for d, g in ((0.0297, 0.7), (0.0371, 0.65), (0.0411, 0.6), (0.0437, 0.55)):
        k = int(d * SR); y = np.zeros(len(tail)); y[:len(x)] = x
        for i in range(k, len(y), k):
            y[i:i + k] += y[i - k:i][:len(y[i:i + k])] * g * room * 3
        tail += y * 0.25
    out = np.concatenate([out, np.zeros(len(tail) - len(out))]) * (1 - mix_) + lp(tail, 5000) * mix_
    return out
