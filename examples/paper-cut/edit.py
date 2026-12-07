"""The sound of the example short "He wore armor to open a letter" (why paper cuts hurt so much), for music/mix.py.

  uv run --with numpy --with scipy python music/mix.py examples/paper-cut/edit.py --stems

Everything is in film seconds; the voice runs straight through from 0. A to R are the starts of the shots (each just
before the first word of its sentence, see short.md), so a cue is written as "shot + seconds into it", read off the
rendered shot where the thing happens on screen.

The voice-over itself is not in this repository: without audio/voiceover.mp3 the mixer puts a synthetic stand-in on
the word times of words.json, so you hear how the music ducks under the words and swells in the pauses.

The sound, only what happens in the picture: the visor clanging shut, heavy armoured steps; the iron bar groaning
into a knot, the crowd jumping up; the fire breath, the sabres caught one by one, the snore on the nails; the poster's
glint, a puffed chest, a little applause; the clown's horn; the flap torn, the paper's edge slicing, the yellow flash
and a gasp; the flash again, the lion's whimper and its blanket; the dumbbell lifted off the rack, the flash, its
thud on the floor and the hopping; the gold envelope handed over, a gulp; the envelope squirting off the mitts, the
mitts flying, the tongs yanking; in the silence the popcorn bag tipping and the kernels pattering, a gulp. In the
explanation the camera's rise, the nerves glowing; the paper's edge coming down like a blade, the nerves flashing;
the soft blots and the sharp point; the zoom through the eye; the bar pressing down twice. Then the helm lifted and
lowered onto his head.

The music: one adventure track in C minor with its own tune (a circus march), 27 bars so it fills the short and
loops.
"""
A, B, C, D, E, F, G, H, I, J, K, L, M, N, O, P, R = (
    0.00, 3.40, 5.65, 9.60, 13.50, 18.05, 21.55, 24.45, 28.45, 31.50, 35.55, 37.95, 41.75, 44.70, 49.62, 52.00, 55.30)
END = 58.95


def steps(times, surface="wood", level=-30, weight=1.0):
    return [cue(t, "step", level, surface=surface, weight=weight) for t in times]


SABRES = [1.215 + 0.28 * k for k in range(6)]          # shot C: a sabre lands in the left hand
KERNELS = [1.35 + 0.06 * i for i in range(8)]          # shot K: each kernel reaches the sawdust
HOPS = [2.42 + 0.349 * k for k in range(1, 5)]          # shot H: his hopping feet after the drop

