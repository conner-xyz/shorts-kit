"""Mix a short's sound: the voice, the sound effects and the music, mastered to -14 LUFS.

  uv run --with numpy --with scipy python music/mix.py examples/paper-cut/edit.py           -> out/mix.wav
  uv run --with numpy --with scipy python music/mix.py examples/paper-cut/edit.py --stems   also out/voice.wav,
                                                                                            sfx.wav and music.wav
Needs ffmpeg (6 or newer) for the voice's compressor and the final limiter.
edit.py is Python and is run as it is: mix only edit.py files you wrote or have read.

edit.py, in film seconds (the voice starts at 0), holds:

  END     the short's length
  CUES    [cue(second, sound, dB, pan=0, **options)]: a sound of sound/synth.py by name, with its options; a recording
          sfx/<name>.wav (or .mp3, .flac) next to edit.py takes the place of the synthetic sound of that name, and
          "name:3" plays its third event (what lies between silences). The mixer's own options: rate (faster),
          offset and cut (seconds into the sound, its length), fade (seconds at its end), lp (lowpass Hz), verb (dB
          into a hall), end=True (the sound ends on the second instead of starting there).
  MUSIC   [piece(second, kind, bars=N, key=K, tune=TUNE)] and hush(second): cue() and stop() of music/score.py.
          As a rule one piece through the whole short, bars=N so it loops on a downbeat.
  LEVEL   the music's median level against the voice's loud parts (80th percentile), default -24 dB
  VOICE   the voice-over, relative to edit.py; default audio/voiceover.* if it is there
  WORDS   the word times, relative to edit.py, default words.json: {"words": [[word, start, end], ...]}

Without a voice file but with WORDS, a synthetic babble stands in where the words are, so the demo shows the
ducking. The rules the mix keeps:

  - No room tone or background sound: only events on screen make a sound. Every synthetic sound gets a short room
    (UI_SEND) so it sits in the same space as the others.
  - The voice is set to VOICE_REF LUFS before anything else, so a cue's dB means the same in every short.
  - The music lies LEVEL dB under the voice and rises SWELL dB wherever the voice pauses for a second or more.
    It is written a bar past END and that tail is laid over its start, so the short loops without a gap.
  - The sound effects stand loud and clear over the music. Printed: SFX, how far the cues lie over the music
    under them (median), and BURIED, every cue that does not. Guide over the music: the story's key sound +16 dB,
    other hits +12, movement +9, cloth, creaks and steps +7, long textures +6; all at least 3 dB under the voice.
    Set the dB by these numbers, not by copying the last short.
  - The sum: the voice through a gentle compressor, all three to -14 LUFS, true peaks under -1.5 dBFS.
"""
import argparse
import glob
import inspect
import json
import os
import re
import subprocess
import sys
import tempfile
import zlib

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "sound")]
import dsp  # noqa: E402
import score  # noqa: E402
import synth  # noqa: E402
from dsp import RATE  # noqa: E402

TARGET, CEILING = -14.0, -1.5   # LUFS of the master, its true peaks in dBFS
VOICE_REF = -22.0               # LUFS of the voice (on both channels) before the compressor
COMPRESSOR = "acompressor=threshold=-22dB:ratio=3:attack=6:release=120:knee=4dB"
LEVEL = -24.0                   # the music's median against the voice's 80th percentile, in dB
SWELL, PAUSE = 4.0, 1.0         # dB the music rises in a pause of the voice at least PAUSE seconds long
UI_SEND = -20.0                 # dB of every synthetic sound into a short room
HEARD = 0.0                     # dB a cue's loudest 50 ms lie at least over the music's median under it, or BURIED
FADE_OUT = 0.004                # seconds of the raised cosine at a synthetic sound's end (no click)
MIXER = {"rate", "offset", "cut", "fade", "lp", "verb", "end"}


