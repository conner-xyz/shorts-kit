# Scripting

How a short's voice-over is built: a story first, the explanation late, the end running back into the start.
The format came from studying which explainer shorts in a niche get many times their channel's usual views and
which flop (the method is in [ideas/](../ideas/README.md)): the hits tell a story about someone doing something
strange and explain it only near the end; the flops open with a question and answer it in the first seconds.

## The story format

| Time (s) | Beat | What it does |
| --- | --- | --- |
| 0–3 | **Odd hook** | A person does something puzzling, without explanation, with danger or something at stake in the first picture. No topic, no question. |
| 3–12 | **Goal** | Who the hero is and what they want. Why they did the odd thing stays open. |
| 12–18 | **Doubter** | Someone laughs at them, in one or two lines of direct speech, funny if possible. |
| 18–30 | **Setback** | It goes wrong, visibly and physically. |
| 30–38 | **Escalation** | It gets worse, up to the climax. Everyone holds their breath. |
| 35–55 | **Explanation** | Starts with "You see, …". 15–20 s, plain words, one everyday comparison that is right in the steps it shows. |
| 55–60 | **Loop** | Back at the climax, no summary. The last sentence breaks off and runs into the first one. |

Times are a guide for a 55–60 s short; measure them on the finished voice-over.

## Rules for the voice-over text

- One sentence, one picture: every sentence has an event on screen (something hits, falls, grows, breaks, someone
  laughs, flees, cheers). Write the picture next to the sentence while you write the sentence.
- A new place or angle per sentence. If two sentences happen in the same picture, one of them is probably filler.
- The explanation names what happens, what it's called and why, in words a twelve-year-old follows. At most one
  or two numbers, and only where they show something.
- One comparison, from everyday life, that has the same steps as the mechanism (the middle of your eye sees
  sharpest → your brain locates pain on a fingertip most precisely). Not two, not a list of them.
- The story may be invented, then nameless (no real names, places, years). Everything from "You see" on is fact
  with a checked primary source.
- The last line breaks off mid-sentence ("So the toughest man alive took a deep breath, and") so that the first
  line completes it ("He put on a full suit of armor, just to open a letter.").
- No ending like "and that's why …", no call to action, no "follow for more".
- Title: the concrete thing with the riddle ("He wore armor to open a letter"), not "The science of paper cuts".

## Checking the facts

For every sentence from the explanation on, a row in the sources table: the sentence, the source, and what the
source does *not* say (the caveat). Read the primary source yourself or have Claude quote the exact passage; a
summary of a summary isn't a check. Then a list of what not to say: the popular answers that turned out wrong
(in the example: "fingertips have the most pain nerves" — they have fewer than the back of the hand).

## Files

- [template.md](template.md): a blank `short.md` for a new short (script, sources, shots).
- [voiceover.md](voiceover.md): formatting the text for a text-to-speech voice, pace, word times.
- [../examples/paper-cut/short.md](../examples/paper-cut/short.md): one finished short in this format, with its
  sources table and shot list.
