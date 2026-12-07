# Rules

The rules behind a channel of animated explainer shorts made with Claude Code and Blender. Copy this file into your
own project, have Claude read it before every short, and add a rule every time you don't like something. Delete
what doesn't fit your channel: these are one channel's rules, not laws.

## Format

- 9:16, 1080 × 1920, 24 fps.
- Under 60 seconds, measured on the finished voice-over, not on the script.
- Safe zone: captions and everything important stay where the Shorts app covers nothing, about x 80–880 and
  y 260–1440 (measured on an iPhone in the YouTube app: about 49 px cropped at each side, the title and channel row
  from y 1530, the button column right of x 900 below y 1040, the top bar down to y 240). Check a still with the
  zone drawn on top before the final render.

## Story

- The first sentence and the first picture: a person does something puzzling, without explanation, with danger or
  something at stake in the picture. No topic and no question as the opener.
- A story, not a chain of mechanisms: a hero with a goal, a doubter who laughs at the hero (one or two lines of direct
  speech, funny if possible), a setback, escalation up to the climax. Why the hero does it stays open until the
  explanation.
- The explanation comes late: it starts at about 35–40 s with "You see, …", takes 15–20 s and uses a single
  everyday comparison. The comparison has to be right in the steps it shows.
- End at the climax, without a summary. The last sentence runs back into the first one (loop).
- The story may be invented; then it is nameless: no real names, places or years. If there is a documented real
  story, use that instead.
- The title names the concrete thing with the riddle, not "the science of …".

Details and a worked example: [scripting/](../scripting/README.md).

## Facts

- Every factual sentence needs a primary source you actually checked, with the date you checked it, in the
  short's sources table. The invented story before the explanation is the only exception, and it is marked as
  story, not fact.
- Never invent facts, study results, quotes or numbers. Mark a missing fact with a visible placeholder.
- Write down what not to say: the claims you checked and found wrong or unsupported (often the "known" answer).
- No sources on screen: no researcher names, journals, years or citation cards in the picture. Sources go in the
  description or the project file.
- Explain, don't list: what happens, what it's called and why, in plain words. Numbers only where they show
  something, never several in a row.

## Picture

- Something happens on screen in every sentence: something hits, falls, grows, breaks; someone laughs, flees,
  cheers. If only the camera drifts while the voice talks, that's a hole.
- A new place or angle for every sentence, a moving camera, characters with big emotions.
- In the explanation, go inside: a cross-section, an x-ray, a giant close-up. The thing the eye should follow
  contrasts most with everything around it, and a colour keeps its meaning for the whole short.
- Every place looks finished and lived in: something close to the camera that frames the view, the place itself
  in the middle, a layered distance behind. If a third of the picture has no detail, fill it.
- No shot in front of a black void: a bright, recognisable background that fits the topic.
- Mute test before the final render: give the cut without sound and captions, one frame per second, to a fresh
  agent that hasn't seen the script, and ask: "Describe second by second what happens and what it explains; say
  where you can't tell." Every step of the story or the explanation it doesn't find goes back to its shot.

## Captions

- Plain captions: one line with a few words, in time with the speech, white and bold with a dark outline, no
  colours, no animation, centred in the lower third (line centre at y 1340), 76 px.
- A line too wide for the safe column shrinks to 72 px at most; if it still doesn't fit, it is split.
- Never two captions at once. A caption never hides what matters in the picture; move it up for that shot instead.
- Keep phrases together ("the food pipe", not "the food / pipe").

## Sound

- Only what you see makes a sound. No room tone, hum, street, crowd murmur or any background: every sound effect
  belongs to an event on screen.
- Sound effects are made in code from noise and sine waves (see [sound/](../sound/README.md)): nothing to license,
  and every sound fits its picture exactly.
- Sound effects stand loud and clear over the music. As a guide, over the music: the story's key sound +16 dB,
  other hits +12, movement +9, cloth, creaks and steps +7, long textures +6; all at least 3 dB under the voice.
  Set the levels by the mixer's measurement (`SFX`, `BURIED`), not by copying the last short.

## Music

- One bright track per short, chosen by its topic (adventure, sneaky, epic, mystery; see
  [music/](../music/README.md)), from the first frame to the last without silence, the melody high above the
  voice, and every short with its own melody.
- The tempo makes a whole number of bars fill the short, so the music loops on a downbeat with the picture.
- Two shorts in a row with the same kind change key or tempo.
- The music lies about 24 dB under the voice (median against the voice's loud parts) and rises 4 dB in voice
  pauses of a second or more.
- The master: -14 LUFS, true peaks under -1.5 dBFS.

## Voice

- Write for the ear: short sentences, contractions, numbers and abbreviations written out.
- Brisk, not rushed: aim for about 195–210 words per minute. Measure it after every take.
- At most one ellipsis per short (it slows the voice down), at most one `[pause]`. Details in
  [scripting/voiceover.md](../scripting/voiceover.md).

## Working with Claude

- First the voice-over text and the picture idea for every shot; build only after you said yes.
- Lock the voice before animating: shots are timed to the finished voice-over.
- Check shots as small stills before rendering video; render locally.
- When you don't like something, say what and why, and have it written down here as a rule.