def cue(at, sound, db, pan=0.0, **opts):
    return dict(at=at, sound=sound, db=db, pan=pan, **opts)


def load_edit(path):
    space = dict(cue=cue, piece=score.cue, hush=score.stop, __file__=path)
    exec(compile(open(path, encoding="utf8").read(), path, "exec"), space)
    return space


# ---- the voice -------------------------------------------------------------------------------------------------

def decode(path, channels=2):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", str(channels), "-ar", str(RATE), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").reshape(-1, channels).astype(np.float64)


def read_words(path):
    """[(word, start, end)] from {"words": [[word, start, end], ...]}."""
    data = json.load(open(path))
    return [(w, float(a), float(b)) for w, a, b in data["words"]]


VOWELS = [(730, 1090), (530, 1840), (270, 2290), (570, 840), (440, 1020), (660, 1720), (490, 1350)]


def stand_in(words, n, rng):
    """A synthetic babble with the voice's rhythm: every word a few voiced syllables (a falling pitch, formants of
    a vowel, a breath of consonant at the start) where it is spoken. Only to hear the mix without a voice file."""
    x = np.zeros(n)
    for k, (word, a, b) in enumerate(words):
        syllables = max(1, len(re.findall(r"[aeiouy]+", word.lower())))
        d = max(0.06, (b - a) / syllables)
        for s in range(syllables):
            t = synth.span(d)
            u = t / d
            f0 = (118 + 14 * np.sin(k * 0.7) + 10 * (1 - u)) * np.ones(len(t))
            f1, f2 = VOWELS[rng.integers(len(VOWELS))]
            v = synth._voiced(t, f0, [(f1 * np.ones(len(t)), 0.35, 1.0), (f2 * np.ones(len(t)), 0.3, 0.5)],
                              breath=0.04, rng=rng, harmonics=24)
            v = v * np.sin(np.pi * u) ** 0.6
            burst = synth.filt(rng.standard_normal(len(t)), "band", [2200, 6500]) * np.exp(-t / 0.018) * 0.15
            synth.put(x, synth.norm(v) + burst, a + s * d)
    return x


