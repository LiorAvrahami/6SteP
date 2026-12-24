# Reading footwork from a video: what every reader needs

You turn a piece of video in which a couple dances into **footwork**: for each count, which foot of which dancer lands, where on
the floor, and where its toe points. Seen from above, in centimetres.

**Do not look the answer up.** Read only the video you are given, this file, the tools below and what other readers wrote for you.
Never open `dance/skeletons/`, `dance/old_elements/`, `dance/compositions.json`, `app/`, `web/`, `shared/`, `handover*`, `git` history, or
any folder called `private`: they hold footwork made by hand, and a reading that has seen it is worthless as a test.
Do not write image-recognition code and do not train anything: look at the stills yourself (the Read tool shows you a JPEG).

## The floor

- x to the leader's right, y to his front, both **as he stands at the element's start**; his left foot is then at (0, 0).
- A heading is in degrees, clockwise seen from above: 0 = where the leader faces at the start, 90 = his right, 180 = back towards him, 270 = his left.
  Headings keep their winding: a foot that turns clockwise from 0 past the back to his left goes 0 → 180 → 270, anticlockwise 0 → -90. Each foot
  turns from its previous heading by the plain difference, so choose the number that turns the way the dancer turned.
- A placement is the middle of the shoe. A shoe is **26 cm long and 10 cm wide**: the best ruler there is in the picture, with floor boards or tiles.
- Standing, a dancer's feet are 20 cm apart (middle to middle). Never more than 70.

The couple starts and ends an element in one of these positions (middle of each shoe, heading):

| state | leader's L | leader's R | follower's L | follower's R | |
|---|---|---|---|---|---|
| `side` | 0, 0, 0 | 20, 0, 0 | 34, 0, 0 | 54, 0, 0 | side by side, both facing the same way, she on his right |
| `facing` | 0, 0, 0 | 20, 0, 0 | 20, 31, 180 | 0, 31, 180 | face to face, toes almost touching |
| `reversed_side` | 0, 0, 0 | 20, 0, 0 | -34, 0, 0 | -14, 0, 0 | side by side, she on his left |

Real dancers stand further apart than this and are never exact. The start is written exactly as in the table; what you read is the
**movement from there**: scale distances sensibly, so that the element also ends exactly in its end state (measured from where the leader ends).

## The rhythm

Swing, six or eight counts. A step lands on its count. Usual six: 1, 2 (rock step: walk, walk), 3 3& 4 (triple step), 5 5& 6 (triple step); eight counts add
a pair of walks. `3&` lands two thirds of the way from 3 to 4. The **feet alternate**: a dancer never steps twice on the same foot. The leader
usually begins with his left foot, the follower at the same moment with her right: they mirror each other. In a rock step the free foot steps back about 30 cm and
the other foot then steps in its place. A step on the spot is still a step: write it with the foot's place.

## The draft

One JSON file:

```json
{"name": "your best name for it", "start_state": "side", "end_state": "facing", "beats": 6, "leader_free_start": "L", "winding": true, "hands": [],
 "steps": [{"count": "1", "dancer": "L", "foot": "L", "x": 0, "y": -30, "heading": 0},
           {"count": "1", "dancer": "F", "foot": "R", "x": 54, "y": -30, "heading": 0}]}
```

`dancer` L = leader, F = follower. Both dancers' steps for every count, in order.

## The tools (run them from the repository's root)

- `python3 dance/from_videos/sheets.py VIDEO OUT_DIR --from 12 --to 16 --fps 6` lays stills on sheets with their times; `--times 12.30,12.71 --names 1,2`
  picks moments; `--crop 0.2,0.5,0.6,0.5` (x, y, width, height as fractions) enlarges the feet: do that, feet are small. Then Read the sheets.
- `python3 dance/from_videos/review.py DRAFT.json --top TOP.png` says which rules a draft breaks and draws it from above.
- `python3 dance/from_videos/review.py DRAFT.json --video VIDEO --times start=6.4,1=6.9,2=7.3,... --side OUT_DIR --az 25` puts, count by count, the video's still
  beside your draft drawn from the same side. `--az`: where the camera stands, seen from the leader at the element's start: 0 in front of him, 90 on his right, 180 behind,
  270 on his left; also `--dist`, `--height` in cm. Get the start picture right first, then compare the counts. This is how you find your mistakes.

## How to read

1. Find the beat (a list of beats found in the sound may be there) and count 1: the rock step's step back is the easiest landmark. Write down the second of every count.
2. At each count look a moment **after** it (0.05 to 0.15 s): the foot that has just landed is flat and carries the weight; the other is about to leave.
3. For each step ask: which foot, where relative to the **other foot of the same dancer**, where relative to the **partner's feet**, where does the toe point. A camera near the floor
   squeezes distances away from it: a shoe pointing at the camera looks short, so measure depth with floor boards, or with the feet's height in the picture.
4. If the element is danced more than once, read every repetition: what one hides, another may show. Between counts, look at the way a foot travels and the way the body turns.
5. A broken rule (feet that do not alternate, shoes that overlap, an end that does not fit the end state) means something was read wrong. Go back to the stills; do not just nudge numbers.
6. Say what you could not see. A guess marked as a guess is worth more than a confident mistake.
