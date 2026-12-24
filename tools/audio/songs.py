"""ROC N' BALL music: eight original tracks, composed for the game (24 Dec 2026).

Each function returns a stereo array (2, n). Stage tracks and the title loop seamlessly; the intro is
exactly 14.0 s; the champions track has a 4-bar fanfare and then loops (loop start returned too).
"""
import numpy as np
from synth import SR
from music import (Song, chip, gralla, brass, tri_bass, synth_bass, pluck, dist_chord, rock_lead, piano,
                   pad, bell, chord, root_of, harmonise, master, pump, midi, mname, drum, bus_filter)
from synth import lp

G_MAJ = ['G', 'A', 'B', 'C', 'D', 'E', 'F#']
D_MIX = ['D', 'E', 'F#', 'G', 'A', 'B', 'C']
A_MIN = ['A', 'B', 'C', 'D', 'E', 'F', 'G']
E_MIN = ['E', 'F#', 'G', 'A', 'B', 'C', 'D']
C_MAJ = ['C', 'D', 'E', 'F', 'G', 'A', 'B']


def arp16(song, bus, bar, sym, low=50, pattern=(0, 2, 1, 2, 3, 2, 1, 2), gain=1.0, pan=-0.35, beats=4, inst=None):
    """Guitar-style arpeggio in sixteenths over one bar."""
    c = chord(sym, low)
    tones = c[:3] + [c[0] + 12]
    step = song.spb / 4
    for k in range(beats * 4):
        m = tones[pattern[k % len(pattern)] % len(tones)]
        x = (inst or (lambda m, d: pluck(m, d, 0.997, 0.55)))(m, round(step * 1.9, 4))
        song.put(bus, x, song.at(bar) + k * step, pan, gain)


def stabs(song, bus, bar, sym, pattern, inst, low=60, gain=1.0, pan=0.0, length=0.6):
    """Chord stabs on a 16-step pattern."""
    step = song.spb / 4
    for k, c in enumerate(pattern):
        if c == '.':
            continue
        g = gain * (0.55 if c == 'o' else 1.0)
        for i, m in enumerate(chord(sym, low)):
            song.put(bus, inst(m, round(step * length * 2, 4)), song.at(bar) + k * step, pan + 0.1 * (i - 1), g / 2.2)


def bassline(song, bus, bar, sym, pattern, inst, octave=2, gain=1.0):
    """pattern: list of (16th step, interval above root, length in 16ths)."""
    r = root_of(sym, octave)
    step = song.spb / 4
    for k, iv, ln in pattern:
        song.put(bus, inst(r + iv, round(step * ln * 0.9, 4)), song.at(bar) + k * step, 0.0, gain)


# =================================================================== TITLE
TITLE_A = ['A4 . D5 . F#5 . A5 .', 'G5 . . E5 . . C5 .', 'D5 . B4 . D5 . G5 .', 'F#5 . . . E5 . D5 .',
           'A4 . D5 . F#5 . A5 B5', 'C6 . . B5 . . G5 .', 'B5 . A5 . G5 . E5 .', 'A5 . . . - E5 F#5 G5']
TITLE_A2_END = 'A5 . . . . . F#5 G5'
TITLE_B = ['F#5 . . . E5 . D5 .', 'B4 . . D5 . . G5 .', 'F#5 . . . A5 . . .', 'E5 . . . C#5 . E5 .',
           'D5 . . . F#5 . B5 .', 'B5 . . A5 G5 . F#5 .', 'G5 . . . E5 . G5 .', 'A5 . . . C#6 . E6 .']
TITLE_C = ['B5 . . . G5 . D5 .', 'C#6 . . . A5 . E5 .', 'D6 . . . A5 . F#5 .', 'B5 . A5 . F#5 . D5 .',
           'G5 . B5 . D6 . B5 .', 'A5 . C#6 . E6 . C#6 .', 'D6 . . . . . . .', '- - - - A4 . D5 E5']
TITLE_D_LATE = ['F#5 . E5 . D5 . A4 .', 'G5 . E5 . C5 . G4 .', 'D5 . G5 . B5 . D6 .', 'C#6 . . . E5 F#5 G5 -']
TCH = {'A': 'D C G D D C G A'.split(), 'B': 'Bm G D A Bm G Em A'.split(), 'C': 'G A D Bm G A D D'.split(),
       'D': 'D C G A D C G A'.split()}