def pauses_from(voice, longer=PAUSE, floor=-40.0):
    """(from, to) wherever the voice stays `floor` dB under its peak for `longer` seconds."""
    hop = int(0.01 * RATE)
    level = np.abs(voice[: len(voice) // hop * hop]).reshape(-1, hop).max(axis=1)
    quiet = level < level.max() * 10 ** (floor / 20)
    out, start = [], None
    for i, q in enumerate(np.append(quiet, False)):
        if q and start is None:
            start = i
        elif not q and start is not None:
            if (i - start) * hop >= longer * RATE and start > 0 and i < len(quiet):
                out.append((start * hop / RATE, i * hop / RATE))
            start = None
    return out


def voice_track(edit, folder, n):
    """The voice (mono at VOICE_REF), the voice's pauses and what it is."""
    path = os.path.join(folder, edit["VOICE"]) if edit.get("VOICE") else \
        next(iter(sorted(glob.glob(os.path.join(folder, "audio", "voiceover.*")))), None)
    words_path = os.path.join(folder, edit.get("WORDS", "words.json"))
    words = read_words(words_path) if os.path.exists(words_path) else None
    if path and os.path.exists(path):
        x, what = decode(path, 1)[:, 0], os.path.relpath(path, folder)
    elif words:
        x, what = stand_in(words, n, np.random.default_rng(5)), "a synthetic stand-in on the times of %s" % os.path.basename(words_path)
    else:
        return np.zeros(n), [], "none"
    x = np.pad(x, (0, max(0, n - len(x))))[:n]
    x = x * 10 ** ((VOICE_REF - dsp.lufs(np.stack([x, x], axis=1))) / 20)
    if words:
        gaps = [(a[2], b[1]) for a, b in zip(words, words[1:]) if b[1] - a[2] >= PAUSE]
    else:
        gaps = pauses_from(x)
    return x, gaps, what


# ---- the sound effects -----------------------------------------------------------------------------------------

def events(x, floor_db=-42.0, gap=0.08, pre=0.004):
    """The parts of a recording between silences: [(start, end)] in samples."""
    level = np.abs(x).max(axis=1)
    hop = int(0.005 * RATE)
    blocks = level[: len(level) // hop * hop].reshape(-1, hop).max(axis=1)
    loud = blocks > blocks.max() * 10 ** (floor_db / 20)
    parts, start, quiet = [], None, 0
    for i, on in enumerate(loud):
        if on:
            start = i if start is None else start
            quiet = 0
        elif start is not None:
            quiet += 1
            if quiet * hop >= gap * RATE:
                parts.append((max(0, start * hop - int(pre * RATE)), (i - quiet + 1) * hop + int(0.03 * RATE)))
                start, quiet = None, 0
    if start is not None:
        parts.append((max(0, start * hop - int(pre * RATE)), len(level)))
    return parts


class Sounds:
    """Recordings from sfx/ next to edit.py, else the synthetic sounds."""

    def __init__(self, folder):
        self.dir = os.path.join(folder, "sfx")
        self.files, self.turn, self.missing, self.used = {}, {}, set(), set()

    def file(self, name):
        if name not in self.files:
            self.files[name] = None
            for ext in (".wav", ".mp3", ".flac", ".aif"):
                path = os.path.join(self.dir, name + ext)
                if os.path.exists(path):
                    x = decode(path)
                    self.files[name] = (x, events(x))
                    break
        return self.files[name]

    def params(self, name):
        """The options of the synthetic sound `name` (none when a recording takes its place)."""
        make = synth.SOUNDS.get(name)
        return inspect.signature(make).parameters if make and self.file(name) is None else {}

    def get(self, spec, rng, opts):
        """(mono or stereo array, whether synthetic) for "name", "name:3", "name:*"; None if there is none."""
        name, _, which = spec.partition(":")
        rec = self.file(name)
        if rec is not None:
            x, parts = rec
            self.used.add(name)
            if which and parts:
                k = self.turn.get(name, 0) if which == "*" else int(which) - 1
                self.turn[name] = k + 1
                a, b = parts[k % len(parts)]
                x = x[a:b]
            return x, False
        make = synth.SOUNDS.get(name)
        if make is None:
            self.missing.add(name)
            return None
        params = inspect.signature(make).parameters
        return make(rng, **{k: v for k, v in opts.items() if k in params}), True


def lint(c, x, synthetic, params, at, length, own):
    """What a cue may do wrong that nobody hears until later: an option neither the sound nor the mixer knows, rate
    or fade acting twice, a synthetic sound that stops above -30 dB of its peak (a click), a sound past the end."""
    head, notes = "CUE %6.2f %-10s" % (c["at"], c["sound"]), []
    unknown = sorted(k for k in c if k not in ("at", "sound", "db", "pan") and k not in MIXER and k not in params)
    if unknown:
        notes.append("unknown option %s (dropped)" % ", ".join(unknown))
    twice = sorted(k for k in ("rate", "fade") if c.get(k) and k in params and k not in own)
    if twice:
        notes.append("%s acts twice: in the sound and in the mixer" % " and ".join(twice))
    peak = float(np.abs(x).max()) if len(x) else 0.0
    if synthetic and peak > 0 and float(np.abs(x[-max(1, int(0.0005 * RATE)):]).max()) > peak * 10 ** (-30 / 20):
        notes.append("ends loud: a click")
    if at + len(x) / RATE > length / RATE + 1e-3:
        notes.append("runs %.2f s past the end" % (at + len(x) / RATE - length / RATE))
    for note in notes:
        print(head, note)


def build(cues, n, sounds, quiet=False):
    """The cues on three stereo buses: dry, a short room for synthetic sounds, a hall for `verb`."""
    dry, small, hall = (np.zeros((n, 2)) for _ in range(3))
    seen = {}
    for c in cues:
        opts = {k: v for k, v in c.items() if k not in ("at", "sound", "db", "pan")}
        params = sounds.params(c["sound"].partition(":")[0])
        key = "%s|%.4f" % (c["sound"], c["at"])
        seen[key] = seen.get(key, -1) + 1
        rng = np.random.default_rng(zlib.crc32(("%s|%d" % (key, seen[key])).encode()))     # adding a cue changes no other
        if c["pan"] and "pan" in params:
            opts["pan"] = c["pan"]
        got = sounds.get(c["sound"], rng, opts)
        if got is None:
            continue
        x, synthetic = got
        own = {o for o in ("rate", "fade", "pan") if synthetic and o in params}       # options the sound takes itself
        if c.get("rate") and "rate" not in own:
            x = signal.resample_poly(x, 100, int(round(100 * c["rate"])), axis=0)
        if c.get("offset"):
            x = x[int(c["offset"] * RATE):]
        if c.get("cut"):
            x = x[: int(c["cut"] * RATE)]
        if c.get("fade") and "fade" not in own:
            f = min(len(x), int(c["fade"] * RATE))
            x = x.copy()
            x[-f:] *= np.linspace(1, 0, f) if x.ndim == 1 else np.linspace(1, 0, f)[:, None]
        if c.get("lp"):
            x = synth.filt(x, "low", c["lp"])
        if synthetic and len(x):
            f = min(len(x), int(FADE_OUT * RATE))
            edge = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, f))
            x = x.copy()
            x[-f:] *= edge if x.ndim == 1 else edge[:, None]
        at = c["at"] - (len(x) / RATE if c.get("end") else 0)
        if not quiet:
            lint(c, x, synthetic, params, at, n, own)
        g = 10 ** (c["db"] / 20)
        pan = 0.0 if "pan" in own else c["pan"]
        x = dsp.pan(x * g, pan) if x.ndim == 1 else x * g * np.array([min(1, 1 - pan), min(1, 1 + pan)])
        dsp.put(dry, x, at)
        if synthetic:
            dsp.put(small, x * 10 ** (UI_SEND / 20), at)
        if c.get("verb") is not None:
            dsp.put(hall, x * 10 ** (c["verb"] / 20), at)
    return dry, small, hall


def wet(dry, small, hall):
    out = dry.copy()
    if small.any():
        out += signal.oaconvolve(small, dsp.room(0.7), axes=0)[: len(out)]
    if hall.any():
        out += signal.oaconvolve(hall, dsp.room(1.5), axes=0)[: len(out)]
    return out


def heard(cues, sounds, music):
    """Every cue on its own (its room included) against the music under it, over its first 4 s at most: its loudest
    50 ms against the music's median there (K-weighted). Prints SFX and BURIED."""
    w, over, low = int(0.05 * RATE), [], []
    for c in cues:
        x = wet(*build([c], len(music), sounds, quiet=True))
        a = int(max(0.0, c["at"]) * RATE)
        x = x[a:a + int(4.0 * RATE)]
        on = np.flatnonzero(np.abs(x).max(axis=1) > 1e-5)
        if len(on) == 0 or len(music) - a < w:
            continue
        end = max(on[-1] + 1, w)
        db = dsp.windows(x[:end], w).max() - np.median(dsp.windows(music[a:a + end], w))
        over.append(db)
        if db < HEARD:
            low.append("%.2f %s %+.1f" % (c["at"], c["sound"], db))
    if over:
        over = np.array(over)
        print("SFX over the music: median %+.1f dB; %d%% of the cues over it, %d%% by 6 dB or more"
              % (np.median(over), 100 * np.mean(over >= HEARD), 100 * np.mean(over >= 6)))
    if low:
        print("BURIED %d cues: %s" % (len(low), "; ".join(low)))


# ---- the master ------------------------------------------------------------------------------------------------

def write_float(path, x):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", path],
                   input=x.astype("<f4").tobytes(), check=True)


