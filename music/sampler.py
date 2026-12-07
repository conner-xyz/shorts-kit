"""Recorded instruments, played like a sampler: CC0 samples from VCSL and VSCO 2 CE by Versilian Studios.

  uv run --with numpy --with scipy python music/sampler.py        lists every instrument: notes, layers, takes

The samples are not in this repository: music/get_samples.py downloads only the folders INSTRUMENTS needs
(github.com/sgossner/VCSL, github.com/sgossner/VSCO-2-CE; both CC0, free for any use, no credit needed) into
music/samples/, or set SHORTS_KIT_SAMPLES to a folder that already holds them. An instrument without samples is
played by a simple synth stand-in (printed once), so everything runs before the download, only plainer.

An instrument is a folder of WAV files whose names carry the note (A#2, C5), the velocity layer (v2, vl3, soft, mf)
and the take (rr2, _01). note() picks the nearest sampled note and a take at random, shifts the pitch by polyphase
resampling (tuned to the cent, as measured in tuning.json) and shapes the end. A thin layer (under a third of the
fullest layer's notes) counts as part of the nearest full one; a note far from its layer's samples comes from the
next layer's nearest sample instead (LAYER_STEP semitones per layer away), its level matched. Plucked and struck
sounds ring until the note ends and are then damped in `release` seconds; bowed sounds are held as long as the note
lasts (the middle of the sample is looped with crossfades) and fade over `release`. Every sample is trimmed to its
onset, so a note sounds where it is placed.
"""
import functools
import glob
import json
import os
import re
import warnings
from fractions import Fraction

import numpy as np
from scipy import signal
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
RATE = 48000
ROOT = os.environ.get("SHORTS_KIT_SAMPLES") or os.path.join(HERE, "samples")
VCSL, VSCO = "vcsl/", "vsco2/Strings/"

INSTRUMENTS = dict(   # folder, kind, release in s; the files name every note an octave low but the harp's
    piano=(VCSL + "Chordophones/Zithers/Upright Piano, Yamaha/Sustains", "struck", 0.35),
    vibes=(VCSL + "Idiophones/Struck Idiophones/Vibraphone/Soft Mallets", "struck", 0.6),
    vibes_bowed=(VCSL + "Idiophones/Struck Idiophones/Vibraphone/Bowed", "bowed", 1.5),
    marimba=(VCSL + "Idiophones/Struck Idiophones/Marimba", "struck", 0.15),
    kalimba=(VCSL + "Idiophones/Plucked Idiophones/Kalimba, Kenya", "struck", 0.2),
    glock=(VCSL + "Idiophones/Struck Idiophones/Glockenspiel", "struck", 0.8),
    harp=(VSCO + "Harp", "struck", 0.6),
    violins=(VSCO + "Violin Section/susVib", "bowed", 0.8),
    violins_pizz=(VSCO + "Violin Section/Pizz", "struck", 0.12),
    violins_spic=(VSCO + "Violin Section/Spic", "struck", 0.08),
    violins_trem=(VSCO + "Violin Section/Trem", "bowed", 0.6),
    violas=(VSCO + "Viola Section/susvib", "bowed", 0.8),
    violas_pizz=(VSCO + "Viola Section/pizz", "struck", 0.12),
    violas_spic=(VSCO + "Viola Section/spic", "struck", 0.08),
    violas_trem=(VSCO + "Viola Section/trem", "bowed", 0.6),
    celli=(VSCO + "Cello Section/susvib", "bowed", 0.9),
    celli_pizz=(VSCO + "Cello Section/pizzT", "struck", 0.15),
    celli_spic=(VSCO + "Cello Section/spic", "struck", 0.1),
    celli_trem=(VSCO + "Cello Section/trem", "bowed", 0.7),
    bass=(VSCO + "Solo Contrabass/SusNV", "bowed", 0.9),
    bass_pizz=(VSCO + "Solo Contrabass/Pizz", "struck", 0.2),
)

NAMED = dict(harp=0)   # semitones from a file's note name to the note that sounds; 12 where not given
NOTE = re.compile(r"(?:^|_)([A-G])(#|b|s)?(-?\d)(?=_|\.|$)")
LAYER = re.compile(r"_(?:v|vl|dyn)(\d)(?=_|\.|$)|_(ppp|pp|p|mp|mf|f|ff|soft|med|loud)(?=_|\.|$)", re.I)
WORDS = dict(ppp=0, pp=1, p=2, soft=2, mp=3, med=4, mf=4, f=5, loud=6, ff=6)
STEPS = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
LAYER_STEP = 3          # a sample one layer away counts as this many semitones farther off


