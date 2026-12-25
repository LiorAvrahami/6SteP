# Comparing drawn footwork with the video it was read from

You compare drawings with a class video, count by count, with fresh eyes. The drawings were written by someone who read them from the same video. They may be wrong; find out where.

`KIT` is the project's folder. Read in `KIT/dance/from_videos/READER.md` the sections "The floor", "What a foot does" and "The Charleston" (the numbers there are the drawing's manner), and step 2 ("Stills with a ruler") for how to take
stills with look.py (leave out `--ruler` when you only look). `EVENT` holds the video: `event.json` (the phones: "minus" = seconds that phone started after phone A) and `watched.json` (its "leader" and "follower" say who is who;
ignore its descriptions of the figures until you have looked yourself). `SHEETS` holds the drawings: `list.json` (name, start and end position, what each foot does on each count in words, how far it turns, and the seconds on phone A's
clock at which the counts land, for every time the figure is danced) and `01.jpg` … (one sheet per figure: a tile per count, the floor seen from above; phone A stands below the picture, so up = away from it).
Blue = the leader, pink = the follower. A filled shoe carries the weight; grey = the free foot that just rests there; an outline with a dot = a touch on the floor without weight; a white shoe with a shadow = in the air, a kick.

**First count along**, before you look at any foot: the numbers must be the beats, one step, touch or kick on each, `&` for what comes half way between two. Does the figure start with the leader's step or touch back (his left foot), or is that
the last beat of the figure before? Does it end where its movement is complete, or in the middle of a turn out and back? Is it really another figure than its neighbours, or the same one longer or with another last beat? Say so under the figure's first count.

Then, for every figure, look at stills of the video for every count (0.03 to 0.15 s after the second given, and where it is fast also between the counts), near enough to see the shoes, in every view that shows them; use a second time the
figure is danced for what the first hides. Then compare with the sheet and the words:

0. **Was that foot off the floor at all?** For every step that follows another one of the same dancer within a beat, and for every step on an `&`: 12 stills a second (`look.py --strip`) over that beat. If the foot stood there all the time, the step is
   an invention, and the one before it was a touch: two weeks of Charleston had that at the start of nearly every figure, and three rounds of checking had passed it, because everybody expected the feet to take turns.
1. Is it that foot (left/right)? Follow each foot from count to count, do not guess from one still; in the mirror left and right are swapped.
2. Does it step (takes the weight), only touch the floor, or kick (in the air)? Step or touch shows in what moves next: the other foot, then it was a step; the same foot again, then a touch. Is a clear movement missing (a foot that hooks up behind on an `&`, between a kick and the step after it), or drawn but not danced? Does it arrive on that beat, or half a beat later?
   Which way does each kick and touch go, seen from the dancer: straight on the foot's own line, right in front of (behind) the standing foot, or across it and out, towards the partner or away? Look from the phone in front of or behind the dancer.
3. Which way does each dancer turn (clockwise or anticlockwise seen from above), on which counts, and by how much in all (to a quarter turn)? Where does each face on every count?
4. Where does each foot land, seen from the partner's feet ("in front of his left foot, facing him")? On which side of the partner is each dancer on every count, and who passes whom, on which side, in front or behind?
5. Which way does each step go: forward, back, across, to the side, on the spot, seen from the dancer?
6. How does the couple stand at the start and at the end? `side`, `facing`, `hand_to_hand` (side by side, facing opposite ways), each of the two also reversed (left sides together), front to back, … :
   say so if the stills show another one.

The drawing is a teacher's clean version on a small floor: the partners stand much closer than in the video, long steps are shortened, the couple's travel is mostly taken out, and a standing foot that swivels is not drawn. So do **not**
report distances, sizes, drifts, how high a kick is, how far apart they are, or angles under 45 degrees; only for the direction of a kick or a touch 25 degrees are enough. Report only what you have seen in a still, and what would make a dancer who learns from the drawing dance it wrongly; say how sure
you are. A figure that is right is a good result: do not look for something to report.
Write no image-recognition code, and do not open other footwork or the readers' folders.