def title():
    s = Song(128, 40)
    order = [('A', 0), ('A', 8), ('B', 16), ('C', 24), ('D', 32)]
    for sec, b0 in order:
        chs = TCH[sec]
        for i, c in enumerate(chs):
            bar = b0 + i
            arp16(s, 'gtr', bar, c, low=50, gain=0.55 if sec != 'D' else 0.8)
            bassline(s, 'bass', bar, c, [(0, 0, 2), (2, 12, 2), (4, 0, 2), (6, 12, 2), (8, 0, 2), (10, 12, 2), (12, 7, 2), (14, 12, 2)],
                     tri_bass, octave=2, gain=0.5)
            if sec in 'ABC':
                stabs(s, 'comp', bar, c, '......x.......x.', lambda m, d: chip(m, d, 0.5, False, 0.002, 0.05, 0.3, 0.03), low=62, gain=0.5)
            for m in chord(c, 57):
                s.put('pad', pad(m, round(s.spb * 4 * 0.98, 4)), s.at(bar), 0.0, 0.35 if sec == 'D' else 0.22)
        # drums
        full = 'x.....x.x.......'
        for i in range(8):
            bar = b0 + i
            if sec == 'D' and i < 4:
                s.drums('drm', bar, 'x.......x.......', 'kick', 0.8)
                s.drums('drm', bar, '..o...o...o...o.', 'shaker', 0.8)
                continue
            s.drums('drm', bar, full, 'kick')
            s.drums('drm', bar, '....x.......x...', 'snare', 0.85)
            s.drums('drm', bar, 'x.o.x.o.x.o.x.o.', 'hat', 0.8)
            s.drums('drm', bar, '..o...o...o...o.', 'tamb', 0.35)
        s.drums('drm', b0, 'x...............', 'crash', 0.8)
        s.drums('drm', b0 + 7, '........x.x.xoxx', 'tom_hi' if sec != 'D' else 'snare', 0.6)
    # melody
    s.lines('lead', 0, TITLE_A, chip, pan=0.1, gain=0.42, duty=0.25)
    s.lines('lead', 8, TITLE_A[:7] + [TITLE_A2_END], chip, pan=0.1, gain=0.42, duty=0.25)
    s.lines('harm', 8, [harmonise(b, D_MIX, -2) for b in TITLE_A[:7] + [TITLE_A2_END]], chip, pan=-0.25, gain=0.22, duty=0.125)
    s.lines('lead', 16, TITLE_B, chip, pan=0.1, gain=0.42, duty=0.5)
    s.lines('harm', 16, TITLE_B, chip, pan=-0.3, gain=0.18, duty=0.125, oct_=-1)
    s.lines('lead', 24, TITLE_C, bell, pan=0.15, gain=0.55)
    s.lines('harm', 24, TITLE_C, chip, pan=-0.15, gain=0.22, duty=0.25)
    s.lines('lead', 36, TITLE_D_LATE, chip, pan=0.1, gain=0.38, duty=0.25)
    return s.render({'lead': (0.18, 0.12), 'harm': (0.15, 0.0), 'gtr': (0.2, 0.0), 'pad': (0.3, 0.0), 'comp': (0.1, 0.0), 'drm': (0.06, 0.0)})


# =================================================================== INTRO (14.0 s, under the intro video)
def intro():
    s = Song(120, 7, loop=False)
    chs = 'D D C G Bm A A'.split()
    for bar, c in enumerate(chs):
        ramp = 0.25 + 0.75 * bar / 6
        arp16(s, 'gtr', bar, c, low=50, gain=0.6 * ramp)
        for m in chord(c, 57):
            s.put('pad', pad(m, round(s.spb * 4 * 0.98, 4)), s.at(bar), 0.0, 0.3 * ramp)
        if bar >= 2:
            s.put('bass', tri_bass(root_of(c, 2), s.spb * 3.6), s.at(bar), 0, 0.8 * ramp)
            s.drums('drm', bar, 'x...x...x...x...', 'kick', 0.8 * ramp)
            s.drums('drm', bar, '..o...o...o...o.', 'hat', 0.8)
    for bar in (4, 5):
        for k in range(8):
            s.put('drm', drum('snare'), s.at(bar, k * 0.5), 0, 0.25 + 0.35 * ((bar - 4) * 8 + k) / 16)
    for k in range(16):
        s.put('drm', drum('snare'), s.at(6, k * 0.25), 0, 0.5 + 0.5 * k / 16)
    s.drums('drm', 6, '........x.x.x.x.', 'tom_lo', 0.5)
    s.put('fx', drum('riser'), s.at(6), 0, 0.9)
    s.put('fx', drum('riser'), s.at(5), 0, 0.4)
    stabs(s, 'comp', 6, 'A7', 'x.....x...x.x.x.', lambda m, d: chip(m, d, 0.5, False, 0.002, 0.05, 0.5, 0.03), low=62, gain=0.6)
    s.lines('lead', 4, ['F#5 . . . D5 . B4 .', 'C#5 . . . E5 . A5 .', 'G5 . . . A5 . C#6 .'], chip, gain=0.3, duty=0.25)
    out = s.render({'gtr': (0.25, 0.0), 'pad': (0.35, 0.0), 'lead': (0.2, 0.15), 'drm': (0.05, 0.0)}, master_rms=-15.0)
    fade = int(0.03 * SR)
    out[:, -fade:] *= np.linspace(1, 0, fade)
    return out