def midi(name):
    """'A#2', 'Bb1', 'C5' as a MIDI number (C4 = 60)."""
    m = re.fullmatch(r"([A-G])(#|b)?(-?\d)", name)
    return 12 * (int(m.group(3)) + 1) + STEPS[m.group(1)] + {"#": 1, "b": -1, None: 0}[m.group(2)]


@functools.lru_cache(None)
def instrument(name):
    """The samples of an instrument: [{midi: [paths of the takes]}] per layer, soft to loud; [] without samples."""
    folder, kind, release = INSTRUMENTS[name]
    found = {}
    for path in sorted(glob.glob(os.path.join(ROOT, folder, "*.wav"))):
        base = os.path.basename(path)
        n = NOTE.search(base)
        if not n:
            continue
        m = 12 * (int(n.group(3)) + 1) + STEPS[n.group(1)] + (1 if n.group(2) in ("#", "s") else -1 if n.group(2) else 0)
        m += NAMED.get(name.split("_")[0], 12)
        v = LAYER.search(base)
        layer = int(v.group(1)) if v and v.group(1) else WORDS[v.group(2).lower()] if v else 0
        found.setdefault(layer, {}).setdefault(m, []).append(path)
    return [found[k] for k in sorted(found)]


@functools.lru_cache(None)
def layered(name):
    """The layers of instrument(), a thin one (under a third of the fullest one's notes) merged into the nearest
    full one, where that has no sample of the note."""
    layers = [dict(lay) for lay in instrument(name)]
    if not layers:
        return []
    most = max(len(lay) for lay in layers)
    full = [k for k, lay in enumerate(layers) if 3 * len(lay) >= most]
    for k, lay in enumerate(layers):
        if k not in full:
            into = layers[min(full, key=lambda j: (abs(j - k), j))]
            for m, paths in lay.items():
                into.setdefault(m, paths)
    return [layers[k] for k in full]


@functools.lru_cache(None)
def level(name, k):
    """The median peak of layer k's samples."""
    return float(np.median([np.max(np.abs(load(p))) for paths in layered(name)[k].values() for p in paths]))


