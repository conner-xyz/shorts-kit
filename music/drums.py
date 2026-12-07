"""The drums of the music, synthesized: kick, snare, shaker, a low tom and a small tick."""
import numpy as np

from dsp import RATE, edges, filt, ramp, unit


def span(seconds):
    return np.arange(int(round(seconds * RATE))) / RATE


def kick(rng, vel):
    t = span(0.45)
    f = 56 + 110 * np.exp(-t / 0.035) + 40 * np.exp(-t / 0.005)
    body = np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.exp(-t / 0.12)
    click = unit(filt(rng.standard_normal(len(t)), "band", [1200, 5000]) * np.exp(-t / 0.0035))
    x = np.tanh(2.2 * (body + 0.35 * click)) / np.tanh(2.2)
    return vel * x * edges(len(t), 0.0005, 0.06)


def snare(rng, vel):
    t = span(0.42)
    noise = rng.standard_normal(len(t))
    drop = 1 + 0.2 * np.exp(-t / 0.012)
    body = (0.8 * np.sin(2 * np.pi * np.cumsum(188 * drop) / RATE) * np.exp(-t / 0.05)
            + 0.45 * np.sin(2 * np.pi * np.cumsum(328 * drop) / RATE) * np.exp(-t / 0.028))
    wires = unit(filt(noise, "band", [1800, 8000]) * np.exp(-t / 0.12))
    crack = unit(filt(noise, "band", [450, 1800]) * np.exp(-t / 0.035))
    hands = sum(ramp(t, a, a + 0.0006) * np.exp(-np.clip(t - a, 0, None) / 0.0045) for a in (0.0, 0.009, 0.019))
    tail = ramp(t, 0.019, 0.021) * np.exp(-np.clip(t - 0.019, 0, None) / 0.07)
    clap = unit(filt(rng.standard_normal(len(t)), "band", [900, 2800]) * (hands + 0.35 * tail))
    x = filt(body + 0.65 * wires + 0.3 * crack + 0.55 * clap, "low", 9000)
    return vel ** 1.2 * unit(x) * edges(len(t), 0.0005, 0.05)


def shaker(rng, vel):
    t = span(0.12)
    x = filt(rng.standard_normal(len(t)), "band", [4500, 11000])
    return vel * unit(x * ramp(t, 0, 0.007) * np.exp(-t / 0.045)) * edges(len(t), 0.0, 0.01)


def tom(rng, vel, m=0):
    """A low tom: a sine falling onto its pitch (m semitones over 92 Hz) with a short burst of skin."""
    t = span(0.6)
    f0 = 92 * 2 ** (m / 12)
    body = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 0.6 * np.exp(-t / 0.03))) / RATE) * np.exp(-t / 0.22)
    skin = unit(filt(rng.standard_normal(len(t)), "band", [300, 2500]) * np.exp(-t / 0.02))
    x = np.tanh(1.6 * (body + 0.25 * skin)) / np.tanh(1.6)
    return vel * x * edges(len(t), 0.0008, 0.08)


def tick(rng, vel):
    """A finger snap or a small mechanical tick on two and four."""
    t = span(0.07)
    pitch = rng.uniform(0.97, 1.03)
    burst = filt(rng.standard_normal(len(t)), "band", [1800, 6000]) * np.exp(-t / 0.0014)
    ring = np.sin(2 * np.pi * 1550 * pitch * rng.uniform(0.97, 1.03) * t) * np.exp(-t / 0.006) * 0.4
    body = np.sin(2 * np.pi * 210 * pitch * t) * (1 - np.exp(-t / 0.0008)) * np.exp(-t / 0.011) * 0.35
    return vel * unit(burst + ring + body)


DRUMS = dict(kick=kick, snare=snare, shaker=shaker, tom=tom, tick=tick)
