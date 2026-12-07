"""Sound effects built from noise and sine waves: nothing recorded, nothing to license.

  python3 sound/synth.py --list                                         every sound, its options and what it is
  uv run --with numpy --with scipy python sound/synth.py out/sfx         every sound as a WAV
  uv run --with numpy --with scipy python sound/synth.py out/sfx whoosh "papercut" "step:surface='wood'"
                                                                         only these, options after a colon

Every sound is a function sound(rng, **options) that returns a float array at RATE, mono (n,) or stereo (n, 2),
peaking at 1.0; the cue that places it sets the level (music/mix.py). Its docstring comes first: one or two
sentences that say what it is and what it should sound like (what is struck, what material, what rings after).
The code is written from that description, and when it sounds wrong, fix the description first, then the code.

Pitch and timbre vary a little with the random generator, so a sound repeated in a row does not sound like a
machine. The sounds of graphics have hardly any pitch, so the music does not clash with them. There are no room
tones or background sounds: only events you see on screen make a sound.
"""
import ast
import os
import sys
import wave

if __name__ == "__main__" and sys.argv[1:] == ["--list"]:
    tree = ast.parse(open(__file__, encoding="utf8").read())
    defs = {f.name: f for f in tree.body if isinstance(f, ast.FunctionDef)}
    table = next(n.value for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == "SOUNDS")
    for key in table.keywords:
        f = defs[key.value.id]
        args = f.args.args[1:]          # after rng
        given = [None] * (len(args) - len(f.args.defaults)) + f.args.defaults
        opts = ", ".join(a.arg + ("" if d is None else "=" + ast.unparse(d)) for a, d in zip(args, given))
        doc = " ".join((ast.get_docstring(f) or "").split())
        doc = doc[:doc.find(". ") + 1] if ". " in doc else doc
        print("%s(%s)  %s" % (key.arg, opts, doc[:110] + ("..." if len(doc) > 110 else "")))
    sys.exit()

import numpy as np  # noqa: E402
from scipy import signal  # noqa: E402

RATE = 48000


# ---- building blocks --------------------------------------------------------------------------------------------


def span(seconds):
    return np.arange(int(round(seconds * RATE))) / RATE


def filt(x, kind, f, order=2):
    return signal.sosfilt(signal.butter(order, f, btype=kind, fs=RATE, output="sos"), x, axis=0)


def norm(x):
    peak = np.max(np.abs(x))
    return x / peak if peak > 0 else x


def pink(rng, n, channels=1):
    """Pink noise (the -3 dB/octave filter from J. O. Smith, Spectral Audio Signal Processing), each channel on its own."""
    white = rng.standard_normal((n, channels))
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    a = [1, -2.494956002, 2.017265875, -0.522189400]
    out = signal.lfilter(b, a, white, axis=0)
    return out[:, 0] if channels == 1 else out


def sweep(noise, centre, width=0.42):
    """Noise through a band that moves: centre is the band's middle in Hz for every sample. A bank of third-octave
    bands, each weighted by its distance (in octaves) from the centre."""
    out = np.zeros_like(noise)
    lc = np.log2(np.asarray(centre))
    if noise.ndim == 2:
        lc = lc[:, None]
    for fc in np.geomspace(90, 12000, 22):
        band = filt(noise, "band", [fc / 1.12, fc * 1.12])
        out += band * np.exp(-0.5 * ((np.log2(fc) - lc) / width) ** 2)
    return out


def room(seconds=1.6, rng=None, pre=0.012):
    """A stereo impulse response: decaying noise that darkens as it fades, -60 dB after `seconds`."""
    rng = rng or np.random.default_rng(7)
    t = span(seconds * 1.15)
    decay = 10 ** (-3 * t / seconds)
    ir = rng.standard_normal((len(t), 2)) * decay[:, None]
    dark = filt(ir, "low", 2400)
    mix = np.clip(t / seconds, 0, 1)[:, None] ** 0.7
    ir = ir * (1 - mix) + dark * mix
    ir[: int(pre * RATE)] = 0
    return ir / np.sqrt((ir ** 2).sum(axis=0))


def ring(t, parts, rng):
    """Decaying resonances [(Hz, level, decay seconds)], each a little off."""
    return sum(a * np.sin(2 * np.pi * f * rng.uniform(0.97, 1.03) * t) * np.exp(-t / d) for f, a, d in parts)


def put(out, x, at, gain=1.0):
    i = int(at * RATE)
    x = x[: max(0, len(out) - i)]
    out[i:i + len(x)] += gain * x


def modes(x, parts):
    """x through decaying resonators [(Hz, level, decay seconds)]: an impulse in rings out at `level` in each."""
    out = np.zeros_like(x)
    for f, a, d in parts:
        r, w = np.exp(-1 / (d * RATE)), 2 * np.pi * f / RATE
        out += a * signal.lfilter([np.sin(w)], [1, -2 * r * np.cos(w), r * r], x, axis=0)
    return out


def pan_across(x, pan):
    """A mono sound placed sample by sample between left (-1) and right (+1)."""
    theta = (np.clip(pan, -1, 1) + 1) * np.pi / 4
    return np.stack([x * np.cos(theta), x * np.sin(theta)], axis=1) * np.sqrt(2)


def bubbles(rng, n, seconds, low=500.0, high=1800.0):
    """n small bubbles spread over `seconds`: each a short sine that rises a little as it dies."""
    out = np.zeros(int((seconds + 0.12) * RATE))
    for _ in range(n):
        f = np.exp(rng.uniform(np.log(low), np.log(high)))
        d = rng.uniform(0.006, 0.02)
        s = span(5 * d)
        b = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.5 * s / s[-1])) / RATE) * np.exp(-s / d) * (1 - np.exp(-s / 0.0006))
        put(out, b, rng.uniform(0, seconds), rng.uniform(0.3, 1.0))
    return out


# ---- graphics and transitions: hardly any pitch, so they never clash with the music ----------------------------