# =================================================================== PUIGGRÒS: festa major (gralles and timbal)
PG_A = ['D5 . G5 . G5 A5 B5 .', 'A5 . F#5 . D5 . . .', 'B5 . G5 . B5 C6 D6 .', 'E6 . D6 . C6 . . .',
        'B5 . . A5 G5 . B5 .', 'A5 . . G5 F#5 . A5 .', 'G5 . B5 . A5 . F#5 .', 'G5 . . . G5 - - -']
PG_B = ['E5 . G5 . C6 . . .', 'B5 . . A5 G5 . . .', 'F#5 . A5 . D6 . C6 .', 'B5 . . . G5 . . .',
        'E6 . . D6 C6 . E6 .', 'D6 . . C6 B5 . D6 .', 'C6 . B5 . A5 . F#5 .', 'A5 . . . D5 . F#5 .']
PG_C = ['B5 . . . . . G5 .', 'C6 . . . . . E5 .', 'D6 . . . B5 . G5 .', 'A5 . . . . . . .',
        'B5 . . . E6 . . .', 'C6 . . . E6 . . .', 'D6 . B5 . G5 . B5 .', 'A5 . . . - - D5 .']
PCH = {'A': 'G D G C G D G G'.split(), 'B': 'C G D G C G D D'.split(), 'C': 'Em C G D Em C G D'.split()}


def puiggros():
    s = Song(120, 48)
    order = [('A', 0, 1), ('A', 8, 2), ('B', 16, 1), ('B', 24, 2), ('C', 32, 1), ('A', 40, 2)]
    mel = {'A': PG_A, 'B': PG_B, 'C': PG_C}
    for sec, b0, voices in order:
        for i, c in enumerate(PCH[sec]):
            bar = b0 + i
            # oom-pah: bass on 1 and 3 (root, fifth), chord on 2 and 4
            bassline(s, 'bass', bar, c, [(0, 0, 3), (8, 7, 3)], tri_bass, octave=2, gain=0.6)
            stabs(s, 'comp', bar, c, '....x.......x...', lambda m, d: chip(m, d, 0.5, False, 0.002, 0.04, 0.4, 0.03), low=60, gain=0.6)
            s.drums('drm', bar, 'x.......x.......', 'chipkick', 0.9)
            if sec == 'C':
                s.drums('drm', bar, 'x.oox.oox.oox.oo', 'timbal', 0.55)
            else:
                s.drums('drm', bar, 'x..o..x.x.o.x.oo', 'timbal', 0.6)
            s.drums('drm', bar, '..o...o...o...o.', 'hat', 0.5)
        s.drums('drm', b0 + 7, '........xoxoxxxx', 'timbal', 0.7)
        s.drums('drm', b0, 'x...............', 'crash', 0.6)
        s.lines('lead', b0, mel[sec], gralla, pan=0.2, gain=0.55)
        if voices == 2:
            s.lines('lead2', b0, [harmonise(b, G_MAJ, -2) for b in mel[sec]], gralla, pan=-0.25, gain=0.42)
        if sec == 'C':
            arpc = [(bar, c) for bar, c in zip(range(b0, b0 + 8), PCH['C'])]
            for bar, c in arpc:
                arp16(s, 'arp', bar, c, low=62, gain=0.25, pan=-0.4,
                      inst=lambda m, d: chip(m, d, 0.125, False, 0.002, 0.05, 0.2, 0.02))
    return s.render({'lead': (0.16, 0.0), 'lead2': (0.16, 0.0), 'comp': (0.08, 0.0), 'drm': (0.05, 0.0), 'arp': (0.2, 0.1)})


