"""ROC N' BALL jingles, effects and stage sounds (all synthesised, original). See make_audio.py."""
import numpy as np
from synth import SR, note_hz, lp, hp, bp, softclip, reverb, env, expdecay, noise, sine, pulse, t_, mix, place
from music import Song, chip, brass, tri_bass, pluck, pad, bell, chord, root_of, drum, midi, hz, sq, saw, tri_, sin_, adsr, dec, tt, master
import make_samples as S

R = np.random.default_rng(424242)


def mono(x):
    return x if x.ndim == 1 else x.mean(axis=0)


def _sustain_song(bars, bpm=120):
    return Song(bpm, bars, loop=False)


def _stabs(s, bus, t, sym, inst, low=55, gain=1.0, dur=0.3):
    for i, m in enumerate(chord(sym, low)):
        s.put(bus, inst(m, dur), t, 0.15 * (i - 1), gain / 2.2)


def trim(out, seconds, fade=0.15):
    n = int(seconds * SR)
    out = out[:, :n].copy()
    f = int(fade * SR)
    out[:, -f:] *= np.linspace(1, 0, f) ** 2
    return out


# =================================================================== jingles (stereo)
def jingle_vs():
    s = _sustain_song(2)
    for t_s, g in ((0.0, 1.0), (0.375, 0.8)):
        _stabs(s, 'st', t_s, 'Dm', brass, 50, 1.2 * g, 0.22)
        s.put('drm', drum('tom_lo'), t_s, 0, 0.9 * g)
        s.put('drm', drum('timp'), t_s, 0, 0.7 * g)
    for k in range(8):
        s.put('drm', drum('snare'), 0.75 + k * 0.0938, 0, 0.25 + 0.5 * k / 8)
    s.put('fx', drum('riser')[int(1.25 * SR):], 0.75, 0, 1.0)
    _stabs(s, 'st', 1.5, 'A', brass, 52, 1.4, 1.2)
    for m in chord('A', 64):
        s.put('st', chip(m, 1.1, 0.25), 1.5, 0, 0.18)
    s.put('drm', drum('crash'), 1.5, 0, 1.0)
    s.put('drm', drum('kick'), 1.5, 0, 1.0)
    out = s.render({'st': (0.25, 0.0), 'drm': (0.1, 0.0)}, master_rms=None)
    return master(trim(out, 3.0, 0.4), -14.0)


def jingle_match_win():
    x = S.jingle_win()
    return master(np.stack([x, x]), -14.0)


def jingle_match_lose():
    """Sad but funny: four sliding notes with a wobble at the end."""
    n = int(3.0 * SR)
    out = np.zeros(n)
    notes = [('G4', 0.0, 0.42), ('F#4', 0.45, 0.42), ('F4', 0.9, 0.42), ('E4', 1.35, 1.45)]
    for i, (nm, at, d) in enumerate(notes):
        k = int(d * SR); t = tt(k)
        f = note_hz(nm) * (1 - 0.02 * np.exp(-t / 0.05))
        if i == 3:
            f = f * (1 + 0.025 * np.sin(2 * np.pi * 6.5 * t) * np.clip(t / 0.3, 0, 1)) * (1 - 0.03 * np.clip((t - 0.9) / 0.5, 0, 1))
        x = saw(f, k) * 0.6 + sq(f, k, 0.3) * 0.4
        # 'wah': the filter opens then closes on every note, like a plunger mute
        cut = 500 + 1800 * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.5
        y = np.zeros(k); st = 0
        blk = 256
        for j in range(0, k, blk):
            y[j:j + blk] = lp(x[max(0, j - 512):j + blk], float(cut[j]))[-len(x[j:j + blk]):]
        y *= adsr(k, 0.02, 0.1, 0.85, 0.12 if i < 3 else 0.4)
        place(out, y * 0.6, at * SR)
    place(out, tri_bass(midi('E2'), 1.3) * 0.5, 1.35 * SR)
    out = reverb(out, 0.2, 0.12)[:n]
    return master(np.stack([out, out]), -15.0)


