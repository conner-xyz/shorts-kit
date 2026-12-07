"""Music for shorts: one bright track per short, composed in code and played on recorded instruments (sampler.py)
and synthesized drums (drums.py), mixed with room and hall, a pocket for the voice and gentle glue.

  uv run --with numpy --with scipy python music/score.py out/reel.wav                 every kind for 8 bars
  uv run --with numpy --with scipy python music/score.py out/sneaky.wav --kind sneaky --seconds 30 --bars 13
  uv run --with numpy --with scipy python music/score.py out/reel.wav --parts          also each part's level

A score is a list of cue(at, kind, ...) and stop(at), in seconds. A cue plays from `at` until the next item; the
function of its kind in KINDS writes it bar by bar on its own tempo grid, which starts at `at`. stop() is silence:
the music, its reverb included, fades out in 0.4 s and comes back with the next cue. Options of cue():

  tune   the short's own melody: a list of bars, each a list of (beat, note, beats), e.g. (1.5, "A5", 0.5).
         Written over the kind's chords, so its length is a multiple of their loop (4 or 8 bars) and it lies
         high over the voice (tops around G5 to E6). Without it the kind plays its own example tune.
  bars   the tempo at which that many whole bars fill the cue to the next item or the end: the short then loops
         on a downbeat. (bpm sets the tempo directly.)
  key    semitones up or down from the kind's key: two shorts in a row with the same kind change key or tempo.
  db     louder or softer; level (0 to 3) how many layers may join; grow bars from one layer to the next.
  start  the bar to begin with, so a cue that comes back goes on where it was.

Every kind keeps a steady pulse under the voice and builds in four layers: layer 0 plays from the first bar, the
others join one after another (by default the cue's length spread over the four layers, at most 4 bars apart). A
part's dB in PARTS is the level of one of its notes at velocity 0.7, wherever it is loudest (50 ms, weighted like
loudness); calibrate() measures it once per part, so PARTS balances the instruments whatever their recordings.
The bus leaves the voice a pocket: 3 dB less at 2.6 kHz, 1.5 dB less at 350 Hz, about 3 dB less above 6 kHz.

render(..., tail=seconds) writes the music that long past its end (the last notes' release, the reverb);
looped() lays that tail over the start, so a short that loops has no gap or fade at the seam.
"""
import argparse
import os
import sys

import numpy as np
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drums  # noqa: E402
import dsp  # noqa: E402
import sampler  # noqa: E402
from dsp import RATE  # noqa: E402

TARGET = -16.0          # LUFS of a standalone render; under the voice music/mix.py sets the level


def N(names):
    """'D2 A2 F3' as MIDI numbers."""
    return [sampler.midi(n) for n in names.split()]


PARTS = dict(   # what plays a part, its level (dB, see calibrate), pan, high- and lowpass in Hz, sends to room and hall in dB
    pizz=dict(src="violins_pizz", db=0, pan=-0.35, room=-11, hall=-15),
    cpizz=dict(src="celli_pizz", db=3, pan=0.12, hp=35, room=-13, hall=-18),
    bpizz=dict(src="bass_pizz", db=6, pan=0.0, hp=30, room=-16, hall=-22),
    vspic=dict(src="violins_spic", db=-1, pan=-0.3, room=-11, hall=-14),
    aspic=dict(src="violas_spic", db=0, pan=0.25, room=-11, hall=-14),
    cspic=dict(src="celli_spic", db=2, pan=0.1, hp=35, room=-12, hall=-16),
    lead=dict(src="violins", db=-1, pan=-0.05, room=-14, hall=-9),            # the violins as the tune
    violas=dict(src="violas", db=1, pan=0.25, hall=-8),
    celli=dict(src="celli", db=1, pan=0.15, hall=-9),
    bass=dict(src="bass", db=-17, pan=0.0, hp=30, hall=-14),
    harp=dict(src="harp", db=-11, pan=-0.2, room=-12, hall=-10),
    marimba=dict(src="marimba", db=3, pan=0.35, lp=6000, room=-10, hall=-14),
    kalimba=dict(src="kalimba", db=-3, pan=-0.25, room=-10, hall=-13),
    vibes=dict(src="vibes", db=-6, pan=0.2, room=-12, hall=-9),
    glock=dict(src="glock", db=7, pan=0.3, lp=8000, room=-12, hall=-8),
    kick=dict(src="kick", db=-1, lp=2500, room=-18),
    snare=dict(src="snare", db=0, lp=3500, room=-10, hall=-16),
    shaker=dict(src="shaker", db=-6, pan=0.3, room=-14),
    tick=dict(src="tick", db=-6, pan=0.45, hp=900, room=-14),
    tom=dict(src="tom", db=-3, lp=3000, room=-14, hall=-18),
)
REFERENCE = dict(bass=40, bpizz=40, celli=50, cpizz=50, glock=84, cspic=50, vspic=74, lead=77, tom=0)   # the note
                                                                                    # calibrate() measures; 62 where not given