# =================================================================== EL MASNOU: ska
MS_A = ['D5 . G5 . B5 A5 G5 -', 'D5 . . . E5 D5 B4 -', 'E5 . G5 . C6 B5 A5 -', 'G5 . . . E5 - - -',
        'F#5 . A5 . D6 C6 A5 -', 'F#5 . . . D5 - E5 F#5', 'G5 . E5 . C5 - E5 -', 'D5 . . . F#5 . A5 -']
MS_B = ['B5 . . A5 G5 . E5 -', 'G5 . . . B5 . . -', 'C6 . . B5 A5 . G5 -', 'E5 . . . . . - -',
        'D5 . G5 . B5 . D6 -', 'B5 . . A5 G5 . . -', 'A5 . F#5 . D5 . F#5 -', 'A5 . . . D5 E5 F#5 -']
MS_R = ['G5 . - G5 - G5 A5 B5', 'C6 . - - - - - -', 'A5 . - A5 - A5 B5 C6', 'B5 . - - G5 . - -',
        'G5 . - G5 - G5 A5 B5', 'C6 . - E6 - D6 - C6', 'B5 . A5 . F#5 . D5 .', 'G5 . - - - - - -']
MS_BRK_END = ['- - - - - - - -', '- - - - - - D5 E5']
MCH = {'R': 'G C D C G C D G'.split(), 'A': 'G G C C D D C D'.split(), 'B': 'Em Em C C G G D D'.split(),
       'K': 'G C D C G C D D'.split()}
WALK = {'': [0, 4, 7, 9], 'm': [0, 3, 7, 10]}


def masnou():
    s = Song(150, 56)
    order = [('R', 0), ('A', 8), ('B', 16), ('R', 24), ('A', 32), ('B', 40), ('K', 48)]
    for idx, (sec, b0) in enumerate(order):
        for i, c in enumerate(MCH[sec]):
            bar = b0 + i
            kind = 'm' if c.endswith('m') else ''
            r = root_of(c, 2)
            for k, iv in enumerate(WALK[kind]):
                s.put('bass', tri_bass(r + iv, s.spb * 0.9), s.at(bar, k), 0, 0.55)
            stabs(s, 'skank', bar, c, '..x...x...x...x.', lambda m, d: chip(m, d, 0.25, False, 0.002, 0.04, 0.3, 0.03), low=60, gain=0.7, pan=0.25, length=0.4)
            stabs(s, 'skank', bar, c, '..x...x...x...x.', lambda m, d: pluck(m, d, 0.99, 0.8, 1.0), low=55, gain=0.6, pan=-0.3, length=0.35)
            if sec == 'K':
                s.drums('drm', bar, '........x.......', 'kick', 0.9)
                s.drums('drm', bar, '....x.......x...', 'rimshot', 0.6)
                s.drums('drm', bar, '..x...x...x...x.', 'hat', 0.7)
            else:
                s.drums('drm', bar, 'x.......x.......', 'kick', 1.0)
                s.drums('drm', bar, '....x.......x...', 'snare', 0.8)
                s.drums('drm', bar, '..x...x...x...x.', 'hat', 0.8)
                s.drums('drm', bar, 'o...o...o...o...', 'hat', 0.4)
        s.drums('drm', b0 + 7, '............xoxx', 'snare', 0.6)
        s.drums('drm', b0, 'x...............', 'crash', 0.55)
    # melodies
    s.lines('horn', 0, MS_R, brass, pan=0.15, gain=0.7)
    s.lines('horn', 0, [' '.join(mname(midi(t) - 12) if t not in '.-' else t for t in b.split()) for b in MS_R], brass, pan=-0.15, gain=0.32)
    s.lines('lead', 8, MS_A, chip, gain=0.6, duty=0.125)
    s.lines('lead', 16, MS_B, chip, gain=0.6, duty=0.125)
    s.lines('horn', 24, MS_R, brass, pan=0.15, gain=0.7)
    s.lines('horn', 24, [harmonise(b, G_MAJ, -2) for b in MS_R], brass, pan=-0.2, gain=0.35)
    s.lines('horn', 32, MS_A, brass, pan=0.1, gain=0.65)
    s.lines('lead', 32, MS_A, chip, gain=0.2, duty=0.125, oct_=1)
    s.lines('lead', 40, MS_B, chip, gain=0.6, duty=0.125)
    s.lines('horn', 40, [harmonise(b, G_MAJ, -2) for b in MS_B], brass, pan=-0.2, gain=0.32)
    s.lines('lead', 54, MS_BRK_END, chip, gain=0.6, duty=0.125)
    return s.render({'lead': (0.12, 0.2), 'horn': (0.18, 0.05), 'skank': (0.1, 0.25), 'drm': (0.05, 0.05)})


