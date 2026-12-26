# Reading footwork from a class video

You turn one figure that a couple dances in a video into **footwork**: for each count, which foot of which dancer moves, where it lands on
the floor and where its toe points. Someone else has already found out what is danced when; you read the feet.

**Do not look anything up.** `KIT` is the project's folder. Read only the event you are given, this file, `KIT/dance/from_videos/examples/` and the tools beside it. Do not open the footwork that is already
there (`dance/skeletons/`, `dance/old_elements/`, `dance/compositions.json`, `dance/from_videos/drafts/`, `app/`, `web/`, `shared/`, `handover*`, the history), nor any folder called `private` or `truth`: who has
seen the usual version of a figure sees it in the video too, and a reading that knew the answer is worthless as a test.
**Look with your own eyes** (the Read tool shows you a picture). No image-recognition code of any kind, no colour or edge detection, no training.

## The floor

- x to the leader's right, y to his front, both **as he stands when the figure starts**; his left foot is then at (0, 0). Centimetres.
- A heading is in degrees, clockwise seen from above: 0 = where the leader faces at the start, 90 = his right, 180 = back towards him, 270 = his left.
  Headings keep their winding: a foot that turns clockwise from 0 past the back to his left goes 0 → 180 → 270, anticlockwise 0 → -90. A foot turns from
  its last heading by the plain difference, so choose the number that turns the way the dancer turned.
- A placement is the middle of the shoe. A shoe is about 27 cm long and 10 cm wide. Standing, a dancer's feet are 20 cm apart (middle to middle), never more than 70.

A figure starts and ends in one of these positions (middle of each shoe, heading):

| position | leader's L | leader's R | follower's L | follower's R | |
|---|---|---|---|---|---|
| `side` | 0, 0, 0 | 20, 0, 0 | 34, 0, 0 | 54, 0, 0 | side by side, both facing the same way, she on his right |
| `facing` | 0, 0, 0 | 20, 0, 0 | 20, 31, 180 | 0, 31, 180 | face to face, toes almost touching |
| `reversed_side` | 0, 0, 0 | 20, 0, 0 | -34, 0, 0 | -14, 0, 0 | side by side, she on his left |
| `hand_to_hand` | 0, 0, 0 | 20, 0, **-30** | -14, -26, 180 | -34, -26, **150** | side by side but facing opposite ways, left side to left side, each half a step past the other (Charleston); the left feet are free; the right leg, with the weight, turned 30 degrees towards the partner |
| `reversed_hand_to_hand` | 0, 0, **30** | 20, 0, 0 | 54, -26, **210** | 34, -26, 180 | the same, right side to right side; the right feet are free; the left leg, with the weight, turned |
| `face_to_face` | 0, 0, 0 | 20, 0, 0 | 20, 52, 180 | 0, 52, 180 | face to face in the Charleston: a foot's length between the toes, so that a foot finds room across between them (the Lindy Hop has `facing`) |
| `follower_behind_leader` | 0, 0, 0 | 20, 0, 0 | 0, -42, 0 | 20, -42, 0 | front to back, both facing the same way |
| `apart` | 0, 0, 0 | 20, 0, 0 | 20, 91, 180 | 0, 91, 180 | face to face, a jump apart, no hands |

At the end of the figure the table is read from the leader's last stand: his last foot and its heading say where his left foot would be and where he faces, and her
feet are then where the table puts them from there.

## What a foot does

- A **step** lands and takes the weight. The feet alternate: the other foot is free now and moves next. A step on the spot is still a step.
- A **touch** (`"kind": "touch"`) puts the free foot on the floor without weight, a **kick** (`"kind": "kick"`) swings it through the air (its place is the point of the floor
  under it at the count). The same foot stays free and moves again next.