K_WEIGHT = signal.iirfilter(2, 1500, btype="high", ftype="butter", fs=RATE, output="sos")


def cue(at, kind, **options):
    return dict(at=at, kind=kind, **options)


def stop(at):
    return dict(at=at, kind=None)


class Cue:
    """One cue being written: its grid, its layers and the notes it adds to `events`."""

    def __init__(self, item, end, rng, events):
        self.kind, self.at, self.end, self.rng, self.events = item["kind"], item["at"], end, rng, events
        self.bpm = item["bpm"] if "bpm" in item else (item["bars"] * 240.0 / (end - self.at) if item.get("bars") else
                                                      KINDS[self.kind][1])
        self.key = item.get("key", 0)
        self.tune = item.get("tune")
        self.trim = KINDS[self.kind][2] + item.get("db", 0)
        self.beat = 60.0 / self.bpm
        self.first = item.get("start", 0)
        self.bars = self.first + max(1, int(np.ceil((end - self.at) / (4 * self.beat) - 1e-6)))
        grow = item.get("grow", min(4.0, self.bars / 4))
        self.entry = [int(round(k * grow)) if k <= item.get("level", 3) else 10 ** 6 for k in range(4)]

    def range(self):
        return range(self.first, self.bars)

    def on(self, layer, bar):
        return bar >= self.entry[layer]

    def time(self, bar, beat):
        return self.at + (4 * (bar - self.first) + beat) * self.beat

    def play(self, part, bar, beat, notes, vel, beats, release=None, sd=0.006, **extra):
        """Notes of an instrument or drum, `beats` long; nothing starts after the cue's end and nothing is held past
        it. Velocity shapes the sound (sample layer), gain=dB balances a part within a kind."""
        t = self.time(bar, beat) + (self.rng.normal(0, sd) if sd else 0.0)
        if t >= self.end - 0.03:
            return
        t = max(t, self.at)
        dur = min(beats * self.beat, self.end - t)
        for m in notes:
            v = float(np.clip(vel + self.rng.normal(0, 0.04), 0.05, 1.0))
            self.events.append(dict(t=t, part=part, m=m + self.key, vel=v, dur=dur, release=release,
                                    **dict(extra, gain=extra.get("gain", 0) + self.trim)))

    def steps(self, part, bar, pattern, vel, sd=0.004, **extra):
        """A drum on 16ths: X accent, x normal, o ghost, . nothing."""
        for k, s in enumerate(pattern):
            if s != ".":
                self.play(part, bar, k / 4, [0], vel * dict(X=1.0, x=0.8, o=0.45)[s], 0.25, sd=sd, **extra)


def line(c, part, bar, notes, vel, shift=0, **extra):
    """A bar of a tune: (beat, note name, beats) on `part`, `shift` semitones up."""
    for beat, name, beats in notes:
        c.play(part, bar, beat, [sampler.midi(name) + shift], vel, beats, **extra)


# ---- the kinds: one track a short, chosen by its topic ---------------------------------------------------------
# Minor, a steady drive and a tune high over the voice. Tunes are bars of (beat, note, beats); their bar follows the
# harmony, so a layer can join on any bar. The tunes here are each kind's own example; a short brings its own.

