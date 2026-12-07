# shorts-kit

The basic structure behind a channel of animated explainer shorts made with Claude Code and Blender: how the ideas
are found, how the scripts are written, how the sound effects and the music are made and mixed. Not the whole
project and not every line of code: the parts you can take into your own videos and make your own style with.

| Folder | What's in it |
| --- | --- |
| [ideas/](ideas/README.md) | how topics are found and filtered (measure hits against flops), an idea template |
| [scripting/](scripting/README.md) | the story format, rules for the voice-over text, a `short.md` template |
| [sound/](sound/README.md) | 42 sound effects synthesized in Python, nothing recorded, nothing to license |
| [music/](music/README.md) | music composed in code on CC0 instruments, and the mix: voice, effects, music at -14 LUFS |
| [rules/](rules/RULES.md) | the channel's rules, collected one complaint at a time |
| [examples/paper-cut/](examples/paper-cut/short.md) | one finished short: script, sources, shot list, sound cues, music, word times |
| [CLAUDE.md](CLAUDE.md) | instructions for Claude Code when it works in a project built on this kit |

Not included: the Blender sets, characters and shot pipeline (they're tied to one channel's look; build your own
with the starter prompt below), voice settings tied to an account, and analytics.

## Try it

You need [uv](https://docs.astral.sh/uv/) (it brings Python, numpy and scipy), [ffmpeg](https://ffmpeg.org/) for
the mix and git for the samples.

```bash
python3 sound/synth.py --list
```

```bash
uv run --with numpy --with scipy python sound/synth.py out/sfx papercut visor whoosh
```

```bash
uv run --with numpy --with scipy python music/score.py out/reel.wav
```

```bash
python3 music/get_samples.py
```

```bash
uv run --with numpy --with scipy python music/mix.py examples/paper-cut/edit.py
```

In order: list every sound effect; render three of them to `out/sfx/`; render every kind of music for 8 bars (with
synth stand-ins until you have the samples); download the CC0 instrument samples (about 500 MB); mix the example
short's sound effects and music under a stand-in voice to `examples/paper-cut/out/mix.wav`.

What runs on your machine: plain Python, numpy, scipy and ffmpeg. No accounts, keys or telemetry; the only network
access is `get_samples.py`, which checks out two CC0 libraries from GitHub at fixed commits. The scripts write only
the output paths you give them, `out/` next to an `edit.py`, `music/samples/` (or the folder in
`SHORTS_KIT_SAMPLES`), `music/tuning.json` (the tuning of a sample it hasn't measured yet) and a temporary folder
that `mix.py` deletes when it's done. An `edit.py` is Python and `mix.py` runs it: mix only `edit.py` files you
wrote or have read, like any script.

## Using it with Claude Code

Don't copy this repository into your project as it is. Point Claude Code at it and take what fits:

```text
Read shorts-kit/README.md, shorts-kit/rules/RULES.md and shorts-kit/scripting/README.md. Then help me set up my own project:
take sound/ and music/ as they are, copy rules/RULES.md and change it with me to fit my channel.
```

Then make one short at a time, and every time you don't like something, have Claude write it down as a rule in
your `RULES.md`. That file is the real kit: after a few dozen shorts it holds your style.

### Starter prompt

If you start from nothing, this is the prompt to begin with:

```text
I want to make animated explainer shorts with you and Blender. We start small.

1. Setup: check if Blender, ffmpeg and uv are installed. Install what's missing. If a step needs me, stop and tell me exactly what to do.
2. Character: ask me three questions about my character. Then build it in Blender with a Python script: simple shapes, a basic rig, big eyes. Run Blender in the background. Show me stills from the front and the side and wait for my OK.
3. Topic: suggest five everyday questions with a surprising answer. I pick one.
4. Text: write a 20-second voiceover. In every sentence something has to happen on screen. Check every fact against a primary source and show me the links. Wait for my OK.
5. Voice: I make the voiceover in ElevenLabs and put the file in this folder. Measure when every word is spoken.
6. Shots: build one set and 4 to 6 shots, 1080 x 1920, 24 fps, timed to the voice. Render small stills first and wait for my OK. Then render the final shots with Eevee.
7. Edit: put it together with ffmpeg. Add plain white captions, one line at a time, and simple sound effects made in code.

Keep a file called RULES.md. Every time I don't like something, write it down there as a rule and read it before the next short. Put everything we can reuse into a folder called kit.
```

## Credits

The instrument samples (downloaded, not included) are from [VCSL](https://github.com/sgossner/VCSL) and
[VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) by Versilian Studios, both CC0. The facts in the
example short are from the sources listed in its [short.md](examples/paper-cut/short.md).

## License

[MIT](LICENSE), code and text alike. The downloaded samples keep their own CC0 license.
