"""Render every music track to WAV (then make_audio.py converts to OGG). Usage: render_music.py OUTDIR [names]"""
import os, sys, time
import numpy as np
from scipy.io import wavfile
sys.path.insert(0, os.path.dirname(__file__))
from synth import SR
import songs

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
names = sys.argv[2:] or ['title', 'intro', 'puiggros', 'masnou', 'menorca', 'barceloneta', 'melbourne', 'champions']
for name in names:
    t0 = time.time()
    r = getattr(songs, name)()
    loop_start = 0.0
    if isinstance(r, tuple):
        r, loop_start = r
    wavfile.write(f'{OUT}/music_{name}.wav', SR, (np.clip(r.T, -1, 1) * 32767).astype(np.int16))
    print(f'{name:12s} {r.shape[1] / SR:6.2f}s  loop_start {loop_start:.3f}  peak {20*np.log10(np.abs(r).max()):.1f} dB  {time.time()-t0:.1f}s', flush=True)