ADVENTURE = [
    [(0, "D5", 1), (1, "F5", 0.5), (1.5, "A5", 1.5), (3, "G5", 0.5), (3.5, "F5", 0.5)],
    [(0, "E5", 1.5), (1.5, "C5", 0.5), (2, "E5", 0.5), (2.5, "G5", 1.5)],
    [(0, "F5", 1), (1, "D5", 0.5), (1.5, "F5", 1), (2.5, "Bb5", 1.5)],
    [(0, "A5", 2), (2, "G5", 0.5), (2.5, "F5", 0.5), (3, "E5", 1)],
    [(0, "D5", 1), (1, "F5", 0.5), (1.5, "A5", 1.5), (3, "D6", 0.5), (3.5, "C6", 0.5)],
    [(0, "C6", 1.5), (1.5, "G5", 0.5), (2, "C6", 0.5), (2.5, "E6", 1.5)],
    [(0, "D6", 1), (1, "Bb5", 0.5), (1.5, "F5", 1), (2.5, "D6", 1.5)],
    [(0, "C#6", 1), (1, "A5", 1), (2, "E5", 1), (3, "C#5", 1)]]


def adventure(c):
    """The sea, pirates, explorers, the Wild West, a duel, a circus: the falling minor line D C Bb A (i VII VI V),
    112 BPM, spiccato celli and violas in eighths accented 3+3+2 over pizzicato bass. Then drums: kick on the 3+3+2,
    snare on two and four, shaker, a tom fill into every fourth bar. Then the tune on the violins, the glockenspiel an
    octave over it. Then held celli and contrabass and a harp run up into every fourth bar."""
    bars = [("D2", "D3 A3 D4 F4"), ("C2", "C3 G3 C4 E4"), ("Bb1", "Bb2 F3 Bb3 D4"), ("A1", "A2 E3 A3 C#4")]
    for bar in c.range():
        root, chord = (N(s) for s in bars[bar % 4])
        low = root[0] + 12
        for k in range(8):
            accent = k in (0, 3, 6)
            c.play("cspic", bar, k / 2, [low + 7 if k % 4 == 2 else low], 0.78 if accent else 0.5, 0.5)
            c.play("aspic", bar, k / 2, [chord[1 + k % 3] + 12], 0.7 if accent else 0.42, 0.5)
        for beat, d in ((0, 1.5), (1.5, 1.5), (3, 1)):
            c.play("bpizz", bar, beat, [root[0]], 0.7 if beat == 0 else 0.55, d, gain=-5)
        if c.on(1, bar):
            c.steps("kick", bar, "x.....x.....x...", 0.7, gain=4)
            c.steps("snare", bar, "....x.......x...", 0.6, gain=4)
            c.steps("shaker", bar, "x.o.x.o.x.o.x.o.", 0.6, gain=4)
            if bar % 4 == 3:
                c.steps("tom", bar, "........x.x.xx.x", 0.6, gain=4)
        if c.on(2, bar):
            tune = c.tune or ADVENTURE
            line(c, "lead", bar, tune[bar % len(tune)], 0.6, gain=4)
            line(c, "glock", bar, tune[bar % len(tune)], 0.45, shift=12, gain=-2)
        if c.on(3, bar):
            c.play("celli", bar, 0, [low, low + 7], 0.4, 4)
            c.play("bass", bar, 0, [low], 0.35, 4)
            if bar % 4 == 3:
                for k, n in enumerate(chord + [m + 12 for m in chord]):
                    c.play("harp", bar, 2 + k / 4, [n + 12], 0.5, 1.0)