# =================================================================== MENORCA: Balearic house
MN_HOOK = ['E5 . A5 . C6 . B5 A5', 'G5 . . . E5 . . .', 'F5 . A5 . C6 . E6 .', 'D6 . . . C6 . A5 .',
           'G5 . C6 . E6 . D6 C6', 'B5 . . . G5 . . .', 'D6 . . B5 . . G5 .', 'A5 . . . . . - -']
MN_CH = 'Am7 Am7 Fmaj7 Fmaj7 Cmaj7 Cmaj7 G6 G6'.split()


def menorca():
    s = Song(124, 48)
    for sec in range(6):
        b0 = sec * 8
        for i, c in enumerate(MN_CH):
            bar = b0 + i
            base = c.rstrip('7').replace('maj', '').replace('6', '').replace('m', 'm')
            base = {'Am': 'Am', 'F': 'F', 'C': 'C', 'G': 'G'}.get(base, base)
            for m in chord(c, 57):
                s.put('pad', pad(m, round(s.spb * 4 * 0.98, 4), 1400 if sec != 3 else 900), s.at(bar), 0.0, 0.3)
            if sec != 3:
                s.drums('kick', bar, 'x...x...x...x...', 'kick4', 0.65)
                s.drums('drm', bar, '..x...x...x...x.', 'ohat', 0.55)
                s.drums('drm', bar, 'oooooooooooooooo', 'hat', 0.5)
                if sec > 0:
                    s.drums('drm', bar, '....x.......x...', 'clap', 0.7)
                r = root_of(base, 2)
                for k in range(4):
                    s.put('bass', synth_bass(r, s.spb * 0.4, 700), s.at(bar, k + 0.5), 0, 0.9)
                    if k % 2 == 1:
                        s.put('bass', synth_bass(r + 12, s.spb * 0.2, 900), s.at(bar, k + 0.75), 0, 0.4)
            if sec in (1, 2, 3, 4, 5):
                stabs(s, 'piano', bar, c, 'x..x..x...x..x..' if sec != 3 else 'x.......x.......', piano, low=57, gain=1.0 if sec != 5 else 0.7, length=0.9)
            if sec == 5:
                arp16(s, 'arp', bar, base, low=69, gain=0.3, pan=0.35, pattern=(0, 1, 2, 3, 2, 1, 2, 3), inst=lambda m, d: bell(m, d))
        if sec == 3:
            s.drums('drm', b0 + 6, 'x.x.x.x.x.x.x.x.', 'snare', 0.35)
            s.drums('drm', b0 + 7, 'xxxxxxxxxxxxxxxx', 'snare', 0.5)
            s.put('fx', drum('riser'), s.at(b0 + 7, 0) - 0.06, 0, 0.6)
        s.drums('drm', b0, 'x...............', 'crash', 0.5 if sec != 3 else 0.3)
    for sec, gain in ((2, 0.5), (3, 0.38), (4, 0.5)):
        s.lines('lead', sec * 8, MN_HOOK, lambda m, d: pluck(m, d, 0.998, 0.75), pan=0.1, gain=gain * 2.2)
        s.lines('lead', sec * 8, MN_HOOK, chip, pan=-0.1, gain=gain * 0.35, duty=0.5, oct_=1)
    s.lines('harm', 32, [harmonise(b, A_MIN, -2) for b in MN_HOOK], lambda m, d: pluck(m, d, 0.998, 0.6), pan=-0.3, gain=1.0)
    pump(s, 'pad', 0.55); pump(s, 'bass', 0.35); pump(s, 'piano', 0.25)
    return s.render({'lead': (0.2, 0.3), 'harm': (0.2, 0.2), 'pad': (0.25, 0.0), 'piano': (0.2, 0.1), 'arp': (0.25, 0.2), 'drm': (0.04, 0.0)})


# =================================================================== BARCELONETA: rumba catalana
GTR = {'Am': ['A2', 'E3', 'A3', 'C4', 'E4'], 'G': ['G2', 'B2', 'D3', 'G3', 'B3', 'G4'], 'F': ['F2', 'C3', 'F3', 'A3', 'C4', 'F4'],
       'E': ['E2', 'B2', 'E3', 'G#3', 'B3', 'E4'], 'Dm': ['D3', 'A3', 'D4', 'F4'], 'C': ['C3', 'E3', 'G3', 'C4', 'E4'],
       'E7': ['E2', 'B2', 'D3', 'G#3', 'B3', 'E4']}
