# Sound effects

Every sound effect in the shorts is synthesized in [synth.py](synth.py) from noise and sine waves: nothing recorded,
nothing to license, and a new sound is one function away.

```bash
python3 sound/synth.py --list
```

```bash
uv run --with numpy --with scipy python sound/synth.py out/sfx papercut visor "step:surface='wood'"
```

The first prints every sound with its options (no numpy needed); the second writes WAVs to `out/sfx/` (leave the
names off for all 42).

## Describe it first, then code it

Every sound starts as its docstring: one or two sentences that say what is struck, what material, what rings after.

```python
def papercut(rng, seconds=0.22):
    """The edge of a sheet of paper slides across a fingertip: a quick, dry, thin zip of fibres
    over skin, rising a little as it goes, a faint tick where it catches."""
```

The code is written from that description. When a sound is wrong, fix the description first ("it sounds like a
zipper" → "dry fibres, no metal, higher"), then the code. This is also how you work on sounds with Claude: describe
what you hear in the picture, let Claude write the function, listen, describe what's off.

## Building blocks

| Block | What it does |
| --- | --- |
| `pink(rng, n)` | pink noise, the raw material for anything that rustles, hisses, scrapes |
| `filt(x, kind, f)` | low, high or band filter |
| `sweep(noise, centre)` | a band that moves over time (whooshes, swipes) |
| `ring(t, parts, rng)`, `modes(x, parts)` | resonances: (Hz, level, decay) per mode, for metal, glass, wood |
| `room()` | a short room, so dry sounds don't float |
| `put(out, x, at)` | places one sound inside another (steps, crackles, applause) |
| `pan_across(x, pan)` | moves a sound across the stereo field |
| `bubbles(rng, n, seconds)` | bubbling, gulping, liquid |

## Groups

- **Graphics and transitions** (`pop`, `tick`, `swipe`, `whoosh`, `rise`, `glow`, `spark`, `zap`…): hardly any
  pitch, so they never clash with the music.
- **Foley** (`step`, `armorstep`, `cloth`, `knock`, `creak`, `clank`, `papercut`, `tear`, `slice`, `crack`,
  `visor`, `firebreath`…): things hit, moved, torn.
- **Bodies and voices** (`breath`, `gulp`, `snore`, `heartbeat`, `strain`, `meow`, `honk`…).

## Rules

- Only events on screen make a sound. No room tone, no background bed: it muddies the voice and nobody misses it.
- Every repeat varies a little (the random generator changes pitch and timbre), so five steps don't sound like a
  machine.
- Loud and clear over the music, under the voice. Guide in [music/mix.py](../music/mix.py): the story's key sound
  +16 dB over the music, other hits +12, movement +9, cloth, creaks and steps +7, long textures +6; all at least
  3 dB under the voice. The mix prints `SFX` (median distance) and `BURIED` (every cue under the music).
- A recording can replace any synthetic sound: put `sfx/<name>.wav` next to the short's `edit.py`.