SNEAKY = [
    [(0, "A4", 0.5), (0.75, "Bb4", 0.25), (1, "A4", 0.5), (2, "F4", 0.5), (2.5, "A4", 0.5), (3, "D5", 0.75)],
    [(0, "E5", 0.5), (0.5, "F5", 0.5), (1, "E5", 0.5), (1.5, "C#5", 1)],
    [(0, "C5", 0.5), (0.75, "D5", 0.25), (1, "C5", 0.5), (2, "A4", 0.5), (2.5, "C5", 0.5), (3, "F5", 0.75)],
    [(0, "F5", 0.5), (0.5, "E5", 0.5), (1, "D5", 0.5), (1.5, "B4", 1)],
    [(0, "D5", 0.5), (0.75, "F5", 0.25), (1, "A5", 0.5), (2, "G5", 0.5), (2.5, "F5", 0.5), (3, "D5", 0.75)],
    [(0, "E5", 0.5), (0.5, "G5", 0.5), (1, "C#5", 0.5), (1.5, "E5", 1)],
    [(0, "F5", 0.5), (0.5, "E5", 0.25), (0.75, "D5", 0.25), (1, "C#5", 0.5), (1.5, "D5", 0.5), (3, "A4", 0.5)],
    [(0, "G4", 0.5), (0.5, "A4", 0.5), (1, "Bb4", 0.5), (1.5, "C#5", 0.5), (2, "E5", 1)]]


def sneaky(c):
    """A trick, a scam, a heist, a loophole: tiptoeing pizzicato in D minor, 104 BPM, the bass falling by half steps
    (D C# C B, then Bb A D A) with a half step from under into each bar, short chords of pizzicato violins on the
    offbeats. Then a soft kick, finger snaps on two and four and the shaker. Then the sly tune on the marimba, the
    glockenspiel an octave over it. Then held violas, quiet, and the vibraphone on the turn."""
    bars = [("D2", "D4 F4 A4"), ("C#2", "D4 F4 A4"), ("C2", "C4 F4 A4"), ("B1", "B3 D4 F4 A4"),
            ("Bb1", "Bb3 D4 F4"), ("A1", "C#4 E4 G4"), ("D2", "D4 F4 A4"), ("A1", "C#4 E4 G4 A4")]
    for bar in c.range():
        root, stab = (N(s) for s in bars[bar % 8])
        nxt = N(bars[(bar + 1) % 8][0])[0]
        c.play("bpizz", bar, 0, [root[0]], 0.72, 0.5, gain=-5)
        c.play("cpizz", bar, 0, [root[0] + 12], 0.6, 0.5, gain=-3)
        c.play("bpizz", bar, 2, [root[0] + 12], 0.55, 0.5, gain=-5)
        if nxt != root[0]:
            c.play("cpizz", bar, 3.5, [nxt + 11], 0.45, 0.5)
        for beat in (0.5, 2.5):
            c.play("pizz", bar, beat, [n + 12 for n in stab], 0.45, 0.5, gain=-3)
        if c.on(1, bar):
            c.steps("kick", bar, "x.......x.......", 0.5, gain=4)
            c.steps("tick", bar, "....x.......x...", 1.0, gain=4)
            c.steps("shaker", bar, "..o...o...o...o.", 0.55, gain=4)
        if c.on(2, bar):
            tune = c.tune or SNEAKY
            line(c, "marimba", bar, tune[bar % len(tune)], 0.6, gain=4)
            line(c, "glock", bar, tune[bar % len(tune)], 0.4, shift=12, gain=-2)
        if c.on(3, bar):
            c.play("violas", bar, 0, stab[-2:], 0.25, 4, gain=-6)
            if bar % 8 == 7:
                c.play("vibes", bar, 2, [stab[-1] + 12], 0.4, 2)


EPIC = [
    [(0, "A5", 1.5), (1.5, "D6", 0.5), (2, "C6", 0.5), (2.5, "A5", 0.5), (3, "F5", 1)],
    [(0, "F5", 1), (1, "G5", 0.5), (1.5, "F5", 0.5), (2, "D5", 1.5), (3.5, "F5", 0.5)],
    [(0, "G5", 1.5), (1.5, "Bb5", 0.5), (2, "A5", 0.5), (2.5, "G5", 0.5), (3, "D5", 1)],
    [(0, "E5", 1), (1, "C#5", 0.5), (1.5, "E5", 0.5), (2, "A5", 2)],
    [(0, "A5", 1.5), (1.5, "D6", 0.5), (2, "E6", 0.5), (2.5, "D6", 0.5), (3, "A5", 1)],
    [(0, "Bb5", 1), (1, "C6", 0.5), (1.5, "Bb5", 0.5), (2, "F5", 1.5), (3.5, "Bb5", 0.5)],
    [(0, "D6", 1.5), (1.5, "C6", 0.5), (2, "Bb5", 0.5), (2.5, "A5", 0.5), (3, "G5", 1)],
    [(0, "A5", 1), (1, "C#6", 1), (2, "E6", 2)]]