RB_A = ['E5 . . E5 A5 . C6 .', 'B5 . A5 . G5 . . .', 'A5 . . G5 F5 . A5 .', 'G#5 . . . . . - -',
        'E5 . . E5 A5 . C6 .', 'D6 . C6 . B5 . . .', 'C6 . B5 . A5 . G#5 .', 'A5 . . . - - - -']
RB_A_END1 = 'E5 . . . - - - -'
RB_B = ['F5 . . F5 F5 . A5 .', 'E5 . . . C5 . E5 .', 'G#5 . . F5 E5 . D5 .', 'C5 . . . A4 . . .',
        'D5 . F5 . A5 . D6 .', 'C6 . . B5 A5 . . .', 'B5 . . A5 G#5 . F5 .', 'E5 . . . . . - -']
RB_C = ['A5 . A5 . A5 . C6 .', 'B5 . . . G5 . . .', 'C6 . C6 . C6 . E6 .', 'D6 . C6 . A5 . . .',
        'A5 . A5 . A5 . C6 .', 'B5 . . . D6 . B5 .', 'G#5 . . . B5 . . .', 'E5 . . . - - - -']
RCH = {'A': 'Am G F E Am G F E'.split(), 'B': 'Dm Am E Am Dm Am E E'.split(), 'C': 'F G C Am F G E E'.split()}


def strum(s, bus, time_s, sym, kind, gain):
    notes = [midi(n) for n in GTR[sym]]
    if kind == 'D':
        order, gap, g, mute = notes, 0.009, 1.0, 0.0
    elif kind == 'U':
        order, gap, g, mute = notes[::-1][:4], 0.006, 0.55, 0.0
    else:   # golpe: muted chord and a knock on the top
        order, gap, g, mute = notes, 0.003, 0.6, 1.0
    for i, m in enumerate(order):
        x = pluck(m, 0.11 if mute else 0.32, 0.996, 0.65, mute, i)
        s.put(bus, x, time_s + i * gap, -0.25 + 0.1 * i / len(order), gain * g / 3)
    if kind == 'G':
        s.put('perc', drum('palma_soft'), time_s, -0.2, gain * 0.8)


def barceloneta():
    s = Song(124, 48)
    order = [('A', 0, 1), ('A', 8, 2), ('B', 16, 1), ('C', 24, 1), ('A', 32, 0), ('C', 40, 2)]
    mel = {'A': RB_A, 'B': RB_B, 'C': RB_C}
    for sec, b0, voices in order:
        for i, c in enumerate(RCH[sec]):
            bar = b0 + i
            for k, kind in enumerate('DUGUDUGU'):
                strum(s, 'gtr', s.at(bar, k * 0.5) + (0.012 if kind == 'U' else 0), c, kind, 1.3)
            s.put('gtr', pluck(midi(GTR[c][-1]) + 0, 0.08, 0.99, 0.8, 1.0), s.at(bar, 1.75), 0.2, 0.15)
            r = root_of(c.rstrip('7'), 2)
            for k, iv, ln in ((0, 0, 3), (6, 7, 2), (8, 0, 3), (14, 7, 2)):
                s.put('bass', pluck(r + iv, s.spb / 4 * ln * 0.9, 0.995, 0.3), s.at(bar, k / 4), 0, 1.2)
            s.drums('perc', bar, '....x.......x...', 'palma', 0.8, -0.3)
            s.drums('perc', bar, '..o...o...o...o.', 'palma', 0.5, 0.35)
            s.drums('perc', bar, 'x..x..x...x..x..', 'bongo_hi', 0.45, 0.4)
            s.drums('perc', bar, '......x.......x.', 'bongo_lo', 0.5, 0.45)
            s.drums('perc', bar, 'oooooooooooooooo', 'shaker', 0.6, 0.2)
            s.drums('drm', bar, 'x.......x.......', 'kick', 0.6)
        s.drums('perc', b0 + 7, '........xxoxxoxx', 'bongo_hi', 0.6, 0.4)
        lines = list(mel[sec])
        if sec == 'A' and b0 == 0:
            lines[-1] = RB_A_END1
        if voices >= 1:
            s.lines('lead', b0, lines, chip, gain=0.4, duty=0.25, pan=0.15)
        if voices == 2:
            s.lines('harm', b0, [harmonise(b, A_MIN, -2) for b in lines], chip, gain=0.22, duty=0.125, pan=-0.2)
        if voices == 0:
            s.lines('lead', b0, lines, lambda m, d: pluck(m, d, 0.998, 0.7), gain=0.75, pan=0.1)
    # Castro, 24 Dec: the plucked bass was the harsh 'guitar'. Low-pass at 250 Hz, then the filtered bass
    # normalised so it peaks at -3 dBFS in the finished track (the old bass peaked at -3.7).
    bus_filter(s, 'bass', lambda x: lp(x, 250, 4))
    return s.render({'lead': (0.18, 0.08), 'harm': (0.16, 0.0), 'gtr': (0.14, 0.0), 'perc': (0.08, 0.0)},
                    stem_peak={'bass': -3.0})