- A step after which the weight is on **both** feet, the other foot having stayed where it is (the start of a mess around, a squat): one row, `"kind": "both"`. Either foot may go next.
- **Counts are beats**: on each the dancers do one thing, a step, a touch or a kick; what lies half way between two is an `&`. A beat on which a dancer moves nothing has no row for that dancer. A figure may end on such beats: `beats` counts them (a hold on 8: `beats` 8, no row on 8).
- Usually she moves the mirrored foot: his left is free when her right is. When both begin with the **same** foot, say so: `"follower_free_start": "L"` beside `"leader_free_start": "L"`.
- A jump that lands on **both** feet: two rows for that dancer on that count. After it either foot may go next.
- `3&` lands two thirds of the way from 3 to 4. Triple step = three steps in two beats (3 3& 4). Rock step = the free foot steps back on 1, the other in its place on 2 (the Charleston has none: its feet touch back on 1 and step forward on 2, the other foot never leaves the floor).

## How to do it

There are two ways of working; your task says which one it is.

- **Measured**: the couple turns, travels or changes places. All six steps below.
- **Plain**: the two stay on the spot (or walk straight on and back) and do not turn. Nothing needs to be measured: look at stills of every count (and two or three between the counts), at both
  times the figure is danced and in both views, decide for every count which foot does what, and write it with the numbers of the house style. Steps 1, 2 (without the ruler) and 6 below, and
  `review.py --side` instead of `floor/`.

Run the tools with `python3 KIT/dance/from_videos/NAME.py`; their first lines explain every option. Work in the folder you are told to write in.
Read `examples/pass/README.md` and `examples/cutoff/README.md` in that folder first, and look at their pictures: two figures from the stills to the finished footwork. In the first he only keeps time while she is
led past him; in the second the couple turns together and travels.

1. **The seconds.** Start from the count times you are given. For every count choose the still just after the foot has landed (0.03 to 0.12 s after), flat on the floor. If a count
   time is wrong, look at stills 0.07 s apart around it and correct it. Add `start`: the last moment before the first foot of count 1 leaves. When the two land a count at clearly
   different moments, give that count two stills (`"3"` and `"3 hers"`), each with the feet that have landed since the one before.
2. **Stills with a ruler.** Two sets, of every count, for each view that shows the feet (both, when there are two: the second phone settles what one leaves open):
   - wide, for the points of the room: `look.py EVENT --times 49.35,49.73,… --names start,1,… --view A --box 0.4,0.8,0.8,0.32 --px 1990 --cols 1 --rows 3 --ruler --out DIR --name wide`
   - near, for the shoes: `… --box "49.3:0.35,0.8,0.27,0.2 52:0.55,0.8,0.27,0.2" --px 990 --cols 2 --rows 3 --ruler --out DIR --name near` (the box glides along with the couple).
   The magenta numbers along the edges are **the video's own pixels**: every mark is in them. Read between the ticks; one pixel is about half a centimetre to one centimetre.
3. **Fixed points.** Choose 4 to 7 points that never move and that you see in nearly all the stills: the ends of planks near the couple (the short dark lines across the boards), the foot
   of a column, the end of the skirting board, the corner of a mat. `floor.NAME` when it lies on the floor, `room.NAME` higher up. They carry the measurement: the phone moves in the
   student's hand, and without them everything drifts by 20 to 30 cm. Never a reflection, a shadow or a person.
4. **Shoes.** In every still, for every shoe you can see: the back end and the tip of the sole where it meets the floor, on the shoe's middle line (one or two pixels above
   its lower edge). A heel that is lifted: mark where it would come down, with `"?"`. One end hidden: your best guess of it with `"?"` (from the trousers and the still before), or
   `null, null`. Quite hidden: leave the shoe out. Be careful which
   shoe is whose and which is left or right: follow each foot from count to count, do not guess from one still. The mirror on the wall shows the couple from behind, left and right swapped.
5. **Measure**: write MARKS.json (`measure.py` explains it) with `lands` for every count (every foot that steps or touches), `pivots` (a standing foot that has turned on its ball by more
   than 30 degrees since the still before) and `air` (a kicking foot), and run `measure.py MARKS.json --out DIR`. Look at the
   pictures it makes (`on_*.jpg`): the outlines must lie on the shoes. Where they do not, or where it lists marks that do not fit, look at the still again and correct the mark. Two or three rounds
   are enough: marks within a pixel or two, not perfection. `top.png` shows the floor from above; it must tell the same story as the video.