def jingle_stage_won():
    s = _sustain_song(2, 150)
    seq = ['C5', 'E5', 'G5', 'C6', 'E6', 'G6']
    for k, nm in enumerate(seq):
        s.put('ld', chip(midi(nm), 0.09, 0.25, False), k * 0.1, 0.2 * (k % 2) - 0.1, 0.5)
    _stabs(s, 'st', 0.6, 'C', brass, 55, 1.2, 1.6)
    s.put('ld', chip(midi('C6'), 1.5, 0.25), 0.6, 0, 0.45)
    s.put('ld', bell(midi('G6'), 1.0), 0.6, 0.3, 0.4)
    s.put('drm', drum('crash'), 0.6, 0, 0.8)
    s.put('drm', drum('kick'), 0.6, 0, 1.0)
    for k in range(6):
        s.put('drm', drum('snare'), k * 0.1, 0, 0.2 + 0.08 * k)
    out = s.render({'ld': (0.25, 0.1), 'st': (0.2, 0.0), 'drm': (0.08, 0.0)}, master_rms=None)
    return master(trim(out, 3.0, 0.6), -14.0)


def jingle_melbourne_unlock():
    s = _sustain_song(4)
    # mysterious: low drone and whole-tone bells climbing, a cymbal swell
    s.put('pad', pad(midi('E2'), 2.8, 600), 0.0, 0, 1.2)
    s.put('pad', pad(midi('B2'), 2.8, 600), 0.0, 0, 0.8)
    wt = ['E5', 'F#5', 'G#5', 'A#5', 'C6', 'D6', 'E6', 'F#6', 'G#6', 'A#6']
    for k, nm in enumerate(wt):
        s.put('bl', bell(midi(nm), 0.5), 0.2 + k * 0.26, 0.6 * np.sin(k), 0.45)
    swell = hp(noise(3.0), 3000) * (t_(3.0) / 3.0) ** 3 * 0.5
    s.put('fx', swell, 0.0, 0, 1.0)
    # triumphant
    t0 = 3.0
    fan = [('E5', 0.0, 0.12), ('E5', 0.133, 0.12), ('E5', 0.266, 0.12), ('B5', 0.4, 0.3), ('G#5', 0.75, 0.15), ('B5', 0.9, 0.15), ('E6', 1.05, 1.8)]
    for nm, at, d in fan:
        s.put('br', brass(midi(nm), d), t0 + at, 0.1, 0.7)
        s.put('br', chip(midi(nm), d, 0.25), t0 + at, -0.1, 0.25)
    _stabs(s, 'br', t0 + 1.05, 'E', brass, 52, 1.3, 1.8)
    for at in (0.0, 0.4, 1.05):
        s.put('drm', drum('timp'), t0 + at, 0, 0.9)
    s.put('drm', drum('crash'), t0 + 1.05, 0, 1.0)
    s.put('drm', drum('kick'), t0 + 1.05, 0, 0.9)
    out = s.render({'bl': (0.5, 0.25), 'pad': (0.3, 0.0), 'br': (0.25, 0.0), 'drm': (0.1, 0.0)}, master_rms=None)
    return master(trim(out, 6.0, 0.8), -14.0)


def jingle_tournament_lost():
    s = _sustain_song(2, 100)
    for nm, at, d in (('A4', 0.0, 0.5), ('E4', 0.55, 0.5), ('C4', 1.1, 0.5), ('A3', 1.65, 1.1)):
        s.put('ld', chip(midi(nm), d, 0.5), at, 0, 0.55)
        s.put('ld', chip(midi(nm) - 12, d, 0.25), at, 0, 0.2)
    for m in chord('Am', 45):
        s.put('pad', pad(m, 1.2, 700), 1.65, 0, 0.6)
    s.put('drm', drum('tom_lo'), 1.65, 0, 0.9)
    s.put('drm', drum('timp'), 1.65, 0, 0.6)
    out = s.render({'ld': (0.3, 0.0), 'pad': (0.3, 0.0)}, master_rms=None)
    return master(trim(out, 3.0, 0.5), -15.0)


def jingle_match_point():
    s = _sustain_song(2, 140)
    for k in range(10):
        s.put('drm', drum('snare'), k * 0.05, 0, 0.2 + 0.05 * k)
    for k, nm in enumerate(['G5', 'B5', 'D6', 'G6']):
        s.put('ld', chip(midi(nm), 0.07 if k < 3 else 0.7, 0.25), 0.5 + k * 0.08, 0, 0.5)
    _stabs(s, 'st', 0.74, 'G', brass, 55, 1.1, 0.8)
    s.put('drm', drum('crash'), 0.74, 0, 0.6)
    s.put('drm', drum('kick'), 0.74, 0, 0.9)
    out = s.render({'ld': (0.25, 0.1), 'st': (0.2, 0.0), 'drm': (0.06, 0.0)}, master_rms=None)
    return master(trim(out, 2.0, 0.5), -14.0)