def pop(rng, pitch=1.0):
    """Something appears: a soft, round drop, like a felt mallet."""
    t = span(0.16)
    f0 = 560 * pitch * rng.uniform(0.95, 1.05)
    f = f0 * (0.58 + 0.42 * np.exp(-t / 0.014))
    ph = 2 * np.pi * np.cumsum(f) / RATE
    env = (1 - np.exp(-t / 0.0012)) * np.exp(-t / 0.036)
    x = np.sin(ph) * env + 0.14 * np.sin(2 * ph) * env * np.exp(-t / 0.02)
    x += filt(rng.standard_normal(len(t)), "high", 2500) * np.exp(-t / 0.001) * 0.04
    return norm(filt(x, "low", 6500))


def tick(rng, pitch=1.0):
    """The needle of the gauge steps, the clock ring jumps: a small mechanical detent."""
    t = span(0.07)
    burst = filt(rng.standard_normal(len(t)), "band", [1800, 6000]) * np.exp(-t / 0.0014)
    ring = np.sin(2 * np.pi * 1550 * pitch * rng.uniform(0.97, 1.03) * t) * np.exp(-t / 0.006) * 0.4
    body = np.sin(2 * np.pi * 210 * pitch * t) * (1 - np.exp(-t / 0.0008)) * np.exp(-t / 0.011) * 0.35
    return norm(burst + ring + body)


def swipe(rng, seconds=0.24, up=True):
    """A card or label slides in: air over paper."""
    t = span(seconds)
    u = t / seconds
    centre = np.geomspace(900, 3400, len(t))
    if not up:
        centre = centre[::-1]
    env = np.where(u < 0.72, np.sin(np.pi / 2 * u / 0.72) ** 2, np.cos(np.pi / 2 * (u - 0.72) / 0.28) ** 2)
    grit = 1 + 0.3 * filt(rng.standard_normal(len(t)), "low", 70) / 0.08
    x = sweep(pink(rng, len(t), 2), centre) * (env * np.clip(grit, 0.4, 1.6))[:, None]
    return norm(x)


def whoosh(rng, seconds=0.5, up=True, low=200.0, high=1500.0):
    """Something grows, moves or opens: a band of noise that rises and falls, moving a little across."""
    t = span(seconds)
    u = t / seconds
    peak = 0.64 if up else 0.32
    rise = np.clip(u / peak, 0, 1)
    fall = np.clip((u - peak) / (1 - peak), 0, 1)
    env = np.where(u < peak, np.sin(np.pi / 2 * rise) ** 2, np.cos(np.pi / 2 * fall) ** 2)
    centre = low * (high / low) ** np.where(u < peak, rise, 1 - 0.55 * fall)
    if not up:
        centre = high * (low / high) ** np.where(u < peak, rise * 0.3, 0.3 + 0.7 * fall)
    x = sweep(pink(rng, len(t), 2), centre) * env[:, None]
    pan = np.linspace(-0.35, 0.35, len(t))
    x[:, 0] *= np.cos((pan + 1) * np.pi / 4) * np.sqrt(2)
    x[:, 1] *= np.sin((pan + 1) * np.pi / 4) * np.sqrt(2)
    sub = np.sin(2 * np.pi * np.cumsum(50 + 35 * env) / RATE) * env * 0.12
    return norm(x + sub[:, None])


def rise(rng, seconds=0.6):
    """Air drawn in before a reveal; ends sharp, on the cue's end."""
    t = span(seconds)
    u = t / seconds
    x = sweep(pink(rng, len(t), 2), np.geomspace(500, 7000, len(t))) * (u ** 2.4)[:, None]
    x[-int(0.006 * RATE):] *= np.linspace(1, 0, int(0.006 * RATE))[:, None]
    return norm(x)


def thump(rng, pitch=1.0):
    """A word lands: low, felt more than heard, with a little grit so phone speakers carry it."""
    t = span(0.9)
    f = 46 * pitch + 64 * pitch * np.exp(-t / 0.035)
    env = (1 - np.exp(-t / 0.002)) * np.exp(-t / 0.2)
    x = np.tanh(1.8 * np.sin(2 * np.pi * np.cumsum(f) / RATE) * env) / np.tanh(1.8)
    x += filt(rng.standard_normal(len(t)), "low", 1300) * np.exp(-t / 0.005) * 0.12
    return norm(filt(x, "low", 4000))


def glow(rng, seconds=1.0, pitch=1.0, bright=1.0):
    """A light comes on softly (the brain, a spot in it): a warm low bloom that swells and settles, a breath of air
    rising with it and a faint beating shimmer above; nothing struck. pitch 1.0 rests on D (D3), so it sits in the
    music's D minor and D major; 0.75 is the A below."""
    t = span(seconds)
    u = t / seconds
    env = (1 - np.exp(-t / (0.14 * seconds))) * np.exp(-np.clip(t - 0.3 * seconds, 0, None) / (0.3 * seconds))
    env *= 0.5 + 0.5 * np.cos(np.pi * np.clip((u - 0.7) / 0.3, 0, 1))
    f = 146.83 * pitch
    body = sum(a * np.sin(2 * np.pi * f * r * (1 + rng.uniform(-0.002, 0.002)) * t + rng.uniform(0, 2 * np.pi))
               for r, a in ((0.5, 0.7), (1.0, 1.0), (2.0, 0.22)))
    shimmer = sum(np.sin(2 * np.pi * (3 * f + d) * t + rng.uniform(0, 2 * np.pi)) for d in (-1.3, 1.3)) * 0.05 * bright
    shimmer *= np.clip(u / 0.35, 0, 1)
    air = sweep(pink(rng, len(t), 2), np.geomspace(450, 450 + 2200 * bright, len(t)), 0.6)
    x = (body + shimmer)[:, None] + 0.3 * air / np.abs(air).max()
    return norm(filt(x * env[:, None], "high", 40))


def spark(rng, seconds=0.65, travel=(-0.4, 0.4)):
    """A thread of light grows across the picture: a fine sizzle of tiny sparks at its tip that travels from one
    side to the other and thins out as it arrives, over a thin breath of air that rises with it."""
    t = span(seconds)
    u = t / seconds
    density = 0.012 * np.sin(np.pi * np.clip(u / 0.92, 0, 1)) ** 0.6
    hits = (rng.random(len(t)) < density) * rng.standard_normal(len(t)) * (0.4 + rng.pareto(3.0, len(t)))
    sizzle = filt(hits, "band", [2800, 11000]) + 0.3 * filt(hits, "band", [900, 2800])
    air = sweep(pink(rng, len(t), 1)[:, None], np.geomspace(1200, 5200, len(t)), 0.5)[:, 0]
    env = np.clip(u / 0.06, 0, 1) * (0.5 + 0.5 * np.cos(np.pi * np.clip((u - 0.8) / 0.2, 0, 1)))
    x = (sizzle / max(np.abs(sizzle).max(), 1e-9) + 0.18 * air / np.abs(air).max() * np.sin(np.pi * u)) * env
    return norm(pan_across(x, np.linspace(*travel, len(t))))


