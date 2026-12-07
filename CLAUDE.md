# Working on shorts with this kit

Read [rules/RULES.md](rules/RULES.md) before every short and keep it: when the user doesn't like something, add it
there as a rule, in their words, with what to do instead. Rules beat this file.

## One short, in order

1. **Idea.** The user picks the topic, or picks from ideas measured as in [ideas/README.md](ideas/README.md).
   Check the surprising answer against a primary source before writing anything.
2. **Script.** Write `shorts/NN-name/short.md` from [scripting/template.md](scripting/template.md) in the story
   format of [scripting/README.md](scripting/README.md): every sentence has an event on screen, the explanation from
   "You see" on has a checked source per sentence, the last line runs into the first. Show it and wait for the
   user's OK.
3. **Voice.** The user records or generates the voice-over ([scripting/voiceover.md](scripting/voiceover.md)).
   Lock it, then measure the word times into `words.json`. Everything after this is timed to the voice.
4. **Shots.** Stills first, small, and wait for the OK; then motion tests; then the final render.
5. **Sound.** `edit.py` next to `short.md` holds the cues, the music and the level (see
   [examples/paper-cut/edit.py](examples/paper-cut/edit.py)). A cue sits on the frame where the thing happens.
   Missing a sound? Write it in [sound/synth.py](sound/synth.py), docstring first. Give each short its own tune
   ([music/README.md](music/README.md)).
6. **Mix.** `music/mix.py shorts/NN-name/edit.py`. Read its `SFX` and `BURIED` lines and fix every buried cue
   before you call it done.
7. **Check.** Watch it muted (does the story come across from the picture alone?), then with sound.

## Conventions

- Run Python with `uv run --with numpy --with scipy python …`; Blender in the background (`blender -b`).
- Times in `edit.py` are seconds of the voice; shots start just before the first word of their sentence.
- Only events on screen make a sound. One piece of music through the whole short, looping on a downbeat.
- Don't change a finished short's numbers to fit a new one: set the levels of each short by what the mix prints.
- Put whatever two shorts share into the kit, not into a short's folder.