# =================================================================== MELBOURNE: rock
MB_R = ['E2 E2 E2 E2 E2 E2 G2 A2', 'E2 E2 E2 E2 D3 . E3 .', 'E2 E2 E2 E2 E2 E2 G2 A2', 'E2 E2 E2 E2 B2 . A2 .',
        'C3 C3 C3 C3 C3 C3 D3 D3', 'E3 E3 E3 E3 E3 E3 D3 D3', 'C3 C3 C3 C3 D3 D3 D3 D3', 'E3 . . . B2 . . .']
MB_V = ['B4 . E5 . G5 . F#5 E5', 'G5 . . . E5 . . .', 'D5 . G5 . B5 . A5 G5', 'A5 . . . F#5 . . .',
        'B4 . E5 . G5 . B5 .', 'C6 . B5 . G5 . E5 .', 'D5 . G5 . B5 . D6 .', 'F#5 . . . . . - -']
MB_C = ['E5 . G5 . C6 . . B5', 'A5 . . . F#5 . D5 .', 'E5 . G5 . B5 . E6 .', 'D6 . . B5 . . G5 .',
        'E5 . G5 . C6 . E6 .', 'D6 . . C6 B5 . A5 .', 'B5 . . . D#6 . F#6 .', 'B5 . . . - - - -']
BCH = {'V': 'Em C G D Em C G D'.split(), 'C': 'C D Em Em C D B B'.split(), 'S': 'Em Em C C D D B B'.split()}


def guitar_line(s, bar, text):
    step = s.spb / 2
    from music import parse
    for m, k, ln in parse(text, 8):
        s.put('gtr', dist_chord(m, round(step * ln * 0.95, 4), mute=(ln == 1)), s.at(bar) + k * step, -0.3, 0.9)
        s.put('gtr', dist_chord(m, round(step * ln * 0.95, 4), mute=(ln == 1)), s.at(bar) + k * step + 0.012, 0.3, 0.8)
        s.put('bass', synth_bass(m - 12 if m >= 40 else m, round(step * ln * 0.9, 4), 600), s.at(bar) + k * step, 0, 0.9)


def melbourne():
    s = Song(140, 56)
    order = [('R', 0), ('V', 8), ('C', 16), ('R', 24), ('V', 32), ('S', 40), ('C', 48)]
    for sec, b0 in order:
        for i in range(8):
            bar = b0 + i
            if sec == 'R':
                guitar_line(s, bar, MB_R[i])
            else:
                c = BCH[sec][i]
                r = root_of(c.rstrip('m'), 2)
                if r < 40:
                    r += 12
                if sec == 'C':
                    guitar_line(s, bar, f'{mname(r)} . . . {mname(r)} . . .')
                else:
                    guitar_line(s, bar, ' '.join([mname(r)] * 8))
            s.drums('drm', bar, 'x.......x.x.....', 'kick', 1.0)
            s.drums('drm', bar, '....x.......x...', 'snare', 1.0)
            s.drums('drm', bar, 'x.x.x.x.x.x.x.x.', 'ride' if sec == 'C' else 'hat', 0.8)
        s.drums('drm', b0, 'x...............', 'crash', 0.8)
        s.drums('drm', b0 + 7, '........xxxxoxox', 'tom_hi', 0.6)
        s.drums('drm', b0 + 7, '............xxxx', 'tom_lo', 0.7)
        if sec == 'V':
            s.lines('lead', b0, MB_V, rock_lead, gain=0.7, pan=0.1)
        elif sec == 'C':
            s.lines('lead', b0, MB_C, rock_lead, gain=0.8, pan=0.1)
            s.lines('harm', b0, [harmonise(b, E_MIN, -2) for b in MB_C], rock_lead, gain=0.4, pan=-0.2)
        elif sec == 'S':
            for i, c in enumerate(BCH['S']):
                notes = chord(c.replace('B', 'B'), 64)
                tones = notes + [notes[0] + 12, notes[1] + 12]
                patt = (0, 1, 2, 3, 4, 3, 2, 1) if i % 2 == 0 else (4, 3, 2, 1, 2, 3, 4, 3)
                for k in range(16):
                    m = tones[patt[k % 8]]
                    s.put('lead', rock_lead(m, round(s.spb / 4 * 0.9, 4)), s.at(b0 + i, k / 4), 0.1, 0.5)
    return s.render({'lead': (0.15, 0.12), 'harm': (0.12, 0.0), 'gtr': (0.07, 0.0), 'drm': (0.05, 0.0)})


