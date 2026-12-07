# Example short — He wore armor to open a letter

A finished short in the [story format](../../scripting/README.md): 58.9 s, the last frame (R) runs straight into the
first (A). The topic came from the question "Why do paper cuts hurt so much?". [edit.py](edit.py) holds its sound
cues and music, [words.json](words.json) the word times of its voice-over.

Mute test (someone watches without sound and says what happened): the story and the explanation came across; the
bed of nails was read as a bench, the cut itself (F) and the tongs (J) were unclear. Fixed afterwards: bigger nails,
he lifts the cut finger next to his face with a thicker red line, tongs on the flap.

Title: He wore armor to open a letter (working title: Why paper cuts hurt so much)

## Voice-over

A text-to-speech library voice, settings as in [voiceover.md](../../scripting/voiceover.md). 59.2 s of audio
(the film cuts it to 58.9 s at the loop), 172 words, about 175 words per minute, slower than the 195–210 that
voiceover.md aims for; the explanation starts at 38.1 s. The "and" at the end keeps its pitch up (no sentence end).

```text
[upbeat, curious storyteller, brisk pace, warm energy] He put on a full suit of armor, just to open a letter.

He was the toughest man in the circus.

He ate fire, juggled swords, and napped on a bed of nails.

Tonight, they'd crown him "the man who feels no pain."

The clown laughed. "No pain? Wait till you open your fan mail!"

So he ripped open a letter, and the paper sliced his fingertip.

He screamed so loud, the lion hid.

He wrapped it up, grabbed a dumbbell, and howled all over again.

Then the crown arrived, sealed in an envelope.

He tried oven mitts, then tongs. The flap wouldn't budge.

The crowd went silent.

You see, your pain nerves reach right up into your outer skin. A paper cut goes just deep enough to lay them bare. And your brain pinpoints pain on a fingertip more sharply than almost anywhere else, the way the middle of your eye sees sharpest. Then every grab pulls the cut open again.

So the toughest man alive took a deep breath, and
```

