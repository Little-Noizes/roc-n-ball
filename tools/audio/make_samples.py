#!/usr/bin/env python3
"""Sample pack for Castro (24 Dec 2026): effects, a jingle, the Menorca waves and a ska loop for
El Masnou, all synthesised (see synth.py). Usage: python3 tools/audio/make_samples.py OUTDIR"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from synth import *

OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/aud'
os.makedirs(OUT, exist_ok=True)


# ---------------------------------------------------------------- effects
def menu_move():
    d = 0.08
    return pulse(1320, d, 0.25) * env(d, 0.001, 0.03, 0, 0.02) * 0.5


def menu_select():
    a = pulse(880, 0.07, 0.25) * env(0.07, 0.001, 0.05, 0.3, 0.02)
    b = pulse(1320, 0.18, 0.25) * env(0.18, 0.001, 0.08, 0.2, 0.08)
    return mix(a * 0.5, np.concatenate([np.zeros(int(0.06 * SR)), b * 0.5]))


def press_start():
    # coin-in: two quick notes, then a short upward sweep
    a = pulse(note_hz('B5'), 0.08, 0.5) * env(0.08, 0.001, 0.2, 0.6, 0.01)
    b = pulse(note_hz('E6'), 0.45, 0.5) * env(0.45, 0.001, 0.15, 0.3, 0.3)
    s = pulse(np.linspace(note_hz('E6'), note_hz('E7'), int(0.12 * SR)), 0.12, 0.25) * np.linspace(0.4, 0, int(0.12 * SR))
    x = mix(a, np.concatenate([np.zeros(int(0.08 * SR)), b]), np.concatenate([np.zeros(int(0.42 * SR)), s]))
    return lp(x, 9000) * 0.45


def thump(f0, f1, dur, tau):
    f = np.geomspace(f0, f1, int(round(dur * SR)))
    return sine(f, dur) * expdecay(dur, tau)


def bump():
    body = thump(190, 80, 0.25, 0.06)
    slap = lp(noise(0.25), 1800) * expdecay(0.25, 0.012)
    return softclip(body * 0.9 + slap * 0.6) * 0.8


def set_tap():
    body = thump(520, 300, 0.15, 0.025)
    click = hp(noise(0.15), 2500) * expdecay(0.15, 0.004)
    return (body * 0.7 + click * 0.5) * 0.8


def spike():
    crack = hp(noise(0.5), 900) * expdecay(0.5, 0.018)
    body = thump(160, 55, 0.5, 0.09)
    hit = lp(noise(0.5), 3500) * expdecay(0.5, 0.006)
    x = softclip(crack * 1.0 + body * 1.1 + hit * 0.8, 1.6)
    return reverb(x, 0.3, 0.15)[:int(0.7 * SR)] * 0.9


def ball_sand():
    thud = thump(130, 60, 0.45, 0.05) * 0.8
    spray = bp(noise(0.45), 2500, 9000) * (np.minimum(t_(0.45) / 0.01, 1) * expdecay(0.45, 0.09)) * 0.35
    return (thud + spray) * 0.9


def ball_net():
    d = 0.55
    rattle = bp(noise(d), 400, 3000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 38 * t_(d)))) * expdecay(d, 0.12)
    twang = sine(np.geomspace(240, 200, int(d * SR)), d) * expdecay(d, 0.15) * 0.4
    hit = thump(200, 110, d, 0.03) * 0.6
    return (rattle * 0.6 + twang + hit) * 0.8


def whistle():
    # pea whistle: a bright tone with a fast trill from the pea
    d = 0.75
    t = t_(d)
    trill = 0.5 + 0.5 * np.sin(2 * np.pi * 32 * t)
    f = 2900 + 120 * np.sin(2 * np.pi * 32 * t)
    tone = sine(f, d) * (0.6 + 0.4 * trill) + 0.15 * sine(2 * f, d)
    breath = bp(noise(d), 2500, 6000) * 0.12
    e = env(d, 0.02, 1, 1, 0.08)
    return (tone + breath) * e * 0.5


def point_won():
    notes = ['C6', 'E6', 'G6', 'C7']
    parts = []
    for i, n in enumerate(notes):
        dur = 0.5 if i == 3 else 0.09
        x = pulse(note_hz(n), dur, 0.25) * env(dur, 0.002, 0.15, 0.25, 0.2 if i == 3 else 0.02)
        parts.append(np.concatenate([np.zeros(int(i * 0.07 * SR)), x]))
    return lp(mix(*parts), 8000) * 0.4


def high_five():
    # two hands meeting: a sharp double clap with a little room
    d = 0.35
    c = np.zeros(int(d * SR))
    for at, g in ((0.0, 1.0), (0.008, 0.7), (0.017, 0.45)):
        burst = bp(noise(0.12), 800, 5000) * expdecay(0.12, 0.012) * g
        place(c, burst, at * SR)
    return reverb(c, 0.25, 0.2)[:int(0.5 * SR)] * 0.9


# ---------------------------------------------------------------- jingle: match won
def jingle_win():
    bpm = 150; e8 = 60 / bpm / 2; tr = 60 / bpm / 3
    total = 4.2
    lead = np.zeros(int(total * SR)); bass = np.zeros_like(lead); pad = np.zeros_like(lead); drums = np.zeros_like(lead)
    seq = [('G4', 0, tr), ('C5', tr, tr), ('E5', 2 * tr, tr), ('G5', 3 * tr, 2 * e8), ('E5', 3 * tr + 2 * e8, e8),
           ('G5', 3 * tr + 3 * e8, 2 * e8), ('A5', 3 * tr + 5 * e8, e8), ('B5', 3 * tr + 6 * e8, e8), ('C6', 3 * tr + 7 * e8, 2.0)]
    for n, at, d in seq:
        v = pulse(note_hz(n) * (1 + 0.004 * np.sin(2 * np.pi * 6 * t_(d))), d, 0.125) * env(d, 0.003, 0.3, 0.7, min(0.05, d / 3) if d < 1 else 0.8)
        place(lead, v * 0.32, at * SR)
    start = 3 * tr + 7 * e8
    for n, at, d in (('C3', 0, 3 * tr), ('G2', 3 * tr, 4 * e8), ('C3', 3 * tr + 4 * e8, 3 * e8), ('C2', start, 2.0)):
        place(bass, tri(note_hz(n), d) * env(d, 0.005, 0.3, 0.8, 0.3) * 0.45, at * SR)
    for n in ('E5', 'G5', 'C5'):
        d = 2.0
        place(pad, pulse(note_hz(n), d, 0.25) * env(d, 0.01, 0.5, 0.5, 0.8) * 0.1, start * SR)
    # snare roll into a crash
    k = 0.0
    while k < start - 0.01:
        sn = hp(noise(0.06), 1500) * expdecay(0.06, 0.02) * (0.15 + 0.25 * k / start)
        place(drums, sn, k * SR); k += 1 / 24
    crash = hp(noise(1.6), 3000) * expdecay(1.6, 0.45) * 0.35
    kick = thump(120, 45, 0.4, 0.08) * 0.8
    place(drums, crash, start * SR); place(drums, kick, start * SR)
    x = lead + bass + lp(pad, 6000) + drums
    return reverb(softclip(x * 1.1), 0.3, 0.15)[:int(total * SR)]


# ---------------------------------------------------------------- Menorca: waves and seagulls (seamless loop)
def circular_noise(n, shape):
    """Noise whose spectrum follows shape(freq); built in the frequency domain, so it loops seamlessly."""
    f = np.fft.rfftfreq(n, 1 / SR)
    spec = (rng.normal(size=len(f)) + 1j * rng.normal(size=len(f))) * shape(np.maximum(f, 1.0))
    x = np.fft.irfft(spec, n)
    return x / np.max(np.abs(x))


def gull(dur=0.55, f0=1500):
    t = t_(dur)
    f = f0 * (1.25 - 0.45 * (t / dur)) * (1 + 0.03 * np.sin(2 * np.pi * 9 * t))
    tone = pulse(f, dur, 0.3) * 0.5 + sine(f, dur) * 0.5 + 0.3 * sine(2 * f, dur)
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.6
    return bp(tone, 800, 5000) * e * 0.035


def amb_menorca(L=30.0):
    n = int(L * SR)
    t = np.arange(n) / SR
    rumble = circular_noise(n, lambda f: 1 / f ** 0.9 * (f < 700))
    surf = circular_noise(n, lambda f: ((f > 300) & (f < 6000)) / f ** 0.4)
    fizz = circular_noise(n, lambda f: (f > 2500) / f ** 0.2)
    # four waves in 30 s: each builds, breaks and washes out; periodic in L so the loop is seamless
    wave = np.zeros(n)
    for at, size in ((0.8, 1.0), (8.3, 0.8), (15.4, 1.0), (22.9, 0.7)):
        ph = ((t - at) % L)
        build = np.clip(ph / 2.2, 0, 1) ** 2 * (ph < 2.2)
        wash = np.exp(-(ph - 2.2) / 1.6) * (ph >= 2.2)
        wave += size * (build + wash)
    crash = np.zeros(n)
    for at, size in ((0.8, 1.0), (8.3, 0.8), (15.4, 1.0), (22.9, 0.7)):
        ph = ((t - at - 2.2) % L)
        crash += size * np.exp(-ph / 0.9) * np.minimum(ph / 0.05, 1)
    x = rumble * (0.25 + 0.15 * wave) + surf * (0.05 + 0.35 * wave) + fizz * 0.25 * crash
    buf = np.zeros(n)
    for at, f0 in ((4.1, 1550), (4.7, 1650), (11.9, 1450), (19.6, 1700), (20.3, 1500), (26.4, 1600)):
        place(buf, gull(0.5 + 0.1 * rng.random(), f0), at * SR, loop=True)
    x = x + buf
    x = hp(np.tile(x, 2), 25)[n:]
    return normalise(x, -3.0)


# ---------------------------------------------------------------- El Masnou: ska loop
CHORDS = {'G': ['G3', 'B3', 'D4'], 'C': ['C4', 'E4', 'G4'], 'D': ['D4', 'F#4', 'A4'], 'Em': ['E4', 'G4', 'B4']}
BASS = {'G': ['G2', 'B2', 'D3', 'E3'], 'C': ['C3', 'E3', 'G3', 'A3'], 'D': ['D3', 'F#3', 'A3', 'B3'], 'Em': ['E2', 'G2', 'B2', 'D3']}
PROG = ['G', 'G', 'C', 'C', 'D', 'D', 'C', 'D', 'Em', 'Em', 'C', 'C', 'G', 'G', 'D', 'D']
# melody: 8 eighth notes per bar; '.' holds the note, '-' is a rest
MEL = [
    'D5 . G5 . B5 A5 G5 -', 'D5 . . . E5 D5 B4 -', 'E5 . G5 . C6 B5 A5 -', 'G5 . . . E5 - - -',
    'F#5 . A5 . D6 C6 A5 -', 'F#5 . . . D5 - E5 F#5', 'G5 . E5 . C5 - E5 -', 'D5 . . . F#5 . A5 -',
    'B5 . . A5 G5 . E5 -', 'G5 . . . B5 . . -', 'C6 . . B5 A5 . G5 -', 'E5 . . . . . - -',
    'D5 . G5 . B5 . D6 -', 'B5 . . A5 G5 . . -', 'A5 . F#5 . D5 . F#5 -', 'A5 . . . D5 E5 F#5 -',
]


def ska_loop(bpm=150):
    beat = 60 / bpm; e8 = beat / 2; bar = 4 * beat
    L = bar * len(PROG); n = int(round(L * SR))
    lead, skank, bass, drums = (np.zeros(n) for _ in range(4))
    for b, ch in enumerate(PROG):
        t0 = b * bar
        # skank: short chord stabs on every off-beat
        for k in range(4):
            at = t0 + k * beat + e8
            stab = sum(pulse(note_hz(nm), 0.11, 0.25) for nm in CHORDS[ch]) / 3
            place(skank, lp(stab, 4500) * env(0.11, 0.002, 0.04, 0.3, 0.03) * 0.30, at * SR, loop=True)
        # walking bass on the beats
        for k, nm in enumerate(BASS[ch]):
            d = beat * 0.9
            place(bass, tri(note_hz(nm), d) * env(d, 0.004, 0.2, 0.6, 0.05) * 0.55, (t0 + k * beat) * SR, loop=True)
        # drums: kick on 1 and 3, snare on 2 and 4 (with a one-drop flavour), hats on the off-beats
        for k in range(4):
            at = (t0 + k * beat) * SR
            if k in (0, 2):
                place(drums, thump(110, 45, 0.25, 0.06) * 0.8, at, loop=True)
            else:
                sn = (hp(noise(0.18), 1200) * expdecay(0.18, 0.05) * 0.35 + thump(240, 180, 0.18, 0.04) * 0.3)
                place(drums, sn, at, loop=True)
            hat = hp(noise(0.05), 7000) * expdecay(0.05, 0.012) * 0.18
            place(drums, hat, (t0 + k * beat + e8) * SR, loop=True)
        if b % 4 == 3:   # small fill every four bars
            for k in range(4):
                place(drums, hp(noise(0.08), 1500) * expdecay(0.08, 0.03) * 0.22, (t0 + 3 * beat + k * e8 / 2) * SR, loop=True)
    # lead melody
    for b, line in enumerate(MEL):
        toks = line.split()
        k = 0
        while k < 8:
            tok = toks[k]
            if tok in '.-':
                k += 1; continue
            j = k + 1
            while j < 8 and toks[j] == '.':
                j += 1
            d = (j - k) * e8 * 0.95
            f = note_hz(tok) * (1 + 0.005 * np.sin(2 * np.pi * 5.5 * t_(d)) * np.clip(t_(d) / 0.15, 0, 1))
            v = pulse(f, d, 0.125) * env(d, 0.004, 0.25, 0.6, 0.04)
            place(lead, v * 0.24, (b * bar + k * e8) * SR, loop=True)
            k = j
    x = lp(lead, 7000) + skank + lp(bass, 3000) + drums
    # echo on the lead and skank (dub-ish, wraps round so the loop stays seamless)
    echo = np.roll(lead * 0.25 + skank * 0.2, int(3 * e8 * SR))
    x = softclip(x + lp(echo, 3500), 1.3)
    x = hp(np.tile(x, 2), 25)[n:]          # DC removed; filtered over two laps so the seam stays clean
    return normalise(x, -1.0), L


if __name__ == '__main__':
    items = [('sfx_menu_move', menu_move()), ('sfx_menu_select', menu_select()), ('sfx_press_start', press_start()),
             ('sfx_bump', bump()), ('sfx_set', set_tap()), ('sfx_spike', spike()), ('sfx_ball_sand', ball_sand()),
             ('sfx_ball_net', ball_net()), ('sfx_whistle', whistle()), ('sfx_point_won', point_won()), ('sfx_high_five', high_five())]
    for name, x in items:
        write(f'{OUT}/{name}.wav', level(x, -18.0 if name.startswith('sfx_menu') else -15.0))
    write(f'{OUT}/jingle_match_win.wav', level(jingle_win(), -14.0, -1.0, 0.05), stereo=True)
    write(f'{OUT}/amb_menorca.wav', amb_menorca(), stereo=True)
    ska, L = ska_loop()
    write(f'{OUT}/music_masnou_sample.wav', ska, stereo=True)
    print('loop length', round(L, 2), 's')
