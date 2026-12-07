# Ideas

Where topics come from. Not a list of ideas: a way to find your own and to know which ones are likely to work
before you spend a week animating them.

## 1. Measure, don't guess

1. Pick three to five channels in your niche that make the kind of short you want to make. Big ones and small
   ones: a small channel with one huge hit tells you more about the topic than a big channel where everything does
   well.
2. For each channel, list every short with its views (yt-dlp prints them: `yt-dlp --flat-playlist
   --print "%(view_count)s %(title)s" <channel>/shorts`).
3. Divide each short's views by the channel's **median**. That's the number that matters: a short at 20× its
   channel's median found something; a short at 0.3× didn't, no matter how big the channel is.
4. Sort by that multiple. Look at the top ten and the bottom ten of every channel side by side.

## 2. Read hits against flops

Watch the hits and the flops of the same channel and write down what's different. Not "the topic was better", but
what you can see and hear:

- What happens in the first second? (A person doing something strange, or a title card with a question?)
- When does the explanation come? (In the first five seconds, or after 35?)
- What's the title? (The concrete strange thing, or "The science of …"?)
- How long is it, how fast is it cut, how many words per caption?
- Is there a person the viewer follows, or only an object?

The story format in [scripting/](../scripting/README.md) came out of exactly this: on the reference channels the
same field as a dry explainer lost to the same field as a story by an order of magnitude.

## 3. Derive a formula, then a filter

Write the pattern down as a format (timing map, title rule) and the topics that win as a filter, e.g.:

- an everyday thing everyone has touched or felt (skin, food, phones, doors), or an old trick or custom
- a surprising answer that fits in one picture
- something on screen can move, break, grow or hurt
- a question someone would send to a friend

Score each candidate against the filter before you write anything. Keep a list (see [template.md](template.md)),
with the reference short it came from and its multiple.

## 4. Make your own, better version

A topic that worked elsewhere is a signal, not a script. Your version gets its own story, its own pictures and its
own facts, checked against primary sources. Check the facts *before* you write the story: half the popular answers
turn out wrong (in the [example](../examples/paper-cut/short.md), the idea said fingertips have the most pain
nerves; the studies say they have fewer).

## 5. Measure again

After 20–30 of your own shorts, run step 1 on your own channel. Your own hits and flops beat any reference.