Structure: the story is invented and nameless (no name, place, year). Odd act: a man puts on a full suit of armor
just to open a letter. Goal: to be crowned "the man who feels no pain". Doubter: the clown ("No pain? Wait till you
open your fan mail!"). Setback: a fan letter cuts his fingertip, he screams, and again when he grabs a dumbbell.
Escalation: the crown arrives in a sealed envelope; oven mitts and tongs fail, the ring goes silent. Explanation from
"You see": pain nerves reach into the outer skin; a paper cut is just deep enough to lay them bare; the brain locates
pain on a fingertip more sharply than almost anywhere else (one everyday comparison: the middle of the eye sees
sharpest); every grab pulls the cut open again. End: he takes a deep breath; the sentence runs back into "He put on
a full suit of armor …". No numbers.

## Sources

Checked on 2026-12-07.

- **man13**: Mancini F, Sambo CF, Ramirez JD, Bennett DLH, Haggard P, Iannetti GD, "A Fovea for Pain at the
  Fingertips", Current Biology 23(6): 496–500, 2013, [doi:10.1016/j.cub.2013.02.008](https://doi.org/10.1016/j.cub.2013.02.008),
  open access (PMC3778751), full text: better spatial resolution for pain on the fingertips than on the back of the
  hand, in all subjects; nerve fibre density in the skin was *lower* on the fingertip; the authors' likely
  explanation is the fine map of the fingertips in the brain.
- **man14**: Mancini F, Bauleo A, Cole J, Lui F, Porro CA, Haggard P, Iannetti GD, "Whole-Body Mapping of Spatial
  Acuity for Pain and Touch", Annals of Neurology 75(6): 917–924, 2014, [doi:10.1002/ana.24179](https://doi.org/10.1002/ana.24179),
  open access (PMC4143958): the fingertip was the area of highest spatial acuity for both pain and touch; in the
  results, the palm and the forehead are near the top as well.
- **tal20**: Talagas M, Lebonvallet N, Berthod F, Misery L, "Lifting the veil on the keratinocyte contribution to
  cutaneous nociception", Protein & Cell 11(4): 239–250, 2020, [doi:10.1007/s13238-019-00683-9](https://doi.org/10.1007/s13238-019-00683-9),
  open access (PMC7093357): Aδ and C fibres end as free nerve endings inside the living epidermis, up to the granular
  layer; conventionally seen as the skin's pain sensors.
- **cle21**: Cleveland Clinic, "Epidermis (Outer Layer of Skin)", updated 2021-10-19,
  [my.clevelandclinic.org](https://my.clevelandclinic.org/health/body/21901-epidermis): the epidermis is the outermost
  layer of skin.
- **nea18**: Neal G (family physician, Texas A&M College of Medicine), "Why do paper cuts hurt so much?", The
  Conversation, reprinted in [Scientific American](https://www.scientificamerican.com/article/why-do-paper-cuts-hurt-so-much/),
  2018-07-23: the depth of the wound exposes and excites the skin's nerve fibres without damaging them; cuts on
  fingers tend to reopen during the day.
- **val25**: Vallabh J (Ohio State Wexner Medical Center), "Why do paper cuts hurt so much?", 2025-05-09,
  [health.osu.edu](https://health.osu.edu/health/general-health/why-do-papercuts-hurt): minor, shallow wounds that can
  cause significant pain; usually heal in two to three days.
- **mcv18**: McVean A, "Paper Cuts Hurt so Much Because Our Fingers Are Really Sensitive", McGill Office for Science
  and Society, 2018-08-30, [mcgill.ca/oss](https://www.mcgill.ca/oss/node/7324): we use our hands all day, so the
  healing cut keeps reopening.
- **das26**: da Silva S, "Convergent re-evolution of CNS structures: focus on the fovea", Current Opinion in Genetics
  & Development, 2026, [doi:10.1016/j.gde.2026.102465](https://doi.org/10.1016/j.gde.2026.102465), open access: the
  fovea supports the sharpest vision; under 1 % of the retina, about half of the primary visual cortex.
- Background, not used in the text: Arnbjerg-Nielsen SF, Biviano MD, Jensen KH, "Competition between slicing and
  buckling underlies the erratic nature of paper cuts", Physical Review E 110: 025003, 2024,
  [doi:10.1103/PhysRevE.110.025003](https://doi.org/10.1103/PhysRevE.110.025003), abstract only.

| Sentence | Source | Caveat |
| --- | --- | --- |
| He put on a full suit of armor … to … The crowd went silent. | story, invented and nameless | not a fact |
| You see, your pain nerves reach right up into your outer skin. | tal20, cle21 | into the living epidermis, not the dead horny layer on top |
| A paper cut goes just deep enough to lay them bare. | nea18, val25 | two doctors' assessment, not a measurement; mcv18 calls paper cuts "more like deep scratches" |
| And your brain pinpoints pain on a fingertip more sharply than almost anywhere else, | man14, man13 | "pinpoints" means locates, not feels more; that it's the brain is the authors' likely explanation; "almost" because man14 also puts palm and forehead near the top |
| the way the middle of your eye sees sharpest. | comparison; das26 | same steps: one small spot the brain resolves most finely; man13 calls the fingertip itself "a fovea for pain" |
| Then every grab pulls the cut open again. | nea18, mcv18 | doctors' and science writers' assessment, not a study |
| So the toughest man alive took a deep breath, and | story, invented (loop) | – |

Don't say: that fingertips have especially many pain nerves (wrong: man13, man14 found fewer than on the back of the
hand; the original idea said so), that the paper edge is jagged like a saw (no source found), that the cut hardly
bleeds or no scab covers it (val25: cuts on hands tend to bleed more), chemicals from the paper, that a paper cut
hurts more than a deeper cut, the 65 µm paper thickness (abstract only).

## Picture

Blender, coloured look, one set with three worlds: inside the circus tent (red-and-white canvas, sawdust ring,
spotlights, full stands, popcorn stand, drummer, lion cage), the wagon behind the tent (mirror with bulbs, posters of
the strongman, dumbbells, bed of nails, a sack of fan mail, armor on a stand) and, for the explanation, a giant
fingertip (fingerprint ridges, cut open towards the camera into horny layer, living epidermis and dermis; the pain
nerves as glowing threads reaching up into the epidermis). Colours with a fixed meaning: pain nerves bright yellow
(they flash with every pain, in the story as a short yellow flash at his fingertip), paper cream white, crown and its
envelope gold. Characters in ink: the strongman (hero: moustache, leopard leotard, armor in A and R), the clown
(doubter), the ringmaster (top hat, red tailcoat), the audience. The channel's own character is a witness: front row
(A, K), at the wagon door (G), on the fingertip (L, N).

| Shot | Sentence | Picture |
| --- | --- | --- |
| A | He put on a full suit of armor, just to open a letter. | Ring in the spotlight: the visor clanks shut, he stomps in full armor towards a pedestal with a single gold envelope; the stands hold their breath, the channel character in the front row covers its eyes |
| B | He was the toughest man in the circus. | He bends an iron bar into a knot, the audience jumps up |
| C | He ate fire, juggled swords, and napped on a bed of nails. | One camera move past three stations: he breathes fire, juggles three sabres, snores on the bed of nails |
| D | Tonight, they'd crown him "the man who feels no pain." | The ringmaster points at a poster of the crown on a velvet cushion; he puffs out his chest |
| E | The clown laughed. "No pain? Wait till you open your fan mail!" | In the wagon: the clown rolls with laughter, honks and points at the sack of fan mail |
| F | So he ripped open a letter, and the paper sliced his fingertip. | Close up: his finger slides under the flap and rips it open, the paper edge glides over the fingertip, a yellow flash; he lifts the finger next to his face, a red line on the tip |
| G | He screamed so loud, the lion hid. | He roars, mouth wide open; in the cage next door the lion dives under its blanket; the channel character flinches at the door |
| H | He wrapped it up, grabbed a dumbbell, and howled all over again. | A huge bandage on the finger; he grabs a dumbbell, yellow flash, he howls and drops it; the clown laughs behind him |
| I | Then the crown arrived, sealed in an envelope. | Ring: the ringmaster hands over a big gold envelope with a wax seal; the colour drains from his face |
| J | He tried oven mitts, then tongs. The flap wouldn't budge. | With oven mitts the envelope slips away, with tongs on the flap he tugs at it; the flap holds |
| K | The crowd went silent. | Wide: the stands freeze, the drummer's stick stops in mid-air, the channel character's popcorn jumps out of the bag |
| L | You see, your pain nerves reach right up into your outer skin. | Fingertip cut open: the camera climbs along the yellow nerve threads to just under the horny layer; the channel character stands on the ridges above and points down |
| M | A paper cut goes just deep enough to lay them bare. | A giant cream-white paper edge comes down like a guillotine, cuts through the horny layer into the epidermis and stops; the bared nerve endings flash |
| N | And your brain pinpoints pain on a fingertip more sharply than almost anywhere else, | The strongman's outline against the tent red: yellow pain spots on arm and back as blurry blobs, on the fingertip one pin-sharp dot |
| O | the way the middle of your eye sees sharpest. | A view through an eye onto the ring: only the middle sharp, the edge blurred; the middle zooms onto his fingertip |
| P | Then every grab pulls the cut open again. | From above at an angle: a long ribbed dumbbell grip presses into the skin next to the cut, the cut gapes, the nerves flash; twice |
| R | So the toughest man alive took a deep breath, and | Ring: he stands at the pedestal, takes a deep breath (chest rises), lowers the helmet over his head; R ends in A's first frame (same camera, the visor drops) |