def loudness(path):
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", log)[-1])


def master(voice, sfx, music, out):
    """The voice through the compressor, the sum to TARGET LUFS, true peaks under CEILING (limited at four times
    the rate)."""
    with tempfile.TemporaryDirectory() as tmp:
        paths = [os.path.join(tmp, n + ".wav") for n in ("voice", "sfx", "music")]
        for p, x in zip(paths, (np.stack([voice, voice], axis=1), sfx, music)):
            write_float(p, x)
        ins = sum((["-i", p] for p in paths), [])
        chain = "[0:a]%s[v];[v][1:a][2:a]amix=inputs=3:normalize=0" % COMPRESSOR
        log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *ins, "-filter_complex", chain + ",ebur128", "-f", "null", "-"],
                             capture_output=True, text=True).stderr
        gain = TARGET - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1])
        for latency in (":latency=1", ""):          # latency=1 (ffmpeg 6+) removes the limiter's delay
            limiter = (",volume=%.2fdB,aresample=%d,alimiter=limit=%.1fdB:attack=5:release=60:level=false%s,aresample=%d"
                       % (gain, 4 * RATE, CEILING, latency, RATE))
            done = subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", chain + limiter, "-c:a", "pcm_s24le",
                                   "-ar", str(RATE), out])
            if done.returncode == 0:
                break
        else:
            raise SystemExit("ffmpeg could not master the mix")
    return gain


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("edit", help="a short's edit.py")
    ap.add_argument("--stems", action="store_true", help="also write the voice, the effects and the music on their own")
    a = ap.parse_args()
    folder = os.path.dirname(os.path.abspath(a.edit))
    edit = load_edit(a.edit)
    n = int(edit["END"] * RATE)
    voice, gaps, what = voice_track(edit, folder, n)
    print("VOICE %s, set to %.0f LUFS; %d pauses of %.0f s or more" % (what, VOICE_REF, len(gaps), PAUSE))
    sounds = Sounds(folder)
    cues = edit.get("CUES", [])
    sfx = wet(*build(cues, n, sounds))
    music = np.zeros((n, 2))
    if edit.get("MUSIC"):
        music = score.looped(edit["MUSIC"], edit["END"], gaps)
        music = np.pad(music, ((0, max(0, n - len(music))), (0, 0)))[:n]
        level = dsp.windows(music)
        ref = np.percentile(dsp.windows(np.stack([voice, voice], axis=1)), 80) if voice.any() else -20.0
        music *= 10 ** ((ref + edit.get("LEVEL", LEVEL) - np.median(level[level > level.max() - 50])) / 20)
        heard(cues, sounds, music)
    os.makedirs(os.path.join(folder, "out"), exist_ok=True)
    out = os.path.join(folder, "out", "mix.wav")
    gain = master(voice, sfx, music, out)
    loud, peak = loudness(out)
    if sounds.missing:
        print("MISSING (no sfx/ file, no synthetic sound): %s" % ", ".join(sorted(sounds.missing)))
    if sounds.used:
        print("recorded: %s" % ", ".join(sorted(sounds.used)))
    print("%s  %d cues, master gain %+.1f dB, %.1f LUFS, true peak %.1f dBFS" % (os.path.relpath(out), len(cues), gain, loud, peak))
    if voice.any() and music.any():
        w = dsp.windows(decode(out))
        print("quietest windows %+.1f dB against the voice" % (np.percentile(w, 5) - np.percentile(w, 80)))
    if a.stems:
        for name, x in (("voice", np.stack([voice, voice], axis=1)), ("sfx", sfx), ("music", music)):
            dsp.write(os.path.join(folder, "out", name + ".wav"), x / max(1.0, np.abs(x).max()))


if __name__ == "__main__":
    main()