# =================================================================== effects (mono)
def menu_back():
    a = pulse(990, 0.06, 0.25) * env(0.06, 0.001, 0.04, 0.3, 0.02)
    b = pulse(660, 0.16, 0.25) * env(0.16, 0.001, 0.08, 0.2, 0.06)
    return mix(a * 0.5, np.concatenate([np.zeros(int(0.05 * SR)), b * 0.5]))


def serve_safe():
    body = S.thump(330, 200, 0.3, 0.04)
    slap = bp(noise(0.3), 600, 3000) * expdecay(0.3, 0.008)
    return body * 0.8 + slap * 0.5


def serve_power():
    toss = bp(noise(0.12), 2000, 6000) * np.linspace(0, 1, int(0.12 * SR)) * 0.1
    hit = hp(noise(0.4), 800) * expdecay(0.4, 0.015) + S.thump(180, 70, 0.4, 0.06) * 1.0 + lp(noise(0.4), 3000) * expdecay(0.4, 0.004) * 0.8
    return np.concatenate([toss, softclip(hit, 1.6)])


def block():
    slap = bp(noise(0.3), 700, 5000) * expdecay(0.3, 0.01)
    body = S.thump(240, 120, 0.3, 0.05)
    hands = bp(noise(0.3), 1500, 4000) * expdecay(0.3, 0.025) * 0.5
    return softclip(slap * 1.2 + body * 0.8 + hands, 1.4)


def ball_grass():
    thud = S.thump(110, 55, 0.4, 0.06) * 0.9
    swish = bp(noise(0.4), 800, 3000) * (np.minimum(t_(0.4) / 0.01, 1) * expdecay(0.4, 0.05)) * 0.15
    return lp(thud + swish, 2500)


def jump():
    d = 0.2
    sweep = bp(noise(d), 600, 2500) * np.sin(np.pi * t_(d) / d) ** 2
    return sweep * 0.5


def land():
    d = 0.18
    return lp(noise(d), 1200) * expdecay(d, 0.03) * 0.8 + S.thump(90, 60, d, 0.03) * 0.4


def dive():
    d = 0.6
    t = t_(d)
    slide = bp(noise(d), 500, 5000) * np.minimum(t / 0.02, 1) * np.exp(-t / 0.25) * (1 + 0.3 * np.sin(2 * np.pi * 23 * t))
    thump_ = S.thump(100, 50, d, 0.05)
    return slide * 0.8 + thump_ * 0.7


def point_lost():
    notes = ['A5', 'F5', 'D5']
    parts = []
    for i, nm in enumerate(notes):
        dur = 0.45 if i == 2 else 0.11
        x = pulse(note_hz(nm), dur, 0.5) * env(dur, 0.002, 0.15, 0.25, 0.2 if i == 2 else 0.02)
        parts.append(np.concatenate([np.zeros(int(i * 0.11 * SR)), x]))
    return lp(mix(*parts), 5000) * 0.4


def out_buzzer():
    d = 0.5
    x = pulse(110, d, 0.5) + pulse(117, d, 0.5) * 0.8 + pulse(220, d, 0.3) * 0.3
    return lp(x, 2500) * env(d, 0.005, 0.05, 0.85, 0.06) * 0.35


def pause():
    a = pulse(1047, 0.07, 0.5) * env(0.07, 0.001, 0.03, 0.4, 0.02)
    b = pulse(784, 0.16, 0.5) * env(0.16, 0.001, 0.06, 0.3, 0.06)
    return mix(a * 0.4, np.concatenate([np.zeros(int(0.08 * SR)), b * 0.4]))


