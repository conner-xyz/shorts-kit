# Music

One bright track per short, composed in code ([score.py](score.py)), played on recorded CC0 instruments
([sampler.py](sampler.py)) and synthesized drums ([drums.py](drums.py)), and mixed under the voice with the sound
effects ([mix.py](mix.py)).

```bash
uv run --with numpy --with scipy python music/score.py out/reel.wav
```

```bash
uv run --with numpy --with scipy python music/score.py out/sneaky.wav --kind sneaky --seconds 30 --bars 13
```

The first plays every kind for 8 bars; the second one kind, 30 s long, at the tempo where 13 bars fill it.

## The samples

The instruments are recordings by Versilian Studios, both libraries CC0 (public domain, free for any use, no credit
needed). They're not in this repository; one command downloads only the folders the music uses:

```bash
python3 music/get_samples.py
```

That's about 500 MB into `music/samples/` (`--all` adds the piano and the rest, about 900 MB; or name instruments,
`python3 music/get_samples.py kalimba glock`). Already have them somewhere? Set `SHORTS_KIT_SAMPLES` to that folder.
Before the download, every instrument is played by a simple synth stand-in, so everything runs, only plainer.

| Library | Instruments |
| --- | --- |
| [VCSL](https://github.com/sgossner/VCSL) | vibraphone, marimba, kalimba, glockenspiel, piano |
| [VSCO 2 CE](https://github.com/sgossner/VSCO-2-CE) | violins, violas, celli (sustained, pizzicato, spiccato), contrabass, harp |

[tuning.json](tuning.json) holds the measured detuning of each sample in cents, so every note is in tune.

## Kinds

Pick the kind by the story, not by the topic's field.

| Kind | For | Harmony, tempo | Sound |
| --- | --- | --- | --- |
| `adventure` | explorers, pirates, a duel, a circus | D minor, i VII VI V, 112 BPM | spiccato strings 3+3+2 over pizzicato bass, drums, tune on violins + glockenspiel |
| `sneaky` | a trick, a scam, a heist, a loophole | D minor, bass falling by half steps, 104 BPM | tiptoeing pizzicato, finger snaps, tune on marimba |
| `epic` | an empire, a king, an old invention | D minor, i VI iv V, 104 BPM | 16th spiccato violins, toms, tune high on violins |
| `mystery` | a question science answers | A minor, i VI iv V, 106 BPM | kalimba arpeggios, marimba, light kit, tune on glockenspiel |

Every kind builds in four layers: a steady pulse under the voice from the first bar, then drums, then the tune,
then held strings and harp. A new kind is a new function in `score.py` plus a line in `KINDS`.

## A short's own tune

Each short gets its own melody over the kind's chords: a list of bars, each a list of `(beat, note, beats)`.

```python
TUNE = [
    [(0, "D5", 1), (1, "F5", 0.5), (1.5, "A5", 1.5), (3, "G5", 0.5), (3.5, "F5", 0.5)],
    [(0, "E5", 1.5), (1.5, "C5", 0.5), (2, "E5", 0.5), (2.5, "G5", 1.5)],
    # … a multiple of the chord loop: 4 or 8 bars
]
```

Keep it high over the voice (tops around G5 to E6). In the short's `edit.py`:

```python
MUSIC = [piece(0.0, "adventure", bars=27, key=-2, tune=TUNE)]
```

- `bars=27`: the tempo at which 27 whole bars fill the short, so it loops on a downbeat.
- `key=-2`: two semitones down; two shorts in a row with the same kind change key or tempo.
- One piece through the whole short, from the first frame. The tail (reverb, last notes) is laid over the start,
  so the loop has no gap.

## The mix

```bash
uv run --with numpy --with scipy python music/mix.py examples/paper-cut/edit.py
```

Writes `examples/paper-cut/out/mix.wav` (`--stems` also writes voice, sound effects and music apart); needs ffmpeg.
An `edit.py` is Python and `mix.py` runs it as it is: mix only `edit.py` files you wrote or have read.
What it does, in order:

1. The voice to -22 LUFS, so a cue's dB means the same in every short.
2. The music 24 dB under the voice's loud parts (`LEVEL`), rising 4 dB where the voice pauses for a second or more.
3. Every sound effect at its dB, with a short room so they share one space; then it prints how far they stand over
   the music (`SFX`) and every one buried under it (`BURIED`).
4. All three to -14 LUFS, true peaks under -1.5 dBFS.

Without a voice file, a synthetic babble stands in where the words in `words.json` are, so you can hear the music
duck and swell.