def glint(rng, seconds=1.4, pitch=1.0):
    """A piece of glass catches the light: nothing struck, a high shimmer that blooms and fades, a few bright
    sparkles at its peak. Its notes are D, A, D and F# (D6 and up at pitch 1.0), so it sits in the music's D major."""
    t = span(seconds)
    env = (1 - np.exp(-t / 0.05)) * np.exp(-t / (0.28 * seconds))
    sides = [np.zeros(len(t)), np.zeros(len(t))]
    for k, (f, a) in enumerate(((1174.66, 1.0), (1760.0, 0.55), (2349.32, 0.4), (2959.96, 0.28))):
        for s, beat in enumerate((-0.9, 1.1)):
            sides[(k + s) % 2] += a * np.sin(2 * np.pi * (f * pitch + beat) * t + rng.uniform(0, 2 * np.pi))
    density = 0.004 * np.exp(-((t - 0.12) / 0.09) ** 2)
    hits = (rng.random((len(t), 2)) < density[:, None]) * rng.standard_normal((len(t), 2))
    sparkle = filt(hits, "high", 6500)
    x = np.stack(sides, axis=1) / 2.2 * env[:, None] + 0.5 * sparkle / max(np.abs(sparkle).max(), 1e-9)
    return norm(x)


def zap(rng, seconds=0.45):
    """A jolt of current: a crackling burst that runs off, a bright buzz under it, gone at once."""
    t = span(seconds)
    env = (1 - np.exp(-t / 0.002)) * np.exp(-t / (0.22 * seconds))
    sparks = np.zeros(len(t))
    for _ in range(int(60 * seconds)):
        at = rng.uniform(0, seconds * 0.8)
        i = int(at * RATE)
        k = span(0.006)
        burst = rng.standard_normal(len(k)) * np.exp(-k / 0.0012)
        sparks[i:i + len(k)] += burst[: len(sparks) - i] * np.exp(-at / (0.3 * seconds))
    sparks = filt(sparks, "high", 1800)
    bph = 2 * np.pi * np.cumsum(np.full(len(t), 240.0) * (1 + 0.3 * np.exp(-t / 0.05))) / RATE
    buzz_ = np.sign(np.sin(bph)) * 0.5 + np.sin(3 * bph) * 0.2
    x = sparks / np.abs(sparks).max() + 0.35 * filt(buzz_, "band", [300, 4000])
    return norm(x * env)


# ---- foley: things that are hit, moved, torn -------------------------------------------------------------------


SURFACES = dict(        # crack band top, thud Hz, thud decay, resonances of the floor
    street=(5200, 110, 0.022, ()),
    wood=(3800, 150, 0.03, ((185, 0.5, 0.06), (420, 0.35, 0.035), (790, 0.18, 0.02))),
    tile=(8000, 140, 0.016, ((1350, 0.22, 0.012), (2650, 0.14, 0.008))),
    carpet=(1300, 85, 0.035, ()),       # thick carpet: no click, a soft low press
    grass=(1700, 90, 0.03, ()),         # a lawn at night: a soft press and the blades brushing the shoe
)


def step(rng, surface="street", weight=1.0):
    """A footstep in leather shoes: the heel, then the sole a moment later."""
    bright, body, decay, floor = SURFACES[surface]
    t = span(0.3)

    def strike(level, delay, sharp):
        u = t[: len(t) - int(delay * RATE)]
        x = filt(rng.standard_normal(len(u)), "band", [300, bright]) * np.exp(-u / sharp) * 0.7
        x += np.sin(2 * np.pi * body * rng.uniform(0.9, 1.1) * u) * np.exp(-u / decay) * (1 - np.exp(-u / 0.0012))
        x += ring(u, floor, rng) * (1 - np.exp(-u / 0.0008))
        out = np.zeros(len(t))
        out[len(t) - len(u):] = x * level
        return out

    x = strike(weight, 0, 0.003) + strike(0.5 * weight * rng.uniform(0.7, 1.1), rng.uniform(0.045, 0.07), 0.006)
    if surface == "street":
        x += filt(rng.standard_normal(len(t)), "high", 2500) * np.exp(-t / 0.02) * 0.05
    if surface == "grass":
        swish = filt(rng.standard_normal(len(t)), "band", [1800, 7000]) * np.sin(np.pi * np.clip(t / 0.12, 0, 1)) * np.exp(-t / 0.05)
        x += 0.25 * swish
    return norm(filt(x, "low", 9000))


def armorstep(rng, weight=1.0):
    """A heavy step in a suit of armour: a boot's deep thud on sawdust and boards, the steel plates
    jangling against each other as the weight lands."""
    t = span(0.55)
    thud_ = np.sin(2 * np.pi * np.cumsum(70 + 80 * np.exp(-t / 0.012)) / RATE) * (1 - np.exp(-t / 0.002)) * np.exp(-t / (0.07 * weight))
    dust = filt(pink(rng, len(t), 1).reshape(-1), "band", [200, 2000]) * np.exp(-t / 0.03)
    jangle = np.zeros(len(t))
    for d in np.sort(rng.uniform(0.01, 0.09, 5)):
        tick_ = filt(rng.standard_normal(len(t)), "band", [2000, 7000]) * np.exp(-np.clip(t - d, 0, None) / 0.002) * (t > d)
        jangle += modes(tick_, [(rng.uniform(1800, 2600), 0.6, 0.05), (rng.uniform(3500, 4800), 0.4, 0.035)])
    x = norm(thud_) + 0.35 * norm(dust) + 0.45 * norm(jangle)
    return norm(filt(x, "high", 35))