# =================================================================== CHAMPIONS
CP_INTRO = ['G4 . . G4 C5 . . .', 'E5 . . E5 F5 . A5 .', 'G5 . . . G5 A5 B5 .', 'C6 . . . . . . .']
CP_LOOP = ['E5 . G5 . C6 . G5 .', 'A5 . . . E5 . A5 .', 'F5 . A5 . C6 . A5 .', 'B5 . . . G5 . . .',
           'E5 . G5 . C6 . E6 .', 'D6 . C6 . A5 . C6 .', 'C6 . A5 . F5 . A5 .', 'G5 . . . . . - -',
           'A5 . . . C6 . . .', 'B5 . . . D6 . . .', 'E6 . . D6 C6 . B5 .', 'D6 . . . G5 . . .']
CP_CH = 'C Am F G C Am F G F G Em G'.split()


def champions():
    a = Song(128, 5, loop=False)
    for bar, c in enumerate('C F G C'.split()):
        stabs(a, 'brass', bar, c, 'x..x.x..........' if bar < 3 else 'x...............', brass, low=55, gain=1.1, length=1.5 if bar == 3 else 0.7)
        a.put('bass', tri_bass(root_of(c, 2), a.spb * (4 if bar == 3 else 1.5)), a.at(bar), 0, 1.0)
        a.drums('drm', bar, 'x..x.x..........', 'timp', 0.9)
    for k in range(16):
        a.put('drm', drum('snare'), a.at(2, k * 0.25), 0, 0.2 + 0.4 * k / 16)
    a.drums('drm', 3, 'x...............', 'crash', 1.0)
    a.lines('lead', 0, CP_INTRO, brass, gain=0.6, pan=0.1)
    a.lines('lead', 0, CP_INTRO, chip, gain=0.25, duty=0.25, oct_=1)
    b = Song(128, 12)
    for bar, c in enumerate(CP_CH):
        arp16(b, 'gtr', bar, c, low=55, gain=0.45)
        stabs(b, 'brass', bar, c, '......x.......x.', brass, low=60, gain=0.6, length=0.5)
        for k, iv in enumerate([0, 12, 7, 12]):
            b.put('bass', tri_bass(root_of(c, 2) + iv, b.spb * 0.9), b.at(bar, k), 0, 0.6)
        b.drums('drm', bar, 'x.......x.......', 'kick', 1.0)
        b.drums('drm', bar, '....x.......x...', 'snare', 0.85)
        b.drums('drm', bar, 'x.x.x.x.x.x.x.x.', 'hat', 0.7)
        b.drums('drm', bar, '..o...o...o...o.', 'tamb', 0.4)
    b.drums('drm', 0, 'x...............', 'crash', 0.6)
    b.drums('drm', 8, 'x...............', 'crash', 0.6)
    b.drums('drm', 11, '........x.x.xxxx', 'tom_hi', 0.6)
    b.lines('lead', 0, CP_LOOP, chip, gain=0.42, duty=0.25, pan=0.1)
    b.lines('harm', 0, [harmonise(x, C_MAJ, -2) for x in CP_LOOP], chip, gain=0.2, duty=0.125, pan=-0.2)
    sends = {'lead': (0.18, 0.08), 'harm': (0.15, 0.0), 'brass': (0.2, 0.0), 'gtr': (0.2, 0.0), 'drm': (0.06, 0.0)}
    ia = a.render(sends, master_rms=None)
    ib = b.render(sends, master_rms=None)
    n4 = int(round(a.at(4) * SR))
    out = np.concatenate([ia[:, :n4], ib], axis=1)
    tail = ia[:, n4:]
    out[:, n4:n4 + tail.shape[1]] += tail
    out = master(out, -14.0)
    return out, a.at(4)