def epic(c):
    """An empire, a king, an old invention, a battle: Dm Bb Gm A (i VI iv V) in D minor, 104 BPM, spiccato violins in
    16ths accented 3+3+2+3+3+2 over spiccato celli and pizzicato bass. Then drums: kick and low tom on the accents,
    snare on two and four, shaker. Then the tune high on the violins with the glockenspiel an octave over it. Then
    held celli and contrabass and harp arpeggios."""
    bars = [("D2", "D3 A3 D4 F4 A4"), ("Bb1", "Bb2 F3 Bb3 D4 F4"), ("G1", "G2 D3 G3 Bb3 D4"), ("A1", "A2 E3 A3 C#4 E4")]
    pattern = [2, 3, 4, 2, 3, 4, 2, 4, 2, 3, 4, 2, 3, 4, 3, 4]
    for bar in c.range():
        root, pool = (N(s) for s in bars[bar % 4])
        for k, i in enumerate(pattern):
            c.play("vspic", bar, k / 4, [pool[i] + 12], 0.75 if k in (0, 3, 6, 8, 11, 14) else 0.5, 0.25, gain=3)
        for k in range(8):
            c.play("cspic", bar, k / 2, [pool[0] if k % 2 == 0 else pool[1]], 0.7 if k in (0, 3, 4, 7) else 0.45, 0.5, gain=-4)
        for beat, d in ((0, 1.5), (1.5, 1.5), (3, 1)):
            c.play("bpizz", bar, beat, [root[0]], 0.72 if beat == 0 else 0.55, d, gain=-8)
        if c.on(1, bar):
            c.steps("kick", bar, "x.....x.x.....x.", 0.6, gain=4)
            c.steps("tom", bar, "...x.......x....", 0.5, gain=4)
            c.steps("snare", bar, "....x.......x...", 0.55, gain=4)
            c.steps("shaker", bar, "x.o.x.o.x.o.x.o.", 0.55, gain=4)
        if c.on(2, bar):
            tune = c.tune or EPIC
            line(c, "lead", bar, tune[bar % len(tune)], 0.62, gain=4)
            line(c, "glock", bar, tune[bar % len(tune)], 0.45, shift=12, gain=2)
        if c.on(3, bar):
            c.play("celli", bar, 0, [pool[0], pool[1]], 0.42, 4)
            c.play("bass", bar, 0, [root[0] + 12], 0.35, 4)
            for k, i in enumerate([0, 1, 2, 3, 4, 3, 2, 1]):
                c.play("harp", bar, k / 2, [pool[i] + 24], 0.45, 1.0, gain=-4)


MYSTERY = [
    [(0, "E6", 1), (1, "C6", 0.5), (1.5, "A5", 0.5), (2, "B5", 1), (3, "C6", 1)],
    [(0, "A5", 1.5), (1.5, "C6", 0.5), (2, "F6", 1), (3, "E6", 1)],
    [(0, "D6", 1), (1, "F6", 0.5), (1.5, "E6", 0.5), (2, "D6", 1), (3, "A5", 1)],
    [(0, "B5", 1), (1, "G#5", 1), (2, "B5", 2)]]