def cloth(rng, seconds=0.28, soft=False):
    """A heavy wool coat moves (soft: a felt hat is touched)."""
    t = span(seconds)
    u = t / seconds
    env = np.sin(np.pi * u) ** 1.5 * np.exp(-u * 1.2)
    flutter = np.abs(filt(rng.standard_normal(len(t)), "low", 60))
    x = filt(rng.standard_normal(len(t)), "band", [250, 2200 if soft else 3200]) * (0.4 + flutter / flutter.max())
    fibres = (rng.random(len(t)) < 0.004) * rng.standard_normal(len(t))
    x += filt(fibres, "band", [1500, 6000]) * (0.2 if soft else 0.8)
    return norm(x * env)


def scuff(rng, seconds=0.17):
    """A sole catches and scrapes."""
    t = span(seconds)
    stick = np.abs(filt((rng.random(len(t)) < 0.03).astype(float), "low", 4000))
    x = filt(rng.standard_normal(len(t)), "band", [700, 6500]) * (0.5 + 3 * stick / (stick.max() + 1e-9))
    return norm(x * (1 - np.exp(-t / 0.004)) * np.exp(-3 * t / seconds))


def knock(rng):
    """A plastic basket knocks into a stack of paper rolls."""
    t = span(0.5)
    x = ring(t, ((310, 0.6, 0.05), (720, 0.4, 0.03), (1450, 0.2, 0.015)), rng) * (1 - np.exp(-t / 0.001))
    x += filt(rng.standard_normal(len(t)), "band", [400, 4000]) * np.exp(-t / 0.006) * 0.5
    x += filt(rng.standard_normal(len(t)), "band", [1500, 7000]) * np.sin(np.pi * np.clip(t / 0.25, 0, 1)) * 0.12
    return norm(x)


def crinkle(rng, seconds=0.5):
    """Paper in the hands: a roll is picked up."""
    t = span(seconds)
    clicks = (rng.random(len(t)) < 0.006) * rng.standard_normal(len(t))
    x = filt(clicks, "band", [2000, 9000]) + filt(rng.standard_normal(len(t)), "band", [800, 4000]) * 0.15
    return norm(x * np.sin(np.pi * t / seconds) ** 0.7)


def rustle(rng, seconds=0.5):
    """Small paws shift in wood shavings: a light dry scratching that swells and settles."""
    t = span(seconds)
    u = t / seconds
    grains = (rng.random(len(t)) < 0.02 * np.sin(np.pi * u) ** 0.7) * rng.standard_normal(len(t))
    x = filt(grains, "band", [1500, 9000]) + 0.15 * filt(pink(rng, len(t), 1), "band", [800, 4000]) * np.sin(np.pi * u)
    return norm(x)


def creak(rng, seconds=0.35):
    """A wooden chair creaks: stick and slip, through the resonances of the wood."""
    t = span(seconds)
    u = t / seconds
    phase = np.cumsum(rng.uniform(35, 70) * (1 + 0.5 * np.sin(np.pi * u))) / RATE
    x = filt((np.diff(np.floor(phase), prepend=0) > 0).astype(float), "band", [300, 2500])
    out = np.zeros_like(x)
    for f, a, d in ((420, 1.0, 0.03), (980, 0.5, 0.02), (1700, 0.3, 0.01)):
        r = np.exp(-1 / (d * RATE))
        out += a * signal.lfilter([1 - r], [1, -2 * r * np.cos(2 * np.pi * f / RATE), r * r], x)
    return norm(out * np.sin(np.pi * u) ** 0.6)


def clank(rng, pitch=1.0):
    """The tin hatch of a toy rocket shuts or opens: a short, hollow knock of thin sheet metal."""
    t = span(0.35)
    x = ring(t, ((480 * pitch, 0.7, 0.06), (1130 * pitch, 0.5, 0.035), (2420 * pitch, 0.3, 0.02),
                 (3900 * pitch, 0.15, 0.01)), rng) * (1 - np.exp(-t / 0.0006))
    x += filt(rng.standard_normal(len(t)), "band", [800, 6000]) * np.exp(-t / 0.004) * 0.5
    return norm(x)


PORCELAIN = ((2650, 1.0, 0.05), (4380, 0.6, 0.035), (6900, 0.35, 0.02), (9800, 0.15, 0.012))    # a plate's modes


def clink(rng, pitch=1.0, soft=0.0):
    """Tines or a spoon touch a porcelain plate: a small bright click of metal on glaze and the plate's
    short ring under it, muffled by the food and the cloth; soft (0..1) takes more of its edge away."""
    t = span(0.3)
    tick_ = filt(rng.standard_normal(len(t)), "band", [3000, 11000]) * np.exp(-t / 0.0006)
    x = 0.6 * tick_ + ring(t, tuple((f * pitch, a, d * (1 - 0.5 * soft)) for f, a, d in PORCELAIN), rng) * (1 - np.exp(-t / 0.0003))
    x += 0.3 * ring(t, ((5200 * pitch, 0.5, 0.01), (7700 * pitch, 0.3, 0.006)), rng)        # the fork's own tines
    return norm(filt(x, "low", 12000 - 6000 * soft))


def snap(rng, pitch=1.0):
    """A thin hot wire parts: a dry, tiny tick and a short high ping of the two ends springing back."""
    t = span(0.3)
    tick_ = filt(rng.standard_normal(len(t)), "band", [3000, 11000]) * np.exp(-t / 0.0009)
    ping = ring(t, ((6100 * pitch, 0.5, 0.03), (8800 * pitch, 0.3, 0.015), (3300 * pitch, 0.25, 0.04)), rng)
    return norm(tick_ + 0.35 * ping * (1 - np.exp(-t / 0.0003)))


def catch(rng):
    """The ball of the game arrives: a short low bump."""
    t = span(0.13)
    f = 300 * (0.8 + 0.2 * np.exp(-t / 0.012))
    ph = 2 * np.pi * np.cumsum(f) / RATE
    x = (np.sin(ph) + 0.2 * np.sin(2 * ph)) * (1 - np.exp(-t / 0.001)) * np.exp(-t / 0.03)
    return norm(x)