6. **Draft**: write the footwork in the house style below, as DRAFT.json, and run `review.py DRAFT.json --top draft_top.png`. A broken rule means that something was read wrong or that
   the draft is not yet in the house style. Compare draft_top.png with top.png count by count, then with the stills: the same foot, going the same way, on the same side of the partner,
   pointing the same way?

If the figure is danced more than once, read the clearest time, and look at another one for what it hides. Say what you could not see. A guess marked as a guess is worth more than a
confident mistake.

## The house style

The finished footwork is not a measurement. It is the figure as a teacher would draw it: clean, on a small floor. The measured floor says **which foot, which way, on which side of
the partner, how far round, who travels and who stays**. Then write it like this:

- Start exactly in the start position and end exactly in the end position.
- **Who travels.** Look at the measured floor: where are the middle of his feet and the middle of hers at the start, and where at the end?
  - *He only keeps time* (he faces the same way at the end, she is led past him or round him): he steps on the spot, each foot in its own place, L (0, 0), R (20, 0), heading 0, however
    much he drifts in the video.
  - *He turns as well, or the two go somewhere side by side* (a turn together, a half turn while both walk on): the way both of them travel belongs to the figure. Keep it at **about a third**
    of its real length, along the line of his front and back: 80 cm become 30, 145 become 50. Leave out what they drift sideways.
  - *In a pass he keeps his own line*: he turns on it, or goes forward or back on it, but the half step to the side with which he lets her by is left out. She is the one who goes round:
    about 35 to 40 cm beside him, on the side on which she passes.
  - When the two change sides on the way, they change sides in the draft too: where he stood, she ends, and the other way round.
- **How far apart.** Real couples dance half a metre to a metre apart, here they stay close: from the middle of his feet to the middle of hers 34 cm side by side, 31 face to face, and on every
  count between them 25 to 40, **in the direction measured on that count**. Only in the rock step of an open position do they go to 60. Their shoes never come nearer than 4 cm
  (review.py says so), their middles never nearer than 20.
- **Rock step**: straight, headings as in the start position even when a shoe already turns out for what comes. The free foot 30 cm straight back, then the other foot in its place. Side by side:
  his L (0, -30), her R (54, -30), then R (20, 0), L (34, 0). Face to face both go back from each other: his L (0, -30), her R (0, 61), then R (20, 0), L (20, 31). Only when the couple turns
  together on the next count (cutoff, circle) the other foot also goes back and closes beside the first: R (21, -31), L (35, -29).
- **Steps**: 15 to 45 cm; the one who goes round the outside, or crosses in front of the partner, takes the long ones (up to 60), the one in the middle of the turn takes small ones nearly on the
  spot. The middle step of a triple closes near the other foot. A triple that only keeps time is danced on the spot.
- **Headings** as measured on the count at which the foot lands, to 5 degrees; feet that point within 30 degrees of straight are straight. A foot that lands and then goes on turning on its ball:
  write the heading in the middle of that, or let the next landing of the foot show it. At the end of a turn the feet are parallel and straight (0, 90, 180 …). A dancer's two feet
  are rarely more than 90 degrees apart, so a half turn goes on over several steps (0, 80, 155, 180).
  "Straight" holds at the start, at the end and for one who does not turn; in the middle of a turn write what is measured.
- **The end always wins.** When a third of the travel, the partner's distance and the end position do not fit together, keep the end position and let the steps before it give way.
- To and fro face to face (pulled in, pushed out: a yoyo, a sugar push) both keep real steps forward and back at about half their size: he about 20 cm, she the same or a little more, the two 31 to
  40 cm apart, and up to 60 where they stretch.