def applause(d=3.2):
    """Small beach crowd: a few dozen people clapping, stereo."""
    n = int(d * SR)
    out = np.zeros((2, n))
    clap_n = int(0.1 * SR)
    for person in range(28):
        rate = R.uniform(4.0, 6.5)
        pan = R.uniform(-0.8, 0.8)
        lo = R.uniform(600, 1400); hi = R.uniform(3000, 6500)
        t0 = R.uniform(0, 0.25)
        tt_ = t0
        gl = np.cos((pan + 1) * np.pi / 4); gr = np.sin((pan + 1) * np.pi / 4)
        while tt_ < d - 0.1:
            fade = min(1.0, (d - tt_) / 1.4) * min(1.0, tt_ / 0.2 + 0.3)
            c = bp(R.standard_normal(clap_n), lo, hi) * np.exp(-np.arange(clap_n) / SR / 0.012) * fade * R.uniform(0.6, 1.0)
            i = int(tt_ * SR)
            j = min(n, i + clap_n)
            out[0, i:j] += c[:j - i] * gl
            out[1, i:j] += c[:j - i] * gr
            tt_ += 1 / rate * R.uniform(0.85, 1.15)
    return master(out, -20.0)


def kangaroo_hop():
    d = 0.3
    return lp(S.thump(85, 50, d, 0.05) * 0.9 + lp(noise(d), 1500) * expdecay(d, 0.025) * 0.5, 2000)


# =================================================================== stage sounds (stereo, loops are circular)
def circular_noise(n, shape, seed):
    f = np.fft.rfftfreq(n, 1 / SR)
    r = np.random.default_rng(seed)
    spec = (r.standard_normal(len(f)) + 1j * r.standard_normal(len(f))) * shape(np.maximum(f, 1.0))
    x = np.fft.irfft(spec, n)
    return x / np.max(np.abs(x))


def waves(L, events, seed=0, rough=1.0, size_scale=1.0, stereo_seed=1):
    """Sea on a beach: events = [(time, size)], periodic in L."""
    n = int(L * SR); t = np.arange(n) / SR
    out = []
    for ch in range(2):
        sd = seed + ch * stereo_seed * 17
        rumble = circular_noise(n, lambda f: 1 / f ** 0.9 * (f < 700), sd + 1)
        surf = circular_noise(n, lambda f: ((f > 300) & (f < 6000)) / f ** 0.4, sd + 2)
        fizz = circular_noise(n, lambda f: (f > 2500) / f ** 0.2, sd + 3)
        wave = np.zeros(n); crash = np.zeros(n)
        for at, size in events:
            size *= size_scale
            p = (t - at) % L
            wave += size * (np.clip(p / 2.2, 0, 1) ** 2 * (p < 2.2) + np.exp(-(p - 2.2) / 1.6) * (p >= 2.2))
            p2 = (t - at - 2.2) % L
            crash += size * np.exp(-p2 / 0.9) * np.minimum(p2 / 0.05, 1)
        out.append(rumble * (0.25 + 0.15 * wave) + surf * (0.05 + 0.35 * wave) + fizz * 0.25 * crash * rough)
    return np.stack(out)


def _place_st(buf, x, at_s, pan=0.0, gain=1.0):
    gl = np.cos((pan + 1) * np.pi / 4) * np.sqrt(2) * gain
    gr = np.sin((pan + 1) * np.pi / 4) * np.sqrt(2) * gain
    place(buf[0], x * gl, at_s * SR, loop=True)
    place(buf[1], x * gr, at_s * SR, loop=True)


def gull_call(seed, f0):
    r = np.random.default_rng(seed)
    out = []
    for k in range(r.integers(2, 4)):
        out.append(S.gull(0.4 + 0.15 * r.random(), f0 * (1 + 0.08 * r.standard_normal())))
        out.append(np.zeros(int(r.uniform(0.05, 0.2) * SR)))
    return np.concatenate(out)


def chirp(seed):
    """A small bird: a few fast whistles."""
    r = np.random.default_rng(seed)
    parts = []
    base = r.uniform(3000, 4800)
    for k in range(r.integers(3, 7)):
        d = r.uniform(0.04, 0.1)
        f = base * (1 + r.uniform(-0.15, 0.25) * np.linspace(1, -1, int(d * SR)) ** r.choice([1, 2]))
        parts.append(sin_(f, int(d * SR)) * np.sin(np.pi * np.linspace(0, 1, int(d * SR))) ** 2)
        parts.append(np.zeros(int(r.uniform(0.02, 0.08) * SR)))
    return np.concatenate(parts) * 0.12