def pat(rng):
    """Hands dusted off against each other: a soft clap of palms, a dry rub of skin after it."""
    t = span(0.16)
    clap = filt(rng.standard_normal(len(t)), "band", [600, 4200]) * np.exp(-t / 0.006)
    thump = np.sin(2 * np.pi * rng.uniform(150, 190) * t) * np.exp(-t / 0.012) * 0.4
    rub = filt(rng.standard_normal(len(t)), "band", [2500, 8000]) * np.sin(np.pi * t / 0.16) * 0.12
    return norm((clap + thump) * (1 - np.exp(-t / 0.0008)) + rub)


def applause(rng, people=2, seconds=1.4, rate=4.2):
    """A few people clapping: each at its own tempo (`rate` claps a second), palms a little different,
    left and right of the middle."""
    t = span(seconds + 0.2)
    n = len(t)
    out = np.zeros((n, 2))
    for p in range(people):
        pan = -0.5 + p / max(people - 1, 1)
        r = rate * rng.uniform(0.85, 1.15)
        tone = rng.uniform(0.85, 1.15)
        at = rng.uniform(0, 0.1)
        while at < seconds:
            i = int(at * RATE)
            m = min(n - i, int(0.12 * RATE))
            tt = np.arange(m) / RATE
            c = filt(rng.standard_normal(m), "band", [700 * tone, 5000 * tone]) * np.exp(-tt / 0.007)
            c += np.sin(2 * np.pi * 170 * tone * tt) * np.exp(-tt / 0.01) * 0.4
            c *= rng.uniform(0.6, 1.0)
            out[i:i + m, 0] += c * (1 - pan) / 2
            out[i:i + m, 1] += c * (1 + pan) / 2
            at += 1 / r * rng.uniform(0.92, 1.08)
    return norm(out)


def papercut(rng, seconds=0.22):
    """The edge of a sheet of paper slides across a fingertip: a quick, dry, thin zip of fibres
    over skin, rising a little as it goes, a faint tick where it catches."""
    t = span(seconds)
    u = t / seconds
    grain_ = filt(rng.standard_normal(len(t)), "band", [3500, 11000]) * (1 + 0.6 * np.sign(np.sin(2 * np.pi * 180 * t * (1 + u))))
    env = np.clip(t / 0.02, 0, 1) * np.clip((seconds - t) / 0.05, 0, 1) * (0.5 + 0.5 * u)
    tick_ = filt(rng.standard_normal(len(t)), "band", [2000, 6000]) * np.exp(-np.clip(t - 0.6 * seconds, 0, None) / 0.002) * (t > 0.6 * seconds)
    return norm(filt(norm(grain_ * env) + 0.4 * norm(tick_), "high", 1200))


def tear(rng, seconds=0.6, rate=1.0):
    """An envelope torn open: stiff paper giving in a run of dry, crackling rips, faster and brighter
    as the tear speeds up, a last flick as the flap comes free."""
    t = span(seconds)
    u = t / seconds
    x = np.zeros(len(t))
    k = 0.0
    while k < seconds * 0.92:
        d = k
        level = rng.uniform(0.4, 1.0) * (0.6 + 0.4 * (k / seconds))
        x += filt(rng.standard_normal(len(t)), "band", [rng.uniform(1200, 2500), rng.uniform(5000, 9000)]) * np.exp(-np.clip(t - d, 0, None) / 0.003) * (t > d) * level
        k += rng.uniform(0.006, 0.02) / (rate * (0.5 + u[min(int(k * RATE), len(u) - 1)]))
    body = filt(pink(rng, len(t), 1).reshape(-1), "band", [300, 2500]) * np.clip(t / 0.05, 0, 1) * np.clip((seconds - t) / 0.1, 0, 1)
    flick_ = filt(rng.standard_normal(len(t)), "band", [1000, 5000]) * np.exp(-np.clip(t - 0.95 * seconds, 0, None) / 0.004) * (t > 0.95 * seconds)
    return norm(filt(norm(x) + 0.25 * norm(body) + 0.4 * norm(flick_), "high", 300))


def slice(rng, seconds=0.5):
    """A blade goes into skin and out: a fast swish of air that falls as the edge comes down, a soft wet
    give where it meets the skin, the steel ringing faintly after; nothing gory."""
    t = span(seconds)
    u = t / seconds
    hit = 0.32
    env = np.clip(u / hit, 0, 1) ** 2 * np.exp(-np.clip(u - hit, 0, None) / 0.12)
    centre = 5200 * (1800 / 5200) ** np.clip(u / hit, 0, 1)
    air = sweep(pink(rng, len(t), 2), centre, 0.55)
    give = np.exp(-np.clip(u - hit, 0, None) * seconds / 0.05) * (u >= hit)
    wet = filt(pink(rng, len(t), 1), "band", [350, 1800]).reshape(-1) * give
    ring = np.sin(2 * np.pi * 3150 * t) * 0.6 + np.sin(2 * np.pi * 4720 * t) * 0.4
    ring *= (u >= hit) * np.exp(-np.clip(u - hit, 0, None) * seconds / 0.18)
    x = air / np.abs(air).max() * env[:, None]
    x += (0.55 * wet / max(np.abs(wet).max(), 1e-9) + 0.06 * ring)[:, None]
    return norm(filt(x, "high", 120))


def squelch(rng, seconds=0.7):
    """A pimple bursts: a tight wet pop, then thick pus welling out, a few slow bubbles in it."""
    t = span(seconds)
    pop_t = np.clip(t, 0, 0.06)
    pop_f = 950 * (0.32 + 0.68 * np.exp(-pop_t / 0.012))
    popx = np.sin(2 * np.pi * np.cumsum(pop_f) / RATE) * (1 - np.exp(-t / 0.0008)) * np.exp(-t / 0.022)
    burst = filt(rng.standard_normal(len(t)), "band", [900, 5000]) * np.exp(-t / 0.0025) * 0.6
    u = np.clip((t - 0.03) / (seconds - 0.03), 0, 1)
    goo = filt(pink(rng, len(t), 1), "band", [250, 1400]) * np.sin(np.pi * u) ** 1.5 * np.exp(-u / 0.6)
    b = bubbles(rng, 7, seconds, 260.0, 700.0)[:len(t)]
    x = popx + burst + 0.45 * goo / max(np.abs(goo).max(), 1e-9) + 0.35 * b / max(np.abs(b).max(), 1e-9) * (t > 0.08)
    return norm(filt(x, "low", 6000))