CUES = [
    # A: the visor clangs shut; four heavy armoured steps toward the podium
    cue(A + 0.3, "whoosh", -30.0, seconds=0.25, up=False, low=500.0, high=2500.0),
    cue(A + 0.47, "visor", -13.0),
    cue(A + 0.62, "cloth", -30.0, seconds=0.3, soft=True),
    *[cue(A + t, "armorstep", -17.0, weight=1.1) for t in (1.27, 1.85, 2.43, 3.01)],
    # B: the bar groans into a knot; he heaves it up; the crowd jumps up cheering
    cue(B + 0.3, "bend", -16.0, seconds=1.05),
    cue(B + 0.35, "strain", -26.0, seconds=0.9, pitch=0.8),
    cue(B + 1.38, "whoosh", -25.0, seconds=0.35, up=True, low=300.0, high=1800.0),
    cue(B + 1.45, "applause", -17.0, people=16, seconds=1.9, rate=5.0),
    # C: the fire breath; the sabres caught one by one; the snore on the nails
    cue(C + 0.42, "firebreath", -14.0, seconds=1.2),
    *[cue(C + t, "clink", -22.0, pitch=0.8 + 0.08 * (k % 3)) for k, t in enumerate(SABRES)],
    *[cue(C + t - 0.2, "whoosh", -31.0, seconds=0.22, up=True, low=600.0, high=3000.0) for t in SABRES[::2]],
    cue(C + 2.98, "snore", -17.0, seconds=0.95),
    # D: the crown on the poster glints; he puffs out his chest; a little applause
    cue(D + 0.55, "glint", -24.0, seconds=0.9, pitch=1.2),
    cue(D + 1.22, "breath", -21.0, seconds=0.45),
    cue(D + 1.3, "cloth", -27.0, seconds=0.35),
    cue(D + 1.45, "applause", -22.0, people=8, seconds=1.6, rate=4.5),
    # E: the clown's horn, twice; he points at the sack
    cue(E + 1.62, "honk", -13.0, seconds=0.24),
    cue(E + 1.92, "honk", -14.0, seconds=0.28, pitch=0.94),
    cue(E + 2.58, "whoosh", -28.0, seconds=0.3, up=True, low=400.0, high=2000.0),
    # F: the letter rustles; the flap torn open; the paper's edge slices his fingertip, the yellow flash, a gasp
    cue(F + 0.1, "crinkle", -26.0, seconds=0.4),
    cue(F + 0.55, "tear", -15.0, seconds=0.75),
    cue(F + 2.08, "papercut", -10.0, seconds=0.22),
    cue(F + 2.12, "zap", -18.0, seconds=0.35),
    cue(F + 2.3, "breath", -17.0, seconds=0.4),
    # G: the flash again; he screams, the channel character flinches; the lion whimpers, dives under its blanket
    cue(G + 0.02, "zap", -21.0, seconds=0.3),
    cue(G + 0.1, "whoosh", -28.0, seconds=0.3, up=True, low=400.0, high=2000.0),
    cue(G + 1.38, "meow", -18.0, seconds=0.6, pitch=0.55),
    *[cue(G + t, "scuff", -27.0, seconds=0.08) for t in (1.5, 1.62, 1.74)],
    cue(G + 1.8, "cloth", -20.0, seconds=0.4),
    cue(G + 2.12, "rustle", -24.0, seconds=0.6),
    # H: the dumbbell lifted off the rack; the flash; it thuds onto the floor and rolls; he hops about
    cue(H + 1.3, "clank", -19.0, pitch=0.7),
    cue(H + 2.2, "zap", -15.0, seconds=0.45),
    cue(H + 2.2, "glint", -27.0, seconds=0.6, pitch=1.4),
    cue(H + 2.72, "thump", -11.0, pitch=0.5),
    cue(H + 2.72, "clank", -18.0, pitch=0.45),
    cue(H + 2.86, "thump", -21.0, pitch=0.6),
    *steps([H + t for t in HOPS], surface="wood", level=-24.0, weight=1.2),
    # I: the gold envelope held out and taken; the colour leaves his face, a gulp
    cue(I + 0.3, "crinkle", -25.0, seconds=0.5),
    cue(I + 1.42, "crinkle", -24.0, seconds=0.35),
    cue(I + 1.95, "gulp", -17.0),
    # J: the envelope squirts off the oven mitts onto the cushion; the mitts fly; the tongs yank at the flap
    cue(J + 0.95, "whoosh", -24.0, seconds=0.4, up=True, low=300.0, high=2000.0),
    cue(J + 1.33, "pat", -20.0),
    cue(J + 1.3, "whoosh", -26.0, seconds=0.35, up=True, low=200.0, high=1400.0),
    cue(J + 1.74, "thump", -27.0, pitch=1.3),
    cue(J + 1.8, "thump", -28.0, pitch=1.4),
    cue(J + 1.6, "clink", -21.0, pitch=0.6),
    *[cue(J + t, "crinkle", -21.0, seconds=0.25) for t in (2.15, 2.65, 3.2)],
    *[cue(J + t, "clink", -25.0, pitch=0.55) for t in (2.1, 2.6, 3.15)],
    # K: in the silence the popcorn bag tips; the kernels patter onto the sawdust; a gulp
    cue(K + 0.6, "crinkle", -24.0, seconds=0.35),
    *[cue(K + t, "tick", -25.0, pitch=1.4 + 0.12 * (i % 3)) for i, t in enumerate(KERNELS)],
    cue(K + 1.85, "gulp", -18.0),
    # L: the camera rises along the nerves; they glow
    cue(L + 0.15, "whoosh", -24.0, seconds=2.4, up=True, low=150.0, high=900.0),
    cue(L + 2.3, "glow", -22.0, seconds=1.0),
    # M: the paper's edge comes down like a blade and stops; the nerve ends flash
    cue(M + 0.4, "whoosh", -18.0, seconds=0.7, up=False, low=200.0, high=1600.0),
    cue(M + 0.98, "slice", -13.0, seconds=0.4),
    cue(M + 1.05, "thump", -17.0, pitch=0.5),
    *[cue(M + t, "zap", -15.0 - 3.0 * k, seconds=0.35) for k, t in enumerate((1.05, 1.75, 2.3))],
    # N: soft blots of pain on arm and back; a sharp point on his fingertip
    cue(N + 0.55, "glow", -22.0, seconds=0.8),
    cue(N + 1.25, "glow", -22.0, seconds=0.8, pitch=0.9),
    cue(N + 2.15, "glint", -16.0, seconds=0.8, pitch=1.4),
    cue(N + 2.15, "zap", -24.0, seconds=0.25),
    # O: the zoom through the eye onto the point
    cue(O + 0.3, "whoosh", -23.0, seconds=2.0, up=True, low=300.0, high=1500.0),
    cue(O + 1.95, "glint", -22.0, seconds=0.5, pitch=1.6),
    # P: the bar comes down on the skin, the cut gapes, the nerves flash; up; down again
    *[c for t0 in (0.45, 2.0) for c in (cue(P + t0, "whoosh", -22.0, seconds=0.35, up=False, low=200.0, high=1200.0),
                                        cue(P + t0 + 0.35, "thump", -13.0, pitch=0.45),
                                        cue(P + t0 + 0.37, "squelch", -21.0, seconds=0.4),
                                        cue(P + t0 + 0.35, "zap", -15.0, seconds=0.4))],
    cue(P + 1.4, "whoosh", -27.0, seconds=0.3, up=True, low=200.0, high=1200.0),
    # R: the helm lifted; held high; lowered onto his head with a clang
    cue(R + 1.0, "cloth", -27.0, seconds=0.4),
    cue(R + 1.05, "clink", -24.0, pitch=0.5),
    cue(R + 2.5, "whoosh", -29.0, seconds=0.7, up=False, low=200.0, high=1000.0),
    cue(R + 3.28, "clank", -15.0, pitch=0.6),
]