def finish_loop(x, rms_db):
    n = x.shape[1]
    x = np.stack([hp(np.tile(ch, 2), 25)[n:] for ch in x])
    return master(x, rms_db, -3.0)


def amb_menorca(L=45.0):
    ev = [(0.8, 1.0), (8.3, 0.8), (15.4, 1.0), (22.9, 0.7), (30.1, 0.9), (37.6, 0.75)]
    x = waves(L, ev, 10)
    for at, f0, pan in ((4.1, 1550, -0.4), (11.9, 1450, 0.5), (19.6, 1700, -0.2), (26.4, 1600, 0.3), (33.0, 1500, -0.5), (41.0, 1650, 0.2)):
        _place_st(x, gull_call(int(at * 10), f0), at, pan, 0.12)
    return finish_loop(x, -24.0)


def amb_masnou(L=45.0):
    ev = [(k * 5.6 + 0.3 * np.sin(k), 0.45 + 0.1 * np.cos(k * 2)) for k in range(8)]
    x = waves(L, ev, 20, rough=0.6)
    n = x.shape[1]
    town = np.stack([circular_noise(n, lambda f: (f > 60) * (f < 500) / f ** 0.5, 31 + c) for c in range(2)]) * 0.12
    x += town
    for at, pan in ((6.0, -0.6), (29.0, 0.6)):          # a car passing far away
        d = 4.0; tt_ = t_(d)
        car = bp(noise(d), 200, 1200) * np.sin(np.pi * tt_ / d) ** 2 * 0.08
        _place_st(x, car, at, pan, 1.0)
    for at, f0, pan in ((13.0, 1600, 0.4), (36.0, 1500, -0.3)):
        _place_st(x, gull_call(int(at * 7), f0), at, pan, 0.06)
    return finish_loop(x, -26.0)


def amb_barceloneta(L=45.0):
    ev = [(k * 6.4 + 0.5, 0.6 + 0.15 * np.sin(k * 1.7)) for k in range(7)]
    x = waves(L, ev, 40, rough=0.8)
    n = x.shape[1]
    t = np.arange(n) / SR
    hum = np.stack([circular_noise(n, lambda f: (f > 40) * (f < 400) / f ** 0.3, 50 + c) for c in range(2)])
    hum *= 0.28 * (1 + 0.15 * np.sin(2 * np.pi * t / (L / 3)))
    x += hum
    for at, pan, f0 in ((9.0, -0.7, 140), (31.0, 0.6, 165)):   # a scooter somewhere in the city
        d = 3.5; tt_ = t_(d)
        f = f0 * (1.15 - 0.3 * tt_ / d)
        sc = lp(saw(f, len(tt_)) * 0.5 + sq(f * 2, len(tt_), 0.3) * 0.2, 1500) * np.sin(np.pi * tt_ / d) ** 2 * 0.05
        _place_st(x, sc, at, pan, 1.0)
    return finish_loop(x, -25.0)


def amb_melbourne(L=45.0):
    ev = [(k * 7.5 + 1.0, 1.0 + 0.15 * np.sin(k * 2.3)) for k in range(6)]
    x = waves(L, ev, 60, rough=1.2, size_scale=1.1)
    n = x.shape[1]
    t = np.arange(n) / SR
    gust = 0.5 + 0.5 * np.sin(2 * np.pi * t / (L / 2)) * np.sin(2 * np.pi * t / (L / 5) + 1)
    wind = np.stack([circular_noise(n, lambda f: (f > 100) * (f < 1500) / f ** 0.8, 70 + c) for c in range(2)])
    x += wind * (0.15 + 0.25 * gust)
    for at, f0, pan in ((5.0, 1500, -0.3), (24.0, 1700, 0.4)):
        _place_st(x, gull_call(int(at * 13), f0), at, pan, 0.09)
    return finish_loop(x, -24.0)