def strike(rng, pitch=1.0, boss=0.6):
    """A bronze point strikes a lacquered wooden shield: a hard bright tick of metal on metal, the
    shield's hollow wooden boom under it and, by `boss`, the bronze boss ringing a short moment."""
    t = span(0.9)
    n = len(t)
    k = np.zeros(n)
    k[0] = 1.0
    tick_ = filt(rng.standard_normal(n), "band", [2500, 12000]) * np.exp(-t / 0.0015)
    shield = modes(k, [(f * pitch * rng.uniform(0.97, 1.03), a, d) for f, a, d in ((150, 1.0, 0.07), (330, 0.7, 0.045), (720, 0.45, 0.025), (1500, 0.2, 0.01))])
    ring_ = modes(k, [(f * pitch * rng.uniform(0.99, 1.01), a, d) for f, a, d in ((1870, 0.6, 0.18), (2950, 0.45, 0.12), (4420, 0.3, 0.08), (6100, 0.15, 0.05))])
    x = (shield / np.abs(shield).max() + 0.6 * tick_ / np.abs(tick_).max() + boss * ring_ / np.abs(ring_).max())
    return norm(x * np.clip((0.9 - t) / 0.2, 0, 1))


def bend(rng, seconds=0.8):
    """A bronze blade buckles against a shield: the hit's clang, then the metal giving: a short,
    tortured squeal that falls in pitch and a dull crumple under it."""
    t = span(seconds)
    n = len(t)
    u = t / seconds
    f = 1350 * (1 - 0.45 * u) * rng.uniform(0.97, 1.03)
    squeal_ = np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.sin(np.pi * np.clip(u * 2.2, 0, 1)) * np.exp(-u * 3)
    squeal_ *= 1 + 0.4 * filt(rng.standard_normal(n), "low", 40)
    grit = filt(rng.standard_normal(n), "band", [400, 3000]) * (rng.random(n) < 0.03) * 3 * np.exp(-u * 4)
    crumple = filt(rng.standard_normal(n), "low", 500) * np.exp(-t / 0.12)
    x = 0.6 * squeal_ + 0.4 * grit + 0.5 * crumple / np.abs(crumple).max()
    return norm(x * np.clip((seconds - t) / 0.15, 0, 1))


def _knuckle(rng, pitch=1.0, big=False):
    """One knuckle cracks: a dry, crisp tick over a short hollow tock of the joint, with a little flesh under it;
    now and then a second, fainter tick a few milliseconds behind (a joint rarely gives in one piece)."""
    t = span(0.35 if big else 0.12)
    tick = filt(rng.standard_normal(len(t)), "band", [1300, 7500]) * np.exp(-t / (0.0011 if big else 0.0007))
    f = rng.uniform(380, 600) * pitch * (0.7 if big else 1.0)
    decay = 0.014 if big else 0.006
    tock = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2.3 * f * t) * np.exp(-t / (decay / 2))) * np.exp(-t / decay)
    flesh = np.sin(2 * np.pi * rng.uniform(120, 160) * pitch * t) * (1 - np.exp(-t / 0.001)) * np.exp(-t / (0.022 if big else 0.010))
    x = tick / np.abs(tick).max() + 0.75 * tock * (1 - np.exp(-t / 0.0003)) + (0.6 if big else 0.25) * flesh
    if big:     # the bones part: a short, low push of air under it
        push = filt(rng.standard_normal(len(t)), "low", 420) * (1 - np.exp(-t / 0.004)) * np.exp(-t / 0.05)
        x += 0.5 * push / np.abs(push).max()
    if rng.random() < 0.35:
        lag = int(rng.uniform(0.004, 0.009) * RATE)
        x[lag:] += rng.uniform(0.25, 0.45) * x[:len(x) - lag]
    return x


def crack(rng, count=1, step=0.08, pitch=1.0, big=False, travel=(0.0, 0.0)):
    """Knuckles crack: `count` joints one after the other, `step` apart, each a little different and
    travelling across the stereo field from `travel[0]` to `travel[1]`; big: the one in close-up, lower and with
    the weight of the bones parting. The cue's second is the first crack."""
    t = span(step * (count - 1) + (0.4 if big else 0.15))
    out = np.zeros((len(t), 2))
    for k in range(count):
        x = _knuckle(rng, pitch * rng.uniform(0.9, 1.12), big)
        pan = float(np.interp(k, [0, max(count - 1, 1)], travel))
        put(out, np.outer(x, [1 - pan, 1 + pan]), k * step + (rng.uniform(-0.008, 0.008) if k else 0.0), rng.uniform(0.75, 1.0))
    return norm(filt(out, "high", 70))


def visor(rng, pitch=1.0):
    """A steel visor slams shut on a knight's helm: a hard bright clang of thick steel with its
    inharmonic ring, the hinge rivets rattling a moment after, a hollow knock of the helm under it."""
    t = span(0.9)
    hit = filt(rng.standard_normal(len(t)), "band", [1500, 9000]) * np.exp(-t / 0.002)
    ring_ = modes(hit, [(f * pitch, a, d) for f, a, d in ((612, 1.0, 0.22), (1487, 0.7, 0.16), (2713, 0.45, 0.1),
                                                          (4155, 0.25, 0.06), (617, 0.6, 0.25))])
    knock = np.sin(2 * np.pi * np.cumsum(150 * pitch + 90 * np.exp(-t / 0.01)) / RATE) * np.exp(-t / 0.04)
    rattle = sum(filt(rng.standard_normal(len(t)), "band", [2500, 8000]) * np.exp(-np.clip(t - d, 0, None) / 0.004) * (t > d) * a
                 for d, a in ((0.045, 0.5), (0.075, 0.35), (0.1, 0.2)))
    x = 0.9 * norm(ring_) + 0.45 * norm(knock) + 0.3 * norm(hit) + 0.35 * rattle
    return norm(filt(x, "high", 60))