@functools.lru_cache(None)
def load(path):
    """A sample as float stereo at RATE, from its onset (1 ms before the first sample 45 dB under the peak)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", wavfile.WavFileWarning)        # extra chunks some samples carry
        rate, x = wavfile.read(path)
    x = x.astype(np.float64) / (2 ** 31 if x.dtype == np.int32 else 2 ** 15 if x.dtype == np.int16 else 1)
    x = x if x.ndim == 2 else np.stack([x, x], axis=1)
    if rate != RATE:
        g = np.gcd(rate, RATE)
        x = signal.resample_poly(x, RATE // g, rate // g, axis=0)
    peak = np.max(np.abs(x))
    onset = np.argmax(np.max(np.abs(x), axis=1) > peak * 10 ** (-45 / 20))
    return x[max(0, onset - RATE // 1000):]


TUNING_FILE = os.path.join(HERE, "tuning.json")
TUNING = json.load(open(TUNING_FILE)) if os.path.exists(TUNING_FILE) else {}


def cents(path, m):
    """How far the sample lies off midi m, in cents: the strongest of its first four harmonics, searched within 60
    cents of where they should be. Measured once per file and kept in tuning.json."""
    key = os.path.relpath(path, ROOT)
    if key not in TUNING:
        x = load(path).mean(axis=1)[int(0.03 * RATE):int(0.6 * RATE)]
        s = np.abs(np.fft.rfft(x * np.hanning(len(x)), 1 << 19))
        f = np.fft.rfftfreq(1 << 19, 1 / RATE)
        f0, best = 440 * 2 ** ((m - 69) / 12), (0.0, 0.0)
        for k in (1, 2, 3, 4):
            band = (f > k * f0 * 2 ** (-60 / 1200)) & (f < k * f0 * 2 ** (60 / 1200))
            if band.any():
                i = np.argmax(np.where(band, s, 0))
                if s[i] > best[0]:
                    best = (s[i], 1200 * np.log2(f[i] / (k * f0)))
        TUNING[key] = round(float(best[1]), 1)
        with open(TUNING_FILE + ".tmp", "w") as f:      # written aside, then swapped in: never half a file
            json.dump(TUNING, f, indent=0, sort_keys=True)
        os.replace(TUNING_FILE + ".tmp", TUNING_FILE)
    return TUNING[key]


@functools.lru_cache(maxsize=4096)
def shifted(path, semitones):
    """The sample `semitones` higher, by polyphase resampling at a ratio within 0.01 cent (the length changes with
    the pitch)."""
    x = load(path)
    if abs(semitones) < 0.01:
        return x
    ratio = Fraction(2 ** (-semitones / 12)).limit_denominator(1000)
    return signal.resample_poly(x, ratio.numerator, ratio.denominator, axis=0)


def held(x, n, fade=0.25):
    """x stretched to n samples by looping its middle with equal-power crossfades."""
    if len(x) >= n:
        return x[:n]
    a, b, f = int(0.3 * len(x)), int(0.92 * len(x)), int(fade * RATE)
    out, k = [x[:b]], np.linspace(0, np.pi / 2, f)[:, None]
    total = b
    while total < n:
        seg = x[a:b].copy()
        out[-1] = out[-1].copy()
        out[-1][-f:] = out[-1][-f:] * np.cos(k) + seg[:f] * np.sin(k)
        out.append(seg[f:])
        total += len(seg) - f
    return np.concatenate(out)[:n]


def edge(n, start, length):
    """1 until `start`, a raised cosine down to 0 over `length` samples."""
    t = np.arange(n)
    return 0.5 + 0.5 * np.cos(np.pi * np.clip((t - start) / max(length, 1), 0, 1))


def stand_in(kind, m, vel, seconds, release, rng):
    """A plain synth note for an instrument without samples: a few decaying harmonics when struck, a soft sustained
    tone with vibrato when bowed. Only so that a score runs before the samples are downloaded."""
    f = 440 * 2 ** ((m - 69) / 12)
    n = int((seconds + release + (0 if kind == "bowed" else 1.0)) * RATE)
    t = np.arange(n) / RATE
    if kind == "bowed":
        ph = 2 * np.pi * f * (t + 0.003 * np.sin(2 * np.pi * 5.2 * t) / 5.2)
        x = sum(np.sin(h * ph + rng.uniform(0, 6.3)) / h ** 1.3 for h in range(1, 7))
        x *= np.clip(t / 0.08, 0, 1) * edge(n, seconds * RATE, release * RATE)
    else:
        x = sum(np.sin(2 * np.pi * f * h * t) * np.exp(-t * (2.5 + 1.5 * h) * (1 + f / 2000)) / h for h in range(1, 5))
        x *= (1 - np.exp(-t / 0.002)) * edge(n, seconds * RATE, release * RATE)
    return 0.3 * vel * np.stack([x, x], axis=1)


WARNED = set()


def note(name, m, vel, seconds, rng, release=None, ring=False):
    """One note of an instrument, stereo at RATE: midi m, velocity 0..1, held for `seconds`; `ring` lets a struck
    note ring out (pedal) instead of being damped when it ends."""
    folder, kind, default = INSTRUMENTS[name]
    release = default if release is None else release
    layers = layered(name)
    if not layers:
        if name not in WARNED:
            WARNED.add(name)
            print("SAMPLES missing for %s (%s): a synth stands in; run music/get_samples.py" % (name, folder))
        return stand_in(kind, m, vel, seconds, release, rng)
    k = min(int(vel * len(layers) * 0.999), len(layers) - 1)
    j, near = min(((j, s) for j, lay in enumerate(layers) for s in lay),
                  key=lambda js: (abs(js[1] - m) + LAYER_STEP * abs(js[0] - k), abs(js[0] - k), js[1] < m))
    match = float(np.clip(level(name, k) / level(name, j), 0.5, 2.0)) if j != k else 1.0
    layer = layers[j]
    path = layer[near][rng.integers(len(layer[near]))]
    off = 0.0 if name == "piano" else cents(path, near)                   # a piano's partials run sharp
    x = shifted(path, round(m - near - (off if abs(off) <= 35 else 0.0) / 100, 2))      # more is a misreading
    within = vel * len(layers) - k                                     # where in its layer's range the velocity lies
    gain = match * 10 ** ((-10 if len(layers) == 1 else -5) * (1 - min(within, 1.0)) / 20)
    if kind == "bowed":
        n = int((seconds + release) * RATE)
        x = held(x, n) * edge(n, seconds * RATE, release * RATE)[:, None]
        a = min(int(0.04 * RATE), n)
        x[:a] *= np.linspace(0, 1, a)[:, None]
    elif not ring:
        n = min(len(x), int((seconds + release) * RATE))
        x = x[:n] * edge(n, seconds * RATE, release * RATE)[:, None]
    return gain * x


def main():
    print("samples in %s" % ROOT)
    missing = [name for name in INSTRUMENTS if not instrument(name)]
    for name in INSTRUMENTS:
        layers = instrument(name)
        if not layers:
            continue
        notes = sorted({m for layer in layers for m in layer})
        takes = max(len(p) for layer in layers for p in layer.values())
        print("%-14s %d layers, %2d notes %3d-%3d, up to %d takes" % (name, len(layers), len(notes), notes[0], notes[-1], takes))
    if missing:
        print("missing (music/get_samples.py fetches them): %s" % ", ".join(missing))


if __name__ == "__main__":
    main()
