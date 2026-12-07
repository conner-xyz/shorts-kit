"""Small helpers shared by the music and the mix: placing, panning, a hall, gain curves and loudness."""
import wave

import numpy as np
from scipy import signal

RATE = 48000
K_WEIGHT = np.vstack([signal.tf2sos([1.53512485958697, -2.69169618940638, 1.19839281085285],
                                    [1, -1.69065929318241, 0.73248077421585]),
                      signal.tf2sos([1, -2, 1], [1, -1.99004745483398, 0.99007225036621])])    # ITU-R BS.1770, 48 kHz


def filt(x, kind, f, order=2):
    return signal.sosfilt(signal.butter(order, f, btype=kind, fs=RATE, output="sos"), x, axis=0)


def ramp(t, a, b):
    """0 before a, 1 after b, raised cosine between."""
    return 0.5 - 0.5 * np.cos(np.pi * np.clip((t - a) / max(b - a, 1e-6), 0, 1))


def edges(n, attack=0.001, release=0.005):
    """Raised-cosine edges, so nothing clicks."""
    t = np.arange(n) / RATE
    return ramp(t, 0, attack) * (1 - ramp(t, t[-1] - release, t[-1]))


def unit(x):
    return x / max(np.max(np.abs(x)), 1e-12)


def pan(x, p):
    """Mono x panned by constant power, -1 left to +1 right."""
    theta = (np.clip(p, -1, 1) + 1) * np.pi / 4
    return np.stack([x * np.cos(theta), x * np.sin(theta)], axis=1) * np.sqrt(2)


def put(bus, x, at):
    """Add x into bus at `at` seconds, cut at either end."""
    i = int(round(at * RATE))
    if i < 0:
        x, i = x[-i:], 0
    x = x[:max(0, len(bus) - i)]
    bus[i:i + len(x)] += x


def dip(x, f, db, q=0.8):
    """A broad peaking EQ (RBJ): here a dip in the middle of the voice, to leave it room."""
    a = 10 ** (db / 40)
    w = 2 * np.pi * f / RATE
    alpha = np.sin(w) / (2 * q)
    b0, b1, b2 = 1 + alpha * a, -2 * np.cos(w), 1 - alpha * a
    a0, a1, a2 = 1 + alpha / a, -2 * np.cos(w), 1 - alpha / a
    return signal.lfilter([b0 / a0, b1 / a0, b2 / a0], [1, a1 / a0, a2 / a0], x, axis=0)


def convolve(mono, ir):
    """A mono signal through a stereo impulse response, as long as the signal."""
    return np.stack([signal.oaconvolve(mono, ir[:, ch])[:len(mono)] for ch in range(2)], axis=1)


def room(seconds=1.6, rng=None, pre=0.012):
    """A small stereo room: decaying noise that darkens as it fades, -60 dB after `seconds`."""
    rng = rng or np.random.default_rng(7)
    t = np.arange(int(seconds * 1.15 * RATE)) / RATE
    ir = rng.standard_normal((len(t), 2)) * (10 ** (-3 * t / seconds))[:, None]
    dark = filt(ir, "low", 2400)
    mix = np.clip(t / seconds, 0, 1)[:, None] ** 0.7
    ir = ir * (1 - mix) + dark * mix
    ir[: int(pre * RATE)] = 0
    return ir / np.sqrt((ir ** 2).sum(axis=0))


def hall(rng, seconds=7.5, pre=0.025):
    """A long dark stereo hall: low bands ring longest."""
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    noise = rng.standard_normal((n, 2))
    ir = np.zeros((n, 2))
    for kind, f, rt in (("low", 400, 7.0), ("band", (400, 1500), 5.5), ("band", (1500, 4000), 3.5), ("high", 4000, 1.8)):
        ir += filt(noise, kind, f) * (10 ** (-3 * t / rt))[:, None]
    ir *= np.clip((t - pre) / 0.06, 0, 1)[:, None]
    return ir / np.sqrt((ir ** 2).sum(axis=0))


def gain(segs, n, gaps=(), swell=4.0, fades=(0.0, 0.0)):
    """The music's gain: silent in rests (fade out in 0.4 s, back in 1 s), `swell` dB louder in the voice's pauses
    (from, to), faded in and out at the ends."""
    t = np.arange(n) / RATE
    g = np.ones(n)
    for s in segs:
        if s["kind"] is None:
            g *= 1 - ramp(t, s["at"], s["at"] + 0.4) * (1 - ramp(t, s["end"], s["end"] + 1.0))
    up = np.zeros(n)
    for a, b in gaps:
        rise, fall = min(0.6, (b - a) / 3), min(0.5, (b - a) / 3)
        up = np.maximum(up, ramp(t, a + 0.1, a + 0.1 + rise) * (1 - ramp(t, b - 0.15 - fall, b - 0.15)))
    g *= 10 ** (swell * up / 20)
    if fades[0]:
        g *= ramp(t, 0, fades[0])
    if fades[1]:
        g *= 1 - ramp(t, t[-1] - fades[1], t[-1])
    return g


def windows(x, n=2048):
    """K-weighted level in dB of every n-sample window, channels summed."""
    k = signal.sosfilt(K_WEIGHT, x if x.ndim == 2 else x[:, None], axis=0)
    m = len(k) // n
    return 10 * np.log10((k[:m * n] ** 2).reshape(m, n, -1).mean(axis=1).sum(axis=1) + 1e-12)


def lufs(x):
    """Integrated loudness (ITU-R BS.1770: K-weighted, 400 ms blocks, gated at -70 LUFS and 10 LU under)."""
    x = x if x.ndim == 2 else x[:, None]
    k = signal.sosfilt(K_WEIGHT, x, axis=0) ** 2
    block, hop = int(0.4 * RATE), int(0.1 * RATE)
    c = np.vstack([np.zeros((1, k.shape[1])), np.cumsum(k, axis=0)])
    starts = np.arange(0, max(1, len(k) - block + 1), hop)
    ends = np.minimum(starts + block, len(k))
    power = ((c[ends] - c[starts]) / (ends - starts)[:, None]).sum(axis=1)
    loud = -0.691 + 10 * np.log10(power + 1e-20)
    kept = power[loud > -70]
    if not len(kept):
        return -70.0
    kept = kept[-0.691 + 10 * np.log10(kept) > -0.691 + 10 * np.log10(kept.mean()) - 10]
    return float(-0.691 + 10 * np.log10(kept.mean()))


def limit(x, ceiling=-1.0, hold=0.03):
    """A smooth look-ahead peak limiter: the gain reduction each sample needs, held over `hold` seconds either side
    and smoothed over the same span, so no sample ends above `ceiling` dBFS and nothing clicks."""
    from scipy.ndimage import maximum_filter1d
    peak = np.abs(x).max(axis=1) if x.ndim == 2 else np.abs(x)
    need = np.maximum(0.0, 20 * np.log10(np.maximum(peak, 1e-12)) - ceiling)
    if not need.any():
        return x
    h = int(hold * RATE)
    win = np.hanning(h + 2)[1:-1]
    cut = np.convolve(maximum_filter1d(need, 2 * h + 1), win / win.sum(), mode="same")
    g = 10 ** (-cut / 20)
    return x * (g[:, None] if x.ndim == 2 else g)


def write(path, x):
    """x (mono or stereo, -1..1) as a 16-bit WAV at RATE."""
    x = x[:, None] if x.ndim == 1 else x
    data = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(data.shape[1])
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())