def firebreath(rng, seconds=1.1):
    """A fire-eater blows a burst of flame: the spray's hiss catching with a soft thump into a
    roaring, fluttering whoosh of fire that swells and dies, a few crackles in it."""
    t = span(seconds)
    env = np.clip(t / 0.06, 0, 1) * np.exp(-np.clip(t - 0.25, 0, None) / (0.35 * seconds))
    flutter = 1 + 0.45 * filt(rng.standard_normal(len(t)), "low", 18) / 0.08
    roar = filt(pink(rng, len(t), 1).reshape(-1), "band", [90, 1400]) * np.clip(flutter, 0.2, 2.5)
    hiss = filt(rng.standard_normal(len(t)), "band", [3000, 9000]) * np.exp(-t / 0.09)
    catch = np.sin(2 * np.pi * np.cumsum(60 + 70 * np.exp(-t / 0.03)) / RATE) * np.exp(-t / 0.07) * (1 - np.exp(-t / 0.004))
    crack = np.zeros(len(t))
    for d in rng.uniform(0.1, 0.8 * seconds, 9):
        crack += filt(rng.standard_normal(len(t)), "band", [1500, 6000]) * np.exp(-np.clip(t - d, 0, None) / 0.0015) * (t > d) * rng.uniform(0.3, 1)
    x = norm(roar) * env + 0.25 * norm(hiss) + 0.5 * norm(catch) + 0.2 * norm(crack) * env
    return norm(filt(x, "high", 40))


# ---- bodies and voices -----------------------------------------------------------------------------------------


def breath(rng, seconds=1.5, out=False):
    """Air through a throat, close up: a soft, warm, airy rush with a little chest under it, brightening as
    it is drawn in, or (out) a darker sigh that falls away; no whistle."""
    t = span(seconds)
    u = t / seconds
    env = np.clip(t / (0.12 if out else 0.3), 0, 1) * np.clip((seconds - t) / (0.5 if out else 0.3), 0, 1)
    centre = (1300.0 - 650.0 * u) if out else (850.0 + 800.0 * u)
    hiss = sweep(pink(rng, len(t), 2), centre * rng.uniform(0.95, 1.05), 0.9)
    chest = filt(pink(rng, len(t), 2), "band", [160, 620])
    x = hiss / np.abs(hiss).max() + 0.35 * chest / np.abs(chest).max()
    return norm(filt(x * env[:, None], "low", 6500))


def gulp(rng, seconds=0.45):
    """A white blood cell closes round a germ: a soft, rounded swallow, a low bubble that rises and closes,
    very close and small."""
    t = span(seconds)
    u = t / seconds
    f = 380 * rng.uniform(0.92, 1.08) * (1 + 0.9 * u ** 1.5)
    body = np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.sin(np.pi * u) ** 1.5
    air = filt(pink(rng, len(t), 1), "band", [300, 1600]).reshape(-1)
    x = body + 0.18 * air / np.abs(air).max() * np.sin(np.pi * u) ** 2
    return norm(filt(x, "low", 2500))


def snore(rng, seconds=1.2, pitch=1.0):
    """A big man snores: a slow breath in that rattles low in the throat, a soft whistle of breath
    out after it."""
    t = span(seconds)
    u = t / seconds
    inhale = np.clip(u / 0.55, 0, 1) * (u < 0.6) * np.clip((0.6 - u) / 0.06, 0, 1)
    flap = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * np.cumsum(np.full(len(t), 28.0 * pitch)) / RATE))
    rasp_ = filt(pink(rng, len(t), 1).reshape(-1), "band", [80, 900]) * flap * inhale
    out = filt(rng.standard_normal(len(t)), "band", [900, 3500]) * np.clip((u - 0.62) / 0.08, 0, 1) * np.clip((1 - u) / 0.3, 0, 1)
    return norm(filt(norm(rasp_) + 0.25 * norm(out), "high", 50))


def flap(rng, seconds=0.25, pitch=1.0):
    """Soft wet tissue closes on tissue: the soft palate, the epiglottis, the vocal cords: a small, wet,
    rounded snap, nothing hard in it."""
    t = span(seconds)
    f = 520 * pitch * rng.uniform(0.95, 1.05) * (0.55 + 0.45 * np.exp(-t / 0.02))
    body = np.sin(2 * np.pi * np.cumsum(f) / RATE) * (1 - np.exp(-t / 0.0015)) * np.exp(-t / 0.035)
    wet = filt(rng.standard_normal(len(t)), "band", [700 * pitch, 3500 * pitch]) * np.exp(-t / 0.006)
    return norm(filt(body + 0.5 * wet / np.abs(wet).max(), "low", 5000))


def heartbeat(rng, weight=1.0):
    """A heart beats: lub-dub, two soft low knocks felt in the chest, the second shorter and a little
    higher, a dull click at each so phone speakers carry them."""
    t = span(0.62)
    out = np.zeros_like(t)
    for at, f0, amp, dec in ((0.0, 52.0, 1.0, 0.075), (0.19, 66.0, 0.68, 0.055)):
        on = (t >= at).astype(float)
        tt = np.clip(t - at, 0.0, None)
        f = f0 + 34.0 * np.exp(-tt / 0.018)
        body = np.sin(2 * np.pi * np.cumsum(f * on) / RATE) * on * (1 - np.exp(-tt / 0.004)) * np.exp(-tt / dec)
        click = filt(rng.standard_normal(len(t)), "band", [180, 1100]) * on * np.exp(-tt / 0.007)
        out += amp * (body + 0.12 * click / np.abs(click).max())
    return norm(np.tanh(1.6 * weight * norm(out)))


def beat(rng, pitch=1.0):
    """An alarm deep in the head: a heavy, round pulse on low D (D2 at pitch 1.0) that swells and sinks,
    with a dull knock in front and a warm, rough edge so small speakers carry it."""
    t = span(0.9)
    f = 73.42 * pitch * (1 + 0.08 * np.exp(-t / 0.04))
    env = (1 - np.exp(-t / 0.012)) * np.exp(-t / 0.22)
    body = np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f) / RATE) * env) / np.tanh(2.2)
    body += 0.25 * np.sin(2 * np.pi * np.cumsum(2 * f) / RATE) * env ** 2
    knock = filt(rng.standard_normal(len(t)), "low", 900) * np.exp(-t / 0.008) * 0.25
    return norm(filt(body + knock, "low", 3000))


