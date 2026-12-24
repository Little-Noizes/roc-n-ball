"""Tiny sequencer and instruments for ROC N' BALL's music (all synthesised, original).

A Song is a stereo buffer of whole bars. Notes are placed by beat; with loop=True anything that runs
past the end wraps to the start, so loops are seamless. Effects (reverb, echo) on a loop are applied
circularly for the same reason.

Melody lines are strings on a grid (8 = eighth notes, 16 = sixteenths): a note name starts a note,
'.' holds it, '-' is a rest. Example: 'D5 . G5 . B5 A5 G5 -'.
"""
import numpy as np
from synth import SR, note_hz, lp, hp, bp, softclip

RNG = np.random.default_rng(2027)

# ------------------------------------------------------------------ pitch helpers
NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
FLAT = {'Db': 'C#', 'Eb': 'D#', 'Gb': 'F#', 'Ab': 'G#', 'Bb': 'A#'}


def midi(name):
    n = name[:-1]; o = int(name[-1])
    n = FLAT.get(n, n)
    return NAMES.index(n) + 12 * (o + 1)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def mname(m):
    return NAMES[m % 12] + str(m // 12 - 1)


CHORD_TYPES = {'': [0, 4, 7], 'm': [0, 3, 7], '7': [0, 4, 7, 10], 'm7': [0, 3, 7, 10], 'maj7': [0, 4, 7, 11],
               '5': [0, 7, 12], 'sus4': [0, 5, 7], '6': [0, 4, 7, 9], 'dim': [0, 3, 6], 'add9': [0, 4, 7, 14]}


def chord(sym, low=55):
    """Chord symbol -> midi notes, root placed at or above 'low'."""
    root = sym[:2] if len(sym) > 1 and sym[1] in '#b' else sym[:1]
    kind = sym[len(root):]
    r = NAMES.index(FLAT.get(root, root))
    while r < low:
        r += 12
    return [r + i for i in CHORD_TYPES[kind]]


def root_of(sym, octave=2):
    root = sym[:2] if len(sym) > 1 and sym[1] in '#b' else sym[:1]
    return NAMES.index(FLAT.get(root, root)) + 12 * (octave + 1)


def harmonise(line, scale, steps=-2):
    """Diatonic harmony: every note moved 'steps' scale degrees (-2 = a third below)."""
    sc = [NAMES.index(FLAT.get(s, s)) for s in scale]
    out = []
    for tok in line.split():
        if tok in '.-':
            out.append(tok); continue
        m = midi(tok)
        pcs = sorted(set((p + 12 * k) for p in sc for k in range(11)))
        if m not in pcs:      # chromatic note: keep a plain third or so
            out.append(mname(m - 4)); continue
        i = pcs.index(m)
        out.append(mname(pcs[i + steps]))
    return ' '.join(out)


def parse(line, grid=8):
    """'D5 . G5 -' -> [(midi, start_step, length_steps)]."""
    toks = line.split()
    notes = []
    k = 0
    while k < len(toks):
        tok = toks[k]
        if tok in '.-':
            k += 1; continue
        j = k + 1
        while j < len(toks) and toks[j] == '.':
            j += 1
        notes.append((midi(tok), k, j - k))
        k = j
    return notes


# ------------------------------------------------------------------ waveforms
def tt(n):
    return np.arange(n) / SR


def ph(f, n):
    f = np.broadcast_to(np.asarray(f, float), (n,)) if np.ndim(f) else np.full(n, float(f))
    return np.cumsum(f) / SR


def sq(f, n, duty=0.5):
    p = ph(f, n) % 1.0
    return np.where(p < duty, 1.0, -1.0) - (2 * duty - 1)


def saw(f, n):
    return 2 * (ph(f, n) % 1.0) - 1


def tri_(f, n):
    p = ph(f, n) % 1.0
    return 4 * np.abs(p - 0.5) - 1


def sin_(f, n):
    return np.sin(2 * np.pi * ph(f, n))


def adsr(n, a=0.005, d=0.1, s=0.7, r=0.05, gate=None):
    """Envelope over n samples; the gate (note length) ends at n - r if not given."""
    a_, d_, r_ = int(a * SR), int(d * SR), int(r * SR)
    g = n - r_ if gate is None else min(int(gate * SR), n)
    e = np.full(n, s, float)
    e[:a_] = np.linspace(0, 1, a_, endpoint=False) if a_ else e[:a_]
    dd = slice(a_, min(a_ + d_, n))
    e[dd] = 1 - (1 - s) * np.linspace(0, 1, dd.stop - dd.start, endpoint=False) if dd.stop > dd.start else e[dd]
    if g < n:
        e[g:] = e[max(g - 1, 0)] * np.linspace(1, 0, n - g)
    return e


def dec(n, tau):
    return np.exp(-tt(n) / tau)


def vibrato(f, n, rate=5.5, depth=0.006, delay=0.12):
    t = tt(n)
    return f * (1 + depth * np.sin(2 * np.pi * rate * t) * np.clip((t - delay) / 0.15, 0, 1))


# ------------------------------------------------------------------ instruments (each returns mono)
_cache = {}


def cached(fn):
    def w(*args, **kw):
        key = (fn.__name__, args, tuple(sorted(kw.items())))
        if key not in _cache:
            _cache[key] = fn(*args, **kw)
        return _cache[key]
    return w


@cached
def chip(m, dur, duty=0.25, vib=True, a=0.004, d=0.12, s=0.7, r=0.05, oct_=0):
    n = int((dur + r) * SR)
    f = hz(m + 12 * oct_)
    f = vibrato(f, n) if vib else f
    return sq(f, n, duty) * adsr(n, a, d, s, r, gate=dur)


@cached
def gralla(m, dur):
    """Catalan double-reed shawm: loud, nasal, a small scoop into each note, vibrato."""
    n = int((dur + 0.04) * SR)
    t = tt(n)
    f = hz(m) * (1 - 0.025 * np.exp(-t / 0.025))
    f = vibrato(f, n, 6.0, 0.008, 0.18)
    x = 0.6 * saw(f, n) + 0.5 * sq(f, n, 0.18)
    x = bp(x, 700, 5200) + 0.6 * bp(x, 1100, 1700) + 0.4 * bp(x, 2400, 3200)
    x = softclip(x * 1.6, 1.4)
    return x * adsr(n, 0.012, 0.06, 0.85, 0.04, gate=dur) * 0.6


@cached
def brass(m, dur, bright=1.0):
    """Ska horn section voice: saw with a filter that opens on the attack."""
    n = int((dur + 0.05) * SR)
    f = vibrato(hz(m), n, 5.0, 0.004, 0.2)
    x = saw(f, n) * 0.7 + sq(f * 1.003, n, 0.5) * 0.3
    e = adsr(n, 0.02, 0.12, 0.75, 0.05, gate=dur)
    x = lp(x, 1500 + 2500 * bright) * 0.6 + lp(x, 900) * 0.4
    return softclip(x * e * 1.3, 1.2) * 0.7


@cached
def tri_bass(m, dur, r=0.03):
    n = int((dur + r) * SR)
    return tri_(hz(m), n) * adsr(n, 0.004, 0.25, 0.75, r, gate=dur)


@cached
def synth_bass(m, dur, cutoff=900):
    n = int((dur + 0.03) * SR)
    f = hz(m)
    x = saw(f, n) * 0.6 + sq(f * 0.5, n, 0.5) * 0.4
    x = lp(x * adsr(n, 0.003, 0.15, 0.6, 0.03, gate=dur), cutoff, 2)
    return x


def ks_raw(f, n, decay=0.996, bright=0.6, seed=0):
    """Karplus-Strong plucked string, block-vectorised."""
    N = max(2, int(round(SR / f - 0.5)))
    r = np.random.default_rng(seed + N)
    exc = r.uniform(-1, 1, N)
    # brightness: blend with a smoothed copy
    sm = np.convolve(exc, np.ones(4) / 4, 'same')
    exc = bright * exc + (1 - bright) * sm
    y = np.zeros(n + N + 1)
    y[1:N + 1] = exc
    c = 0.5 * decay
    k = N + 1
    while k < len(y):
        j = min(k + N, len(y))
        y[k:j] = c * (y[k - N:j - N] + y[k - N - 1:j - N - 1])
        k = j
    return y[1:n + 1]


@cached
def pluck(m, dur, decay=0.996, bright=0.6, mute=0.0, seed=0):
    """Nylon/steel string; 'mute' > 0 damps quickly (palm mute / golpe)."""
    n = int((dur + 0.08) * SR)
    x = ks_raw(hz(m), n, decay * (1 - mute * 0.03), bright, seed)
    x *= adsr(n, 0.0005, 0.0, 1.0, 0.06, gate=dur)
    return x


@cached
def dist_chord(root, dur, mute=False, fifth=True):
    """Distorted power chord (root, fifth, octave) for the rock track."""
    n = int((dur + 0.06) * SR)
    notes = [root, root + 7, root + 12] if fifth else [root, root + 12]
    x = sum(ks_raw(hz(m) * (1 + 0.002 * i), n, 0.9993 if not mute else 0.99, 0.8, i) for i, m in enumerate(notes))
    if mute:
        x *= dec(n, 0.07)
    x = softclip(x * 7.0, 2.0)
    x = lp(hp(x, 90), 3200, 2) + 0.25 * bp(x, 1500, 2600)
    return x * adsr(n, 0.001, 0.0, 1.0, 0.05, gate=dur) * 0.45


@cached
def rock_lead(m, dur, bend=0.0):
    n = int((dur + 0.08) * SR)
    t = tt(n)
    f = hz(m) * 2 ** (bend * np.clip(1 - t / 0.08, 0, 1) * -1 / 12)
    f = vibrato(f, n, 6.2, 0.010, 0.2)
    x = saw(f, n) * 0.6 + sq(f * 1.004, n, 0.3) * 0.5
    x = softclip(lp(x, 4200) * 3.5, 1.8)
    x = bp(x, 300, 5000)
    return x * adsr(n, 0.004, 0.1, 0.85, 0.06, gate=dur) * 0.5


@cached
def piano(m, dur, vel=1.0):
    """House piano stab: decaying harmonics plus a hammer click."""
    n = int((dur + 0.25) * SR)
    f = hz(m)
    x = np.zeros(n)
    for k, amp in ((1, 1.0), (2, 0.55), (3, 0.3), (4, 0.18), (5, 0.1), (6, 0.06)):
        x += amp * np.sin(2 * np.pi * f * k * (1 + 0.0004 * k * k) * tt(n)) * dec(n, 0.9 / k ** 0.7)
    x += hp(RNG.standard_normal(n) * dec(n, 0.004), 2000) * 0.2
    return x * adsr(n, 0.001, 0.0, 1.0, 0.2, gate=dur) * 0.35 * vel


@cached
def pad(m, dur, bright=1800):
    n = int((dur + 0.4) * SR)
    f = hz(m)
    x = saw(f * 0.997, n) + saw(f * 1.003, n) + 0.5 * saw(f * 2.001, n)
    x = lp(x, bright, 2)
    return x * adsr(n, 0.25, 0.3, 0.8, 0.4, gate=dur) * 0.18


@cached
def bell(m, dur):
    n = int((dur + 0.6) * SR)
    f = hz(m)
    mod = np.sin(2 * np.pi * f * 3.5 * tt(n)) * 2.0 * dec(n, 0.3)
    x = np.sin(2 * np.pi * f * tt(n) + mod) * dec(n, 0.6)
    return x * 0.35


# ------------------------------------------------------------------ drums (mono, fixed)
def _noise(n, seed):
    return np.random.default_rng(seed).standard_normal(n)


DRUMS = {}


def drum(name):
    if name in DRUMS:
        return DRUMS[name]
    if name == 'kick':
        n = int(0.35 * SR); t = tt(n)
        f = 48 + 110 * np.exp(-t / 0.035)
        x = sin_(f, n) * dec(n, 0.16) + 0.25 * hp(_noise(n, 1), 1500) * dec(n, 0.004)
    elif name == 'kick4':          # house kick: longer, punchier
        n = int(0.45 * SR); t = tt(n)
        f = 46 + 140 * np.exp(-t / 0.03)
        x = softclip(sin_(f, n) * dec(n, 0.22) * 1.5, 1.3) + 0.2 * hp(_noise(n, 2), 2000) * dec(n, 0.003)
    elif name == 'chipkick':
        n = int(0.2 * SR); t = tt(n)
        x = sq(60 + 200 * np.exp(-t / 0.02), n, 0.5) * dec(n, 0.06) * 0.7
    elif name == 'snare':
        n = int(0.28 * SR)
        x = hp(_noise(n, 3), 1200) * dec(n, 0.07) * 0.7 + sin_(190 * (1 + 0.3 * dec(n, 0.01)), n) * dec(n, 0.05) * 0.6
    elif name == 'rimshot':
        n = int(0.15 * SR)
        x = bp(_noise(n, 4), 1500, 6000) * dec(n, 0.02) + sin_(420, n) * dec(n, 0.02) * 0.8
    elif name == 'timbal':        # festa major side drum: dry, rattly
        n = int(0.2 * SR)
        x = bp(_noise(n, 5), 900, 7000) * dec(n, 0.045) * 0.8 + sin_(240, n) * dec(n, 0.03) * 0.4
    elif name == 'timbal_ghost':
        x = drum('timbal') * 0.35
        DRUMS[name] = x; return x
    elif name == 'hat':
        n = int(0.06 * SR)
        x = hp(_noise(n, 6), 7000) * dec(n, 0.012) * 0.5
    elif name == 'ohat':
        n = int(0.3 * SR)
        x = hp(_noise(n, 7), 6500) * dec(n, 0.09) * 0.45
    elif name == 'shaker':
        n = int(0.09 * SR)
        e = np.minimum(tt(n) / 0.02, 1) * dec(n, 0.03)
        x = bp(_noise(n, 8), 5000, 11000) * e * 0.4
    elif name == 'clap':
        n = int(0.3 * SR)
        x = np.zeros(n)
        for at, g in ((0, 1.0), (0.009, 0.8), (0.018, 0.6)):
            i = int(at * SR)
            b = bp(_noise(n - i, 9 + i), 900, 6000) * dec(n - i, 0.011 if g < 0.6 else 0.06) * g
            x[i:] += b
        x *= 0.6
    elif name == 'palma':          # flamenco hand clap, drier and higher
        n = int(0.12 * SR)
        x = bp(_noise(n, 10), 1500, 7000) * dec(n, 0.014) * 0.8
    elif name == 'palma_soft':
        n = int(0.12 * SR)
        x = bp(_noise(n, 11), 600, 3000) * dec(n, 0.02) * 0.5
    elif name in ('bongo_hi', 'bongo_lo'):
        n = int(0.18 * SR); f0 = 420 if name == 'bongo_hi' else 300
        x = sin_(f0 * (1 + 0.25 * dec(n, 0.008)), n) * dec(n, 0.06) + bp(_noise(n, 12), 1000, 4000) * dec(n, 0.004) * 0.3
    elif name == 'crash':
        n = int(1.8 * SR)
        x = hp(_noise(n, 13), 3500) * dec(n, 0.5) * 0.45 + bp(_noise(n, 14), 5000, 9000) * dec(n, 0.25) * 0.2
    elif name == 'ride':
        n = int(0.5 * SR)
        x = bp(_noise(n, 15), 4000, 10000) * dec(n, 0.2) * 0.25 + sin_(3200, n) * dec(n, 0.15) * 0.05
    elif name in ('tom_hi', 'tom_lo', 'timp'):
        n = int((0.4 if name != 'timp' else 1.0) * SR)
        f0 = {'tom_hi': 180, 'tom_lo': 110, 'timp': 87}[name]
        x = sin_(f0 * (1 + 0.4 * dec(n, 0.02)), n) * dec(n, 0.18 if name != 'timp' else 0.45) + lp(_noise(n, 16), 800) * dec(n, 0.02) * 0.3
    elif name == 'cowbell':
        n = int(0.25 * SR)
        x = bp(sq(560, n) + sq(845, n), 400, 3000) * dec(n, 0.07) * 0.4
    elif name == 'tamb':
        n = int(0.15 * SR)
        x = hp(_noise(n, 17), 6000) * dec(n, 0.04) * 0.5 * (1 + 0.5 * np.sin(2 * np.pi * 70 * tt(n)))
    elif name == 'riser':
        n = int(2.0 * SR); t = tt(n)
        x = bp(_noise(n, 18), 800, 9000) * (t / 2.0) ** 2 * 0.7
    else:
        raise KeyError(name)
    DRUMS[name] = x
    return x


# ------------------------------------------------------------------ song
class Song:
    def __init__(self, bpm, bars, loop=True, beats=4):
        self.bpm = bpm
        self.spb = 60.0 / bpm
        self.beats = beats
        self.bars = bars
        self.loop = loop
        self.n = int(round(bars * beats * self.spb * SR))
        self.buses = {}

    def bus(self, name):
        if name not in self.buses:
            self.buses[name] = np.zeros((2, self.n))
        return self.buses[name]

    def at(self, bar, beat=0.0):
        return (bar * self.beats + beat) * self.spb

    def put(self, bus, x, time_s, pan=0.0, gain=1.0):
        b = self.bus(bus)
        i = int(round(time_s * SR))
        l = np.cos((pan + 1) * np.pi / 4) * np.sqrt(2) * gain
        r = np.sin((pan + 1) * np.pi / 4) * np.sqrt(2) * gain
        x = np.asarray(x)
        if self.loop:
            i %= self.n
            k = 0
            while k < len(x):
                j = min(len(x) - k, self.n - i)
                b[0, i:i + j] += x[k:k + j] * l
                b[1, i:i + j] += x[k:k + j] * r
                k += j; i = 0
        else:
            if i >= self.n:
                return
            j = min(len(x), self.n - i)
            b[0, i:i + j] += x[:j] * l
            b[1, i:i + j] += x[:j] * r

    # --- patterns
    def line(self, bus, bar, text, inst, grid=8, pan=0.0, gain=1.0, legato=0.92, **kw):
        step = self.spb * 4 / grid
        assert len(text.split()) == grid, (bar, text)
        for m, k, length in parse(text, grid):
            self.put(bus, inst(m, round(length * step * legato, 4), **kw), self.at(bar) + k * step, pan, gain)

    def lines(self, bus, bar, bars_text, inst, **kw):
        for i, txt in enumerate(bars_text):
            self.line(bus, bar + i, txt, inst, **kw)

    def drums(self, bus, bar, pattern, name, gain=1.0, pan=0.0, swing=0.0, human=0.0):
        """pattern: 16 chars per bar ('x' hit, 'o' soft, '.' none); several bars joined by spaces allowed."""
        bars_ = pattern.split(' ') if ' ' in pattern else [pattern]
        for bi, p in enumerate(bars_):
            steps = len(p)
            for k, c in enumerate(p):
                if c == '.':
                    continue
                g = gain * {'x': 1.0, 'X': 1.3, 'o': 0.45}.get(c, 1.0)
                off = swing * self.spb / 4 if (k % 2 == 1) else 0.0
                jit = (RNG.random() - 0.5) * human
                self.put(bus, drum(name), self.at(bar + bi) + k * self.spb * 4 / steps + off + jit, pan, g)

    # --- mixing
    def _mix(self, names, sends):
        """Pre-master mix of some buses with their reverb and echo sends (all linear)."""
        mixL = np.zeros(self.n); mixR = np.zeros(self.n)
        rev = np.zeros((2, self.n)); echo = np.zeros((2, self.n))
        for name in names:
            b = self.buses[name]
            mixL += b[0]; mixR += b[1]
            r_amt, e_amt = sends.get(name, (0.0, 0.0))
            if r_amt:
                rev += b * r_amt
            if e_amt:
                echo += b * e_amt
        out = np.stack([mixL, mixR])
        if echo.any():
            d = int(self.spb * 0.75 * SR)
            e = np.zeros_like(echo); src = echo.copy()
            for k in range(1, 4):
                src = np.stack([lp(np.roll(src[1], d) if self.loop else _shift(src[1], d), 3500),
                                lp(np.roll(src[0], d) if self.loop else _shift(src[0], d), 3500)]) * 0.55
                e += src
            out += e
        if rev.any():
            out += reverb_ir(rev, self.loop)
        return _dc(out, self.loop)

    def render(self, sends=None, master_rms=-14.0, eq=None, stem_peak=None):
        """Mix the buses. sends: {bus: (reverb_amount, echo_amount)}; echo is a dotted-eighth delay.
        stem_peak: {bus: dBFS}, sets that bus so its peak in the finished track is that level
        (Castro, 24 Dec: Barceloneta's filtered bass normalised at -3 dB)."""
        sends = sends or {}
        if stem_peak and master_rms is not None:
            (name, peak_db), = stem_peak.items()
            rest = self._mix([k for k in self.buses if k != name], sends)
            stem = self._mix([name], sends)
            want = 10 ** (peak_db / 20)
            target = 10 ** (master_rms / 20)
            lo, hi = 0.0, 100.0
            for _ in range(60):
                g = (lo + hi) / 2
                k = target / np.sqrt(np.mean((rest + g * stem) ** 2))
                if g * k * np.abs(stem).max() < want:
                    lo = g
                else:
                    hi = g
            out = rest + g * stem
            self.stem_gain = g
        else:
            out = self._mix(list(self.buses), sends)
        if eq:
            out = eq(out)
        return out if master_rms is None else master(out, master_rms)


def master(out, rms_db=-14.0, peak_db=-2.0):
    rms = np.sqrt(np.mean(out ** 2))
    out = out / rms * 10 ** (rms_db / 20)
    ceil = 10 ** (peak_db / 20)
    return np.tanh(out / ceil) * ceil


def pump(song, bus, depth=0.6, release=0.22):
    """Sidechain-style pumping: the bus ducks on every beat and swells back."""
    b = song.bus(bus)
    beat = int(song.spb * SR)
    t = np.arange(song.n) % beat / SR
    g = 1 - depth * np.exp(-t / release * 3) * (t < song.spb)
    b *= g


def _shift(x, d):
    y = np.zeros_like(x); y[d:] = x[:-d]
    return y


def _dc(out, loop):
    if loop:
        n = out.shape[1]
        return np.stack([hp(np.tile(ch, 2), 25)[n:] for ch in out])
    return np.stack([hp(ch - ch[:2000].mean(), 25) for ch in out])


_IR = None


def reverb_ir(x, loop, seconds=1.6):
    """Convolution reverb with a synthetic stereo tail; circular for loops."""
    global _IR
    if _IR is None:
        n = int(seconds * SR)
        t = tt(n)
        irs = []
        for s in (101, 202):
            r = np.random.default_rng(s).standard_normal(n) * np.exp(-t / 0.35)
            r = lp(r, 6000)
            r[:int(0.012 * SR)] = 0
            irs.append(r / np.sqrt(np.sum(r ** 2)))
        _IR = irs
    out = []
    for ch, ir in zip(x, _IR):
        n = len(ch)
        if loop:
            L = n
            H = np.fft.rfft(np.pad(ir, (0, max(0, L - len(ir))))[:L])
            out.append(np.fft.irfft(np.fft.rfft(ch) * H, L))
        else:
            L = n + len(ir)
            y = np.fft.irfft(np.fft.rfft(ch, L) * np.fft.rfft(ir, L), L)[:n]
            out.append(y)
    return np.stack(out)


def bus_filter(song, bus, fn):
    """Filter one bus (e.g. a gentler guitar); on a loop the filter runs over two laps so the seam stays clean."""
    b = song.bus(bus)
    n = song.n
    for c in range(2):
        b[c] = fn(np.tile(b[c], 2))[n:] if song.loop else fn(b[c])