def mystery(c):
    """A question science answers (the body, the brain, an experiment): light and bright in A minor, 106 BPM,
    Am F Dm E (i VI iv V): kalimba arpeggios in eighths, marimba on the offbeats, pizzicato bass. Then a light kit:
    kick, snare on two and four, shaker. Then the tune high on the glockenspiel with the marimba an octave under
    it. Then held violas and celli and the vibraphone."""
    bars = [("A1", "E4 A4 C5 E5 G5 A5"), ("F1", "F4 A4 C5 F5 G5 A5"), ("D2", "D4 F4 A4 D5 F5 A5"),
            ("E2", "E4 G#4 B4 E5 G#5 B5")]
    for bar in c.range():
        root, pool = (N(s) for s in bars[bar % 4])
        for k, i in enumerate([0, 2, 4, 5, 4, 2, 3, 1]):
            c.play("kalimba", bar, k / 2, [pool[i]], 0.62 if k % 4 == 0 else 0.46, 0.5)
        for beat in (0.5, 1.5, 2.5, 3.5):
            c.play("marimba", bar, beat, pool[2:4], 0.33, 0.5)
        c.play("bpizz", bar, 0, [root[0] + 12], 0.7, 1.5, gain=-8)
        c.play("bpizz", bar, 2.5, [root[0] + 12], 0.5, 1.5, gain=-8)
        if c.on(1, bar):
            c.steps("kick", bar, "x.......x.......", 0.6)
            c.steps("snare", bar, "....x.......x...", 0.55, gain=4)
            c.steps("shaker", bar, "x.o.x.o.x.o.x.o.", 0.6, gain=4)
        if c.on(2, bar):
            tune = c.tune or MYSTERY
            line(c, "glock", bar, tune[bar % len(tune)], 0.6, gain=4)
            line(c, "marimba", bar, tune[bar % len(tune)], 0.4, gain=-6)
        if c.on(3, bar):
            c.play("violas", bar, 0, [n - 12 for n in pool[2:4]], 0.3, 4, gain=-6)
            c.play("celli", bar, 0, [root[0] + 12], 0.35, 4)
            if bar % 2 == 1:
                c.play("vibes", bar, 0, [pool[3]], 0.35, 4, gain=-7)


KINDS = dict(   # function, BPM, dB (so the kinds sit within a few dB of each other)
    adventure=(adventure, 112, -1.5), sneaky=(sneaky, 104, 3), epic=(epic, 104, -1), mystery=(mystery, 106, 4))


# ---- sound -----------------------------------------------------------------------------------------------------

def place(x, pan, width=1.0):
    """Mono or stereo x panned: mono by constant power, stereo by balance, its sides narrowed by `width`."""
    if x.ndim == 1:
        return dsp.pan(x, pan)
    mid, side = x.mean(axis=1), (x[:, 0] - x[:, 1]) / 2 * width
    theta = (pan + 1) * np.pi / 4
    return np.stack([(mid + side) * np.cos(theta), (mid - side) * np.sin(theta)], axis=1) * np.sqrt(2)


def synthetic(part, events, total, rng):
    """The drum parts."""
    bus = np.zeros((total, 2))
    for e in events:
        make = drums.DRUMS[part]
        x = make(rng, e["vel"], e["m"]) if part == "tom" else make(rng, e["vel"])
        dsp.put(bus, dsp.pan(x * 10 ** (e.get("gain", 0) / 20), 0.0), e["t"])
    return bus


def recorded(part, events, total, rng):
    src = PARTS[part]["src"]
    bus = np.zeros((total, 2))
    for e in events:
        x = sampler.note(src, e["m"], e["vel"], e["dur"], rng, e["release"])
        dsp.put(bus, x * 10 ** (e.get("gain", 0) / 20), e["t"])
    return bus


def write(items, seconds, rng):
    """The events of all cues and the segments for dsp.gain (stops have kind None)."""
    items = sorted(items, key=lambda i: i["at"])
    events, segs = [], []
    for k, item in enumerate(items):
        end = items[k + 1]["at"] if k + 1 < len(items) else seconds
        segs.append(dict(at=item["at"], end=end, kind=item["kind"]))
        if item["kind"]:
            KINDS[item["kind"]][0](Cue(item, end, np.random.default_rng(rng.integers(1 << 30)), events))
    return events, segs