def strain(rng, seconds=1.4, pitch=1.0):
    """A hair stretched to its limit: a thin, taut creak of fibres giving, its stick and slip quickening
    and rising in pitch as the strain grows."""
    t = span(seconds)
    u = t / seconds
    x = np.zeros(len(t))
    phase = np.cumsum(18.0 + 70.0 * u ** 1.6) / RATE
    for i in np.nonzero(np.diff(np.floor(phase)) > 0)[0]:
        f = 1800.0 * pitch * (1.0 + 0.8 * u[i]) * rng.uniform(0.94, 1.06)
        n = min(int(0.012 * RATE), len(t) - i)
        tt = np.arange(n) / RATE
        x[i:i + n] += rng.uniform(0.5, 1.0) * (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * 2.1 * f * tt)) * np.exp(-tt / 0.0025)
    env = np.clip(t / 0.1, 0, 1) * (0.4 + 0.6 * u) * np.clip((seconds - t) / 0.02, 0, 1)
    return norm(filt(x * env, "high", 500))


def _voiced(t, f0, formants, breath=0.06, rng=None, harmonics=14):
    """A voice-like tone: harmonics of f0 (Hz per sample) weighted by formants [(centre Hz per sample, width
    octaves, gain)], with a little breath noise through the same formants."""
    ph = 2 * np.pi * np.cumsum(f0) / RATE
    x = np.zeros(len(t))
    for h in range(1, harmonics + 1):
        fh = h * f0
        w = sum(g * np.exp(-0.5 * (np.log2(fh / fc) / wd) ** 2) for fc, wd, g in formants)
        x += w * np.sin(h * ph) / h ** 0.4
    if rng is not None and breath:
        nz = rng.standard_normal(len(t))
        x += breath * sum(g * filt(nz, "band", [max(80.0, float(np.median(fc)) / 1.4), float(np.median(fc)) * 1.4]) for fc, wd, g in formants)
    return x


def meow(rng, seconds=0.75, pitch=1.0):
    """A cat's grumpy meow: a closed hum that opens into 'mi-aow', the voice rising then sagging, a faint
    rasp in it."""
    t = span(seconds)
    u = t / seconds
    f0 = pitch * (520 + 260 * np.sin(np.pi * np.clip(u / 0.6, 0, 1)) - 160 * np.clip((u - 0.6) / 0.4, 0, 1))
    f0 = f0 * (1 + 0.012 * np.sin(2 * np.pi * 6.5 * t))
    open_ = np.clip(u / 0.25, 0, 1)
    f1 = 600 + 700 * open_ - 450 * np.clip((u - 0.55) / 0.45, 0, 1)
    f2 = 2400 - 900 * np.clip((u - 0.3) / 0.6, 0, 1)
    x = _voiced(t, f0, [(f1 * pitch, 0.45, 1.0), (f2 * pitch, 0.35, 0.45)], breath=0.12, rng=rng, harmonics=16)
    rasp_ = 1 + 0.25 * np.sign(np.sin(2 * np.pi * 38 * t)) * np.clip((u - 0.5) / 0.5, 0, 1)
    env = np.clip(t / 0.05, 0, 1) * np.clip((1 - u) / 0.25, 0, 1) * (0.35 + 0.65 * open_)
    return norm(filt(x * rasp_ * env, "high", 200))


def honk(rng, seconds=0.32, pitch=1.0):
    """A clown's bulb horn: the rubber bulb squeezed, a reedy, nasal brass bleat that bends up as the
    air rushes and sags as it runs out, a squeak of rubber at its start."""
    t = span(seconds)
    u = t / seconds
    f0 = pitch * (370.0 + 40.0 * np.sin(np.pi * np.clip(u / 0.4, 0, 1)) - 60.0 * np.clip((u - 0.6) / 0.4, 0, 1))
    ph = 2 * np.pi * np.cumsum(f0) / RATE
    reed = np.sign(np.sin(ph)) * 0.6 + np.sin(2 * ph) * 0.3 + np.sin(3 * ph + 0.4) * 0.25
    nasal = filt(reed, "band", [900 * pitch, 1500 * pitch]) + 0.7 * filt(reed, "band", [2300 * pitch, 3200 * pitch]) + 0.2 * reed
    squeak = np.sin(2 * np.pi * np.cumsum(1900 + 900 * u) / RATE) * np.exp(-t / 0.015) * 0.3
    env = np.clip(t / 0.015, 0, 1) * np.clip((seconds - t) / 0.06, 0, 1)
    return norm(filt((nasal / np.abs(nasal).max() + squeak) * env, "low", 7000))


SOUNDS = dict(pop=pop, tick=tick, swipe=swipe, whoosh=whoosh, rise=rise, thump=thump, glow=glow, spark=spark,
              glint=glint, zap=zap, step=step, armorstep=armorstep, cloth=cloth, scuff=scuff, knock=knock,
              crinkle=crinkle, rustle=rustle, creak=creak, clank=clank, clink=clink, snap=snap, catch=catch, pat=pat,
              applause=applause, papercut=papercut, tear=tear, slice=slice, squelch=squelch, strike=strike, bend=bend,
              crack=crack, visor=visor, firebreath=firebreath, breath=breath, gulp=gulp, snore=snore, flap=flap,
              heartbeat=heartbeat, beat=beat, strain=strain, meow=meow, honk=honk)


def write(path, x):
    """x (mono or stereo, -1..1) as a 16-bit WAV at RATE."""
    x = x[:, None] if x.ndim == 1 else x
    data = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(data.shape[1])
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())


def make(spec, rng):
    """'name' or 'name:seconds=1.2,up=False' as (name, the sound)."""
    name, _, opts = spec.partition(":")
    if name not in SOUNDS:
        raise SystemExit("no sound %r; python3 sound/synth.py --list shows them all" % name)
    kwargs = {}
    for part in filter(None, opts.split(",")):
        key, _, value = part.partition("=")
        kwargs[key.strip()] = ast.literal_eval(value.strip())
    return name, SOUNDS[name](rng, **kwargs)


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(1)
    specs = sys.argv[2:] or list(SOUNDS)
    for spec in specs:
        name, x = make(spec, rng)
        write(os.path.join(out, name + ".wav"), 0.5 * x)
    print("wrote %d sound%s to %s" % (len(specs), "" if len(specs) == 1 else "s", out))


if __name__ == "__main__":
    main()