TUNE = [   # the short's own tune over the adventure chords (Dm C Bb A, played a whole tone down: key=-2, C minor): a
           # circus march, each figure stepping in from the semitone below, bouncing up to the top of the phrase; the
           # second half an octave higher and bolder, ending in a chromatic tumble back down
    [(0, "C#6", 0.25), (0.25, "D6", 0.25), (0.5, "A5", 0.5), (1, "F5", 0.5), (1.5, "A5", 0.5), (2, "G#5", 0.25), (2.25, "A5", 0.25), (2.5, "D6", 0.5), (3, "F6", 1)],
    [(0, "E6", 0.5), (0.5, "D#6", 0.25), (0.75, "E6", 0.25), (1, "G6", 0.5), (1.5, "E6", 0.5), (2, "C6", 0.5), (2.5, "B5", 0.25), (2.75, "C6", 0.25), (3, "E6", 1)],
    [(0, "D6", 0.5), (0.5, "C#6", 0.25), (0.75, "D6", 0.25), (1, "F6", 0.5), (1.5, "D6", 0.5), (2, "Bb5", 0.5), (2.5, "D6", 0.5), (3, "F6", 0.5), (3.5, "G6", 0.5)],
    [(0, "A6", 0.75), (0.75, "G6", 0.25), (1, "E6", 0.5), (1.5, "C#6", 0.5), (2, "A5", 0.5), (2.5, "C#6", 0.5), (3, "E6", 1)],
    [(0, "A6", 0.5), (0.5, "G#6", 0.25), (0.75, "A6", 0.25), (1, "F6", 0.5), (1.5, "D6", 0.5), (2, "F6", 0.25), (2.25, "G6", 0.25), (2.5, "A6", 0.5), (3, "D7", 1)],
    [(0, "C7", 0.5), (0.5, "G6", 0.5), (1, "E6", 0.5), (1.5, "G6", 0.25), (1.75, "F#6", 0.25), (2, "G6", 0.5), (2.5, "E6", 0.5), (3, "C6", 1)],
    [(0, "Bb6", 0.5), (0.5, "A6", 0.25), (0.75, "Bb6", 0.25), (1, "F6", 0.5), (1.5, "D6", 0.5), (2, "F6", 0.5), (2.5, "Bb6", 0.5), (3, "D7", 1)],
    [(0, "C#7", 0.5), (0.5, "A6", 0.5), (1, "E6", 0.5), (1.5, "C#6", 0.5), (2, "E6", 0.25), (2.25, "F6", 0.25), (2.5, "E6", 0.25), (2.75, "C#6", 0.25), (3, "A5", 1)]]
MUSIC = [piece(A, "adventure", bars=27, key=-2, tune=TUNE)]     # 27 bars over 58.95 s (110 bpm), in C minor
LEVEL = -24.0
