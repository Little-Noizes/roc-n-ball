#!/usr/bin/env python3
"""Render every ROC N' BALL sound into assets/audio/ (24 Dec 2026).

    python3 tools/audio/make_audio.py            # everything
    python3 tools/audio/make_audio.py sfx stage  # only some groups (music, jingles, sfx, stage)

Music, jingles and stage loops become OGG Vorbis (stereo); effects become 16-bit mono WAV.
data/audio.json says which file plays where. Castro can drop his own files in with the same names.
"""
import os, sys, subprocess, tempfile
import numpy as np
from scipy.io import wavfile
sys.path.insert(0, os.path.dirname(__file__))
from synth import SR, level
import songs, sounds
import make_samples as S

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'audio')


def wav16(path, x):
    x = np.asarray(x)
    data = (np.clip(x.T if x.ndim == 2 else x, -1, 1) * 32767).astype(np.int16)
    wavfile.write(path, SR, data)


def ogg(path, x, q=5):
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
        tmp = f.name
    wav16(tmp, x)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-c:a', 'libvorbis', '-q:a', str(q), path], check=True)
    os.unlink(tmp)


def group(name):
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    return d


def do_music():
    d = group('music')
    for name in ['title', 'intro', 'puiggros', 'masnou', 'menorca', 'barceloneta', 'melbourne', 'champions']:
        r = getattr(songs, name)()
        if isinstance(r, tuple):
            r, start = r
            print(f'  music_{name}: loop starts at {start:.3f} s')
        ogg(f'{d}/music_{name}.ogg', r)
        print(f'  music_{name}.ogg {r.shape[1] / SR:.2f} s', flush=True)


def do_jingles():
    d = group('jingles')
    for name in ['vs', 'match_win', 'match_lose', 'stage_won', 'melbourne_unlock', 'tournament_lost', 'match_point']:
        x = getattr(sounds, 'jingle_' + name)()
        ogg(f'{d}/jingle_{name}.ogg', x)
        print(f'  jingle_{name}.ogg {x.shape[1] / SR:.2f} s', flush=True)


EFFECTS = {
    'menu_move': (S.menu_move, -18), 'menu_select': (S.menu_select, -18), 'menu_back': (sounds.menu_back, -19),
    'press_start': (S.press_start, -15), 'serve_safe': (sounds.serve_safe, -17), 'serve_power': (sounds.serve_power, -14),
    'bump': (S.bump, -15), 'set': (S.set_tap, -17), 'spike': (S.spike, -13), 'block': (sounds.block, -14),
    'ball_sand': (S.ball_sand, -16), 'ball_grass': (sounds.ball_grass, -16), 'ball_net': (S.ball_net, -16),
    'jump': (sounds.jump, -26), 'land': (sounds.land, -24), 'dive': (sounds.dive, -17), 'whistle': (S.whistle, -15),
    'point_won': (S.point_won, -16), 'point_lost': (sounds.point_lost, -17), 'out': (sounds.out_buzzer, -17),
    'pause': (sounds.pause, -18), 'high_five': (S.high_five, -14),
}


def do_sfx():
    d = group('sfx')
    for name, (fn, rms) in EFFECTS.items():
        wav16(f'{d}/sfx_{name}.wav', level(fn(), rms))
    ogg(f'{d}/sfx_applause.ogg', sounds.applause())
    print(f'  {len(EFFECTS)} effects and sfx_applause.ogg', flush=True)


def do_stage():
    d = group('stage')
    for name in ['amb_puiggros', 'amb_masnou', 'amb_menorca', 'amb_barceloneta', 'amb_melbourne']:
        ogg(f'{d}/{name}.ogg', getattr(sounds, name)(), q=4)
        print(f'  {name}.ogg', flush=True)
    ogg(f'{d}/sfx_tractor.ogg', sounds.tractor(), q=4)
    ogg(f'{d}/sfx_train.ogg', sounds.train(), q=4)
    ogg(f'{d}/sfx_cable_car.ogg', sounds.cable_car(), q=4)
    wav16(f'{d}/sfx_kangaroo_hop.wav', level(sounds.kangaroo_hop(), -17))
    print('  tractor, train, cable car, kangaroo hop', flush=True)


if __name__ == '__main__':
    groups = sys.argv[1:] or ['music', 'jingles', 'sfx', 'stage']
    for g in groups:
        print(g, flush=True)
        globals()['do_' + g]()
