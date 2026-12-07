# Voice-over

The example short uses a text-to-speech voice (ElevenLabs v4, a library voice). These notes are about the text and
the pace; they hold for any voice that takes direction in brackets.

## Formatting the text

1. Write for the ear: short sentences, contractions; numbers, years, percentages and abbreviations written out.
2. Direction goes in square brackets before the words it is for, as a plain description:
   `[upbeat, curious storyteller, brisk pace, warm energy]`. It holds until the next one. Several qualities in one
   bracket, separated by commas; no tags that contradict each other on the same words.
3. Pauses: `[pause]` for a short beat. Punctuation shapes the rhythm too: an ellipsis slows down, short sentences
   and dashes speed up. Many pause tags can make the output unstable.
4. Keep one direction for the whole short; a change in the middle can sound odd.
5. Stress a single word by writing it in capitals.
6. Names: phonetic spelling (IPA) between slashes, or a pronunciation dictionary rule.
7. Don't use the tool's automatic tagging on text you already formatted.
8. If a tag is read out loud: check the model version and the square brackets.
9. The output differs from take to take: listen to all of it.

## Pace for shorts

- One direction at the start, e.g. `[upbeat, curious storyteller, brisk pace, warm energy]`.
- Aim for about 195–210 words per minute. Measure it on every take: words ÷ seconds × 60.
- At most one ellipsis per short (for the punchline); otherwise a dash or a full stop. At most one `[pause]`, no
  long pauses.
- Spelled-out letters ("R, H, E") slow any voice down; with many of them, expect around 180 words per minute.
- A lower stability setting sounds more expressive; if it starts to sound erratic, raise it a little.

## Word times

Everything after the voice is timed to it: shots start just before the first word of their sentence, captions
follow the words, sound effects sit on the frames where things happen. So lock the voice first, then measure when
every word is spoken, e.g. with faster-whisper (word timestamps), and keep the result as `words.json`:

```json
{"words": [["He", 0.089, 0.2], ["put", 0.2, 0.38], ["on", 0.38, 0.52]]}
```

`music/mix.py` reads it to find the pauses the music swells into, and, as long as there is no voice file, to put
a stand-in voice where the words are.