- A standing foot that slides or turns by less than 10 cm or 30 degrees is left out: it has no row.
- Round to whole centimetres.
- A foot that goes round something (round the other foot, round the partner) has its way as `"via": [[x, y], …]`, one or two points it passes through. Round your own other foot you need not write it: `paths.py` does that at the end.
- A touch lands where it is measured, 20 to 45 cm from the standing foot; a kick's place is the point of the floor under the shoe at its furthest, 35 to 45 cm in front of the standing foot
  (or behind it).

### The Charleston

Much of it is danced on one leg while the other swings. One touch, step or kick in front on every beat: touch back 1, step forward 2, kick 3, step back 4. **There is hardly ever an `&`** (the user: "it's just a kick on the beat"): a leg that
swings back, hooks up behind or turns on its way to the next kick or step gets no row; the drawing turns the foot on its way by itself. Only a figure in which they really kick between two steps has one (the boogie: kick 3&, step 4). The same movement is always written with the same numbers, whoever reads it:

| the free foot | its place |
|---|---|
| kick in front | 40 cm ahead of the standing foot, on the free foot's own line (20 cm beside the standing foot's) |
| kick behind ("up behind", "hooks back", the knee bent) | 32 cm behind the standing foot, on its own line; in line with the standing foot when it crosses behind that leg |
| kick across, a little, or towards the partner | 35 cm ahead of the standing foot, right in line with it (20 cm in from the free foot's own line), pointing 25 degrees across |
| kick across and far out, away from the partner (the twenties kicks: the hips open with it) | 30 cm ahead of the standing foot and 25 cm past it on the other side, pointing 45 degrees across |
| kick across and high, in front of the partner | 50 cm ahead, 23 cm past the standing foot, pointing 25 degrees across; the partner's low kick beside it 30 cm ahead |
| touch in front | 28 cm ahead of the standing foot, up to 8 cm in from its own line |
| touch behind | 28 cm behind the standing foot, on its own line |

"Ahead" is where the dancer faces, at that moment. A foot kicks and touches in the direction in which it points.

- A row for every place at which the leg **arrives on a beat**: in front, across, a tap. None for a leg that swings back or up behind on its way, and none for a bounce
  of the standing leg. Kick or touch: a touch is on the floor on the count, with the heel or the toe, for a tenth of a second at least; a foot that brushes past is a kick.
- **Which way a kick goes** is the most important thing about it: straight on the foot's own line, right in front of the standing foot, or across it and out, towards the partner or away. A phone from the side
  hides it: use the phone that stands in front of or behind the dancer, or the next time they dance it. A shoe that hides the standing shoe is in line with it; one that shows on its far side is across.
  The toes point where the leg goes: across, not outwards.
- Out of half a turn into a kick, and out of a kick into half a turn, the foot goes **round** the standing one: give the row `via` points (his right foot from behind the standing left one at 0, 0 to a kick at 20, 40: `[[12, -20]]`; hand to hand
  `[[17, -8]]`; from the kick back behind it, turned: `[[18, -2], [10, -22]]`; through and across to -25, 30: `[[15, -18], [10, 15]]`; back from there: `[[13, 19], [11, -22]]`).
  **Never on a figure's first step:** where that foot comes from belongs to the figure before, which says how it gets out (`"leave"` on the element, `dance/README.md`). From the start position the first move goes straight.
- **Step or touch** shows in what moves next: the other foot, then it was a step; the same foot again, then a touch. Look at 12 stills a second (`look.py --strip`) whether the other foot ever leaves the floor; a heel that comes down, a knee that bends
  prove nothing. Look at it on the last two counts above all: rock step or touch behind, both leave the same foot free, so nothing else gives a mistake away.
- **Whoever turns steps, whoever stays touches.** In the side to side (kick, step) both kick; on 2 the one who turns half round towards the partner steps, heel to heel, and the one who does not turn only touches in place and keeps the foot. So the change between
  side by side and hand to hand needs no trick: one of the two does not turn.
- **Which way somebody turns:** write down what the chest shows, still by still: camera, right, away, left. That row is a turn to the **left** (the headings get smaller: 0, -90, -180, -270); camera, left, away, right is a turn to the right
  (0, 90, 180, 270). The place where a foot lands looks the same either way, so nothing else shows this mistake; two figures were written again from their landings alone, and both turned the wrong way.
- **A figure starts with the left foot wherever it can** (his; hers mirrored, or the same foot hand to hand): "it will be easier" (the user). Kick throughs: touch back, step forward, and the first kick through is on 3. **What only leads into a figure is not repeated with it:** when they dance it several times in a row, look whether every one begins alike; the second kick through follows the first one
  without a touch step, so the figure has two versions, one from the left foot with it and one from the right foot without.
- **Say where a foot lands from the partner's feet** before you write numbers: "her right foot in front of his left one, facing him"; and on which side of her own other foot it passes, in front or behind.
- **A foot that must go round the dancer's own standing foot (outside half a turn on the spot) is a sign that the step before landed in the wrong place**, mostly too near. Move that landing, do not draw the detour: in the bring back her right foot goes far out to
  the side, and the left one drops straight down (the user). **When the user's words and the stills disagree** (which way somebody turns, which foot), do what they say and put the contradiction first in the report, with the stills: the bring back was drawn turning
  left for two rounds because that was how it had been described, and the class had shown right all along. And turn a foot the short way: a row that turns it by more than 225 degrees is nearly always wrong.
- **A standing foot has no row, so it cannot turn.** When the body goes on turning on it and it then stands through several counts, write the landing with the heading it has when it stands (not the
  one at which it touched down): stepping onto the right foot with half a turn, facing 0 before and 180 after, is a landing at heading 180.
- **Half a turn on the spot**: the new foot lands behind the standing one, heel to heel, pointing the other way: he stands on L (0, 0, 0) and turns onto R (0, -26, 180); she the same on her side. So the
  next half turn brings him back to (0, 0), and nobody drifts.
- Kicks hand to hand, both on the same foot, from `hand_to_hand` (a teacher's drawing keeps these places every time). **The leg with the weight is turned 30 degrees towards the partner, the kicks go straight on** (the user: "the kick itself
  is still in the same direction, just the leg with weight is rotated"): every step that lands hand to hand has it, left foot +30, right foot -30. One who does not turn has no step there, so that foot stays as it was (the user's decision: "Leader foot stays").

  | | he stands on | his kick | she stands on | her kick |
  |---|---|---|---|---|
  | left sides together, left foot free | R 20, 0, -30 | L 0, 40, 0 | R -34, -26, 150 | L -14, -66, 180 |
  | both step on the left foot, half a turn anticlockwise | L 20, -26, -150 | R 0, -66, -180 | L -34, 0, 30 | R -14, 40, 0 |
  | both step on the right foot, half a turn clockwise | R 20, 0, -30 | as in the first row | R -34, -26, 150 | as in the first row |
- The legs that swing side by side keep to their own lines: at least 14 cm between his line and hers.
- Walks forward or back side by side: 22 cm each, the feet 20 cm apart sideways.
- The end position goes by the foot that carries the weight. A free foot that half a turn left behind goes on with the next move by itself; one that lies across, or ahead while the partner's does not, gets `"note": "loose"` on its last step, or the
  next figure begins turned.

## The draft

```json
{"name": "your best name for it", "start_state": "side", "end_state": "facing", "beats": 6, "leader_free_start": "L", "winding": true, "hands": [],
 "steps": [{"count": "1", "dancer": "L", "foot": "L", "x": 0, "y": -30, "heading": 0},
           {"count": "1", "dancer": "F", "foot": "R", "x": 54, "y": -30, "heading": 0}]}
```

`dancer` L = leader, F = follower; rows in the order of the counts, the leader's before the follower's; `leader_free_start` = the foot he moves first; `beats` = the figure's length in counts. A step that takes the weight has no `kind`. `hands` stays empty.
Both on the same foot: `"follower_free_start"` beside it. A foot that swings goes `{"count": "3", "dancer": "L", "foot": "R", "x": 20, "y": 40, "heading": 0, "kind": "kick"}`.