def glue(x, ratio=2.0, below=8.0, tau=0.12):
    """Gentle bus compression: over a threshold `below` dB under the loud passages (95th percentile of a smoothed
    level), the level rises only 1/ratio as fast."""
    a = 1 - np.exp(-1 / (tau * RATE))
    p = signal.lfilter([a], [1, a - 1], (x ** 2).mean(axis=1))
    level = 10 * np.log10(p + 1e-12)
    over = np.maximum(0, level - (np.percentile(level[level > level.max() - 50], 95) - below))
    g = signal.lfilter([a], [1, a - 1], over * (1 - 1 / ratio))
    return x * (10 ** (-g / 20))[:, None]


def weighted(x):
    """x weighted roughly as loudness is: +4 dB above 1.5 kHz, little under 40 Hz."""
    return dsp.filt(x, "high", 40) + (10 ** (4 / 20) - 1) * signal.sosfilt(K_WEIGHT, x, axis=0)


def weighted_peak(x):
    """The loudest 50 ms of x, weighted, in dB."""
    k = weighted(x)
    w = int(0.05 * RATE)
    p = signal.fftconvolve((k ** 2).sum(axis=1) if k.ndim == 2 else k ** 2, np.ones(w) / w, mode="valid")
    return 10 * np.log10(p.max() + 1e-12)


CALIBRATION = {}


def calibrate(part):
    """Gain that sets one note of the part (velocity 0.7, a beat at 90 BPM) to the part's dB."""
    if part not in CALIBRATION:
        p, rng = PARTS[part], np.random.default_rng(1)
        e = dict(t=0.0, part=part, m=REFERENCE.get(part, 62), vel=0.7, dur=0.67, release=None)
        total = int(3.0 * RATE)
        x = recorded(part, [e], total, rng) if p["src"] in sampler.INSTRUMENTS else synthetic(part, [e], total, rng)
        CALIBRATION[part] = 10 ** ((p["db"] - 20 - weighted_peak(place(x, 0.0))) / 20)
    return CALIBRATION[part]


def momentary(x, window=0.4):
    """Weighted level in dB of every `window` seconds of x."""
    k = weighted(x)
    n = int(window * RATE)
    m = len(k) // n
    return 10 * np.log10((k[:m * n] ** 2).sum(axis=1).reshape(m, n).mean(axis=1) + 1e-12)


def balance(segs, levels, window=0.4):
    """For every cue, once all its layers play (its last 40 %): each part's level where it sounds (the 90th
    percentile of its 0.4 s windows), against the loudest part."""
    for s in segs:
        if not s["kind"]:
            continue
        a, b = int((s["at"] + 0.6 * (s["end"] - s["at"])) / window), int(s["end"] / window)
        here = {p: np.percentile(v[a:b], 90) for p, v in levels.items() if v[a:b].max() > -90}
        top = max(here.values())
        print("  %-9s %5.1f  %s" % (s["kind"], 10 * np.log10(sum(10 ** (v / 10) for v in here.values())),
                                     "  ".join("%s %+.0f" % (p, v - top) for p, v in sorted(here.items(), key=lambda i: -i[1]))))