def amb_puiggros(L=45.0):
    n = int(L * SR); t = np.arange(n) / SR
    breeze_env = 0.55 + 0.45 * np.sin(2 * np.pi * t / (L / 3)) * np.sin(2 * np.pi * t / L + 0.5)
    breeze = np.stack([circular_noise(n, lambda f: (f > 80) * (f < 2500) / f ** 0.9, 80 + c) for c in range(2)]) * breeze_env * 0.4
    # cicadas: band noise chopped fast, swelling in phrases
    cic = np.zeros((2, n))
    for c, (fc, rate, ph0) in enumerate(((5200, 42, 0.0), (6100, 47, 1.3))):
        band = circular_noise(n, lambda f: np.exp(-((f - fc) / 900) ** 2), 90 + c)
        chop = (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * rate * t))) ** 1
        swell = np.clip(np.sin(2 * np.pi * t / (L / 4) + ph0), 0, 1) ** 0.7
        cic[c] = band * chop * swell * 0.22
    x = breeze + cic
    for k, at in enumerate((2.0, 7.5, 13.0, 18.2, 24.0, 29.5, 35.0, 40.5)):
        _place_st(x, chirp(k * 3 + 5), at, ((k * 0.37) % 1.4) - 0.7, 1.0)
    return finish_loop(x, -27.0)


def tractor(L=6.0):
    """Old diesel tractor at a steady pace: firing pulses, clatter, exhaust."""
    n = int(L * SR); t = np.arange(n) / SR
    rate = 27.0
    pulses = int(rate * L)
    x = np.zeros(n)
    k = int(0.04 * SR)
    r = np.random.default_rng(7)
    for i in range(pulses):
        at = i / rate * SR
        g = 0.8 + 0.3 * r.random() + (0.25 if i % 4 == 0 else 0)
        burst = lp(r.standard_normal(k), 400) * np.exp(-np.arange(k) / SR / 0.012) * g
        place(x, burst, at, loop=True)
        place(x, sin_(55, k) * np.exp(-np.arange(k) / SR / 0.015) * g * 0.6, at, loop=True)
    clatter = hp(circular_noise(n, lambda f: (f > 1500) * (f < 5000) * 1.0, 8), 1500) * (0.5 + 0.5 * np.sin(2 * np.pi * rate * t)) ** 3 * 0.25
    x = softclip(lp(x, 1200) * 2.5, 1.5) + clatter
    st = np.stack([x, np.roll(x, int(0.0007 * SR))])
    return finish_loop(st, -18.0)


def train(L=4.0):
    """Coast train rolling past: wheel clacks over rail joints, electric hum, rumble."""
    n = int(L * SR); t = np.arange(n) / SR
    x = np.zeros(n)
    clack = lambda g: (bp(noise(0.08), 400, 3000) * expdecay(0.08, 0.012) + S.thump(160, 90, 0.08, 0.015) * 0.6) * g
    for i in range(8):
        base = i * L / 8
        place(x, clack(1.0), base * SR, loop=True)
        place(x, clack(0.8), (base + 0.12) * SR, loop=True)
    rumble = circular_noise(n, lambda f: (f < 400) / f ** 0.6, 9) * 0.5
    hum = (np.sin(2 * np.pi * 150 * t) + 0.4 * np.sin(2 * np.pi * 300 * t)) * 0.06
    squeal = circular_noise(n, lambda f: np.exp(-((f - 3200) / 200) ** 2), 10) * 0.05
    x = x + rumble + hum + squeal
    st = np.stack([x, np.roll(x, int(0.0009 * SR))])
    return finish_loop(st, -17.0)


def cable_car(L=4.0):
    """Cable car cabin: motor hum, a pulley creak every two seconds, rattle."""
    n = int(L * SR); t = np.arange(n) / SR
    hum = (np.sin(2 * np.pi * 98 * t) + 0.5 * np.sin(2 * np.pi * 196 * t)) * 0.12
    rattle = circular_noise(n, lambda f: (f > 800) * (f < 4000) * 1.0, 11) * 0.06 * (1 + 0.5 * np.sin(2 * np.pi * 6 * t))
    x = hum + rattle
    for at in (0.3, 2.3):
        d = 0.5; tt_ = t_(d)
        f = 700 + 250 * np.sin(np.pi * tt_ / d)
        creak = sq(f * (1 + 0.02 * np.sin(2 * np.pi * 37 * tt_)), len(tt_), 0.2) * np.sin(np.pi * tt_ / d) ** 2
        place(x, bp(creak, 500, 3000) * 0.15, at * SR, loop=True)
    st = np.stack([x, np.roll(x, int(0.0006 * SR))])
    return finish_loop(st, -22.0)