def render(items, seconds, seed=11, gaps=(), fades=(0.0, 0.0), parts=False, tail=0.0):
    """The music of `items`, `seconds` long at RATE, stereo, and `tail` seconds of what still sounds after it;
    `gaps` are the voice's pauses (from, to) in which it swells; `parts` prints every part's level."""
    rng = np.random.default_rng(seed)
    events, segs = write(items, seconds, rng)
    total = int((seconds + tail) * RATE)
    levels = {}
    dry, room, hall = (np.zeros((total, 2)) for _ in range(3))
    for part in sorted({e["part"] for e in events}):
        p = PARTS[part]
        mine = [e for e in events if e["part"] == part]
        x = recorded(part, mine, total, rng) if p["src"] in sampler.INSTRUMENTS else synthetic(part, mine, total, rng)
        x = place(x, p.get("pan", 0.0), p.get("width", 1.0))
        for kind in ("hp", "lp"):
            if p.get(kind):
                x = dsp.filt(x, "high" if kind == "hp" else "low", p[kind])
        x *= calibrate(part)
        if parts:
            levels[part] = momentary(x)
        dry += x
        room += x * 10 ** (p.get("room", -120) / 20)
        hall += x * 10 ** (p.get("hall", -120) / 20)
    wet = 0
    for send, ir in ((room, dsp.room(1.3, rng)), (hall, dsp.hall(rng, seconds=6.0))):
        wet = wet + dsp.convolve(dsp.filt(send.mean(axis=1), "high", 180), ir)
    if parts:
        balance(segs, levels)
    mix = dsp.filt(dry + wet, "high", 28)
    mix = dsp.dip(dsp.dip(mix, 2600, -3.0, q=0.7), 350, -1.5)       # a pocket for the voice
    mix -= 0.3 * dsp.filt(mix, "high", 6000)                         # about 3 dB less above 6 kHz, where the voice hisses
    mix = glue(mix)
    return mix * dsp.gain(segs, len(mix), gaps, fades=fades)[:, None]


FADE_EDGE = 0.004       # seconds of fade at both ends of a looped track (no click if it does not loop)


def looped(items, seconds, gaps=()):
    """The music written a bar (of the last cue's tempo, at least 2 s) past the end; what sounds there (releases,
    reverb) is laid over the start, so the loop goes on where the film ends. Prints the level of the last and the
    first 0.3 s: they should be close."""
    last = [i for i in items if i["kind"]][-1]
    bpm = last.get("bpm") or (last["bars"] * 240.0 / (seconds - last["at"]) if last.get("bars") else KINDS[last["kind"]][1])
    tail = max(2.0, 240.0 / bpm)
    x = render(items, seconds, gaps=gaps, tail=tail)
    n = int(seconds * RATE)
    x, over = x[:n].copy(), x[n:]
    x[:len(over)] += over[:n]
    f = int(FADE_EDGE * RATE)
    edge = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, f))
    x[:f] *= edge[:, None]
    x[-f:] *= edge[::-1, None]
    w = int(0.3 * RATE)
    db = [10 * np.log10(np.mean(y ** 2) + 1e-12) for y in (x[-w:], x[:w])]
    print("MUSIC LOOP last 0.3 s %+.1f dB, first 0.3 s %+.1f dB (%.1f bpm, tail of %.2f s laid over the start)" % (*db, bpm, tail))
    return x


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out", help="a .wav to write")
    ap.add_argument("--kind", help="one of %s; without it, every kind for 8 bars" % ", ".join(KINDS))
    ap.add_argument("--seconds", type=float, default=20.0, help="with --kind: the length")
    ap.add_argument("--bars", type=int, help="with --kind: that many whole bars fill the length (a loop)")
    ap.add_argument("--key", type=int, default=0, help="semitones up or down")
    ap.add_argument("--parts", action="store_true", help="print each part's level against the loudest")
    a = ap.parse_args()
    if a.kind:
        items, seconds = [cue(0.0, a.kind, key=a.key, **({"bars": a.bars} if a.bars else {}))], a.seconds
        x = looped(items, seconds) if a.bars else render(items, seconds, fades=(0.0, 1.0), parts=a.parts, tail=0.0)
    else:
        items, t = [], 0.5
        for kind in KINDS:
            length = 8 * 4 * 60 / KINDS[kind][1]
            items += [cue(t, kind, key=a.key, grow=2), stop(t + length)]
            t += length + 1.5
        seconds = t + 1.0
        x = render(items, seconds, parts=a.parts)
    x = x * 10 ** ((TARGET - dsp.lufs(x)) / 20)
    x = dsp.limit(x, -1.0)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    dsp.write(a.out, x)
    print("%s  %.1f s  %.1f LUFS" % (a.out, len(x) / RATE, dsp.lufs(x)))
    for i in items:
        if i["kind"]:
            print("  %6.1f s  %s" % (i["at"], i["kind"]))


if __name__ == "__main__":
    main()
