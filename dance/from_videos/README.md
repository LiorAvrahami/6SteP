# From class videos to footwork

The user films the end of a class, where the teachers dance what was taught, and has no time to write the footwork by hand. Here the videos become **drafts**:
elements in the same format as the user's own, which they look at in the editor and take over with a click, or not. Since 2026-12-24.

**Claude agents look at stills** of the video, as a person would. No image analysis and no trained model (the user's rule); what is said in the class only helps
(it is a guess of a speech program, in Hebrew, under music). A script finds which videos belong together, by their sound.

**Never:** put a video, or a picture cut out of one, into the project (it is public, and they show people); write into `dance/skeletons/` or `dance/compositions.json`
(only the user's click in the editor does); change an element of the user's to fit a video.

## The next class videos

`WORK` is a folder outside the project.

1. **Which videos show the same dance?** `python dance/from_videos/events.py VIDEO... --out WORK/events --beats PYTHON`
   One folder per dance: the videos on one clock (two phones of the same dance find each other by the sound), the beats, thirty stills a second. `PYTHON` is one that
   has librosa; without `--beats` there is no `beats.json`, and the watcher finds the counts by the steps alone. `--pairs` only says what belongs together.
   Optional: `words.json` in an event folder, `{"note": "...", "words": [{"w": "word", "t": second, "p": how sure}]}`; whisper `large-v3-turbo` with `language='he'` made the first ones.
2. **Lay out the known drafts:** copy `dance/from_videos/drafts` to `WORK/drafts` and make `WORK/orders`. What is known already is recognised and not drawn again.
3. **The whole process, one command** (Claude Code's Workflow tool; the first lines of `class_videos.js` explain the arguments):
   `Workflow({scriptPath: "<project>/dance/from_videos/class_videos.js", args: {project, work, dances: [{event: "WORK/events/event01", folder: "week6_lindy", title: "Week 6 Lindy: ...", course: "lindy2"}]}})`
   `course`: which course of the app it is (`dance/courses.json`).
   Without that tool: one agent after the other with the same instructions, `WATCHER.md`, `WRITER.md`, `READER.md`, `CHECKER.md`.
4. **Back into the project:** copy the new dances from `WORK/drafts` to `dance/from_videos/drafts` and run `python dance/from_videos/check_drafts.py` (and `joins.py <course>`): no fault, and look at every `LOOK` line; `paths.py` on them says no foot runs over the other one.
5. **The picking page**, every figure as a clip, the class beside the moving footwork and its beats in a row under it: `python dance/from_videos/pick.py PLAN.json --events WORK/events --out WORK/site`. Look at it yourself, beat by
   beat, then make it a private artifact of the user's: they keep, skip and name the figures there, and write what is wrong. Never commit it. (One whole dance as a video file: `beside.py`.)
   **Ask them, in the same message, the watchers' `choices`** (which beat is 1, one element or two, how to count): numbered, a word is enough for an answer. They were in the class.
6. **Into the app, as drafts** (since 2026-12-25): `python tools/make_assets.py`, then a release. The app's course shows them, marked "draft", until the user takes them over.
   A new figure can also go into the course's daily exercise, `drafts/week_all_<course>/routine.json` (put together by the rules in the notes of the user's 3 minutes exercise; no seconds, because it is in no video).
7. The user opens `python RunWeb.py`, page **from videos**: every dance with its figures, playing like their own; "take over" copies one figure, or the whole dance, into their elements.

## Who does what

| Step | Who | What comes out |
| --- | --- | --- |
| Watch | one agent per dance, `WATCHER.md` | who leads, how long a beat is, every figure every time it is danced, the second of every beat, and what only the user can decide |
| Write | one agent, `WRITER.md` | which figures are known, the running order, the figures danced on the spot |
| Read | one agent for up to three figures, `READER.md` | the figures that turn or travel: shoes marked in the stills, the floor measured from its boards and the mirror, then the house style |
| Join | one agent | everything together, one picture per figure |
| Check | agents who have not seen how the drafts were made, `CHECKER.md` | what is different in the video, count by count |
| Correct | one agent | those places looked at again and put right |

## How good it is

**The test** (2026-12-24): the user named what is danced in seven videos of figures that exist in the app. Four were for practice, the figures of videos 3, 5 and 7 were read without knowing the user's footwork,
and compared with it afterwards. A step counts as right within 15 cm, or 30 degrees.

| 7 figures, 140 steps | right | half of them within |
| --- | --- | --- |
| which foot, on which count | all | |
| place on the floor | 61 | 19 cm |
| place against the partner | 84 | 12 cm |
| how far turned | 98 | |
| *for comparison: nobody moves at all* | *40 / 39 / 85* | *27 / 37 cm* |

The rhythm, who goes where and who turns which way are reliable. **Distances are not**: teachers travel a metre where the user's footwork stays close, so the readers write the user's sizes, and the user moves what they
want elsewhere. The weakest figure was the yoyo (small, close, much hidden). There is no Charleston element of the user's yet to compare with.

**Checks with fresh eyes** of the first 53 drafts (they looked at feet, kicks and turns, not at the counting: nobody had asked them to), each time by agents who had not seen the drafts being made: the plain figures 19 right, 9 with a small slip; the turning ones 12 right, 14 small, 1 wrong; those again after the
corrections 9 right, 13 small, none wrong. A fourth round looked only at the kicks and touches: 307 of 332 right, 22 going another way than drawn, 3 a touch and not a kick, and 13 missing (a foot
up behind between a kick and the next step). All of it was corrected, but for five places the drawing cannot show or the stills do not settle.
Those 15 figures once more: 138 of 158 right, 11 corrected again (a kick with its toes the wrong way, a swing back before a kick), 9 left: standing feet that swivel, and guesses. Small slips can still be there.

**The one command by itself**, tried twice on dances whose drafts existed already, without showing it those:

| | Week 4 Lindy | Week 1 Charleston |
| --- | --- | --- |
| it took | 5 minutes, 3 agents | 19 minutes, 8 agents |
| figures, in the right order | all 6 | all 13 |
| feet and places | as in the drafts | as in the drafts; the turning figures within 7 cm, one step turned 40 degrees otherwise |
| the second of a count | half of them within 0.02 s, nine in ten within 0.06 s | |
| its mistakes | one sugar push taken for a smaller one that was known already | five rock steps at the end of a figure taken for a touch behind |
| what it saw better | | his kick in "walk walk kick" goes across, not straight |

Both lessons are in the instructions now: how to tell a step from a touch (since the user's second look: by what moves next, not by the heel), and which way a kick goes.

## What was learned

**From the user's first look at the drafts (2026-12-25).** They stopped at the second figure of week 2: "the numbers you write in the videos are misleading because they are not the beats". What had gone wrong, and what stops it now:

| What was wrong | Why | Now |
| --- | --- | --- |
| Four Charleston dances counted in half beats: a touch on 1, a step on 3, a kick on 5 | The beats that the program finds in fast music (184 a minute) were taken for the dancers' beats. The watchers even wrote "the feet act on every second beat only"; nobody drew the conclusion | WATCHER.md, 4: a beat is what the dancers do one thing on. `beat.py` finds half beats by itself: of 17 dances it stops exactly these four, and asks for a reason in a fifth |
| Every figure of week 1 began one step late: the touch back was its last beat, not its first | Where a figure starts was called "a choice", put on the music's accent, and noted under "doubts" | The user's rule is in the instructions: it starts with his step or touch back. `check_drafts.py` says `LOOK` when one ends with it; a choice is a question to the user now |
| The side to side was cut in the middle, after the turn out | "Charleston figures have 8 counts" stood in WRITER.md, so everything was cut by eights | A figure ends where its movement is complete, never after a number |
| 45 figures where there are about 30 | Every other length, ending and beginning got a name of its own | Same thing longer, shorter or going on = a version of one element; single steps are building blocks |
| Nobody saw it, the maintainer neither | The review video had a column for every movement: the mark jumped by half beats and by whole ones, but looked busy and right | A row of beats, all equally wide, in the review video and on the picking page |

**The test of the new instructions:** two fresh agents watched two classes again, knowing nothing of all this (and without the hints that came from those very classes). Week 2 Charleston: the beat 0.65 s, the basic with 4 beats from the touch
back, the side to side with 6 beats, ending on the very step the user had named, and six good questions. Week 4 Lindy, as a control: every figure and beat as before.

**From the user's second look, the same day** ("you seem to have a problem with the beat and locating the steps in time"):

| What was wrong | Why | Now |
| --- | --- | --- |
| A step of the other foot on `1&` at the start of nearly every figure of weeks 4 and 5 ("1 is touch, not step back", "there is no & beat here") | Feet were expected to take turns. The left one touches behind and steps forward, twice in a row; so that they would alternate, a step of the right foot was put in between. It had never left the floor: what was seen was a bending knee. Every round of checks passed it, because they asked "step or touch?" and nobody asked "did this foot move at all?" | The watcher writes down only which foot leaves the floor and when it is down again (12 stills a second, `look.py --strip`); `feet.py` says what of it was a step, a touch or a kick |
| Week 5 counted in pulses: 6 where there are 3 beats, and the legs that swing back called kicks | `beat.py` had asked whether these were half beats, and the maintainer had answered with a reason of their own | Only the user can answer that question. A dance a third faster than the others of its course is a `FAULT` |
| Long figures of 4 to 9 beats, each with a name, where there is one small piece | Looked for the longest thing that is danced, not for the smallest that comes back | The side to side is kick, step: 2 beats, from each of four places into two others. The figures are rows of it |
| The follower's steps in the send out and the bring back | Written as places on the floor, not as what a dancer would say | "In front of the left foot of the other one, facing them": first in words, seen from the partner's feet, then in numbers |
| Two figures turned the wrong way (found by the maintainer before the user saw them) | Written again from the landings alone, which look the same either way | READER.md: write down what the chest shows, still by still |

**The test of it:** two fresh agents read the two weeks that had been wrong, with the new instructions, knowing neither the user's notes nor the corrected footwork (and without what the instructions had learned from those weeks). One leak: the example
rows in `feet.py` were the first two seconds of week 4, so its touch and step at the start proves nothing; the examples are made up now. Both logs give the corrected steps: week 4 the touch and step at the start, the spin (touch, touch, step; the follower touch, step, step), the jump with 8 beats, the hallelujahs as weight only; week 5 the three beats of the Jockey, cutoff, send out and bring back, the four of
the break away, and which way the follower turns in each. What the test found wrong was the maintainer's: `feet.py` took the usual gap between two landings for the beat (0.61 s instead of 0.66 s); it now looks for the beat on which all of them fall together, follows music that drags, and takes a foot that lies on the floor while the weight rocks for what it is.
In Lindy Hop course 2 the same look at the triple steps found every step on an `&` real, and the seconds right.

**The third look** (a note on one card, meant for all): hand to hand the leg with the weight is turned 30 degrees towards the partner, while the kicks go straight on. The readers had seen feet that "swivel" and left it out, as drawings leave out
swivelling; here it belongs to the position. It stands in `positions.json` and in READER.md now. Three places had taken the standing foot's heading for the direction the dancer faces (the join of two figures, the end of a figure, the clips' camera); they ask `model.faces` now.

**The fourth look** (eight points after dancing the daily exercise in the app):

| What was wrong | Why | Now |
| --- | --- | --- |
| "you split the kicks into &'s, and really in charleston there are rarely any &" | A foot was drawn turning evenly along its whole way. Two inside legs with half a turn on their way swept across each other, and an extra swing on the `&` hid that | The drawing turns the foot near the standing one and swings the leg out straight (`turned`); the `&` rows are gone |
| Kick throughs began with the first kick through | It was cut where the kicks begin, not where the music and the feet do | It starts with the touch back, like everything that can: a figure starts on the 1, with the left foot |
| Side to sides began with the right foot, and ended in reversed side by side | The class's running order was followed, not what a dancer can use | They start with the left foot free, and lead back to side by side |
| The bring back: the right foot went behind the other one | Only the landing was written; the way there went round the wrong side, because face to face there was no room between them | "In front or behind" belongs to every crossing step; face to face is a foot's length apart in the Charleston |
| The spins, the jump and the hallelujahs | Read three times, and still not what is danced | Out of the app; `TODO.md` says what the user told about them |

The bring back took one round more, with a drawing on the maintainer's picture: "the follower's right leg on the second beat should go further to the right ... leaving room for the left leg to just go down and not around". The right foot had landed so near that
the left one had to go round it; the detour was drawn carefully, and it was the sign that the step before was wrong.

**The fifth look** (2026-12-26, while dancing with the app):

| What was wrong | Why | Now |
| --- | --- | --- |
| "bring back is wrong. just as send out is counter clockwise, bring back is clockwise. basically this is very similar to bring back in lindyhop" | The stills had shown the turn to the right (15.9 to 16.9 s: the right foot steps forward to the leader's right side, and the follower turns on it). The user had described it to the left, and that was drawn; the contradiction was only a remark in the notes | To the right. When words and stills disagree, it stands first in the report. And look whether the user already has the same figure in another course: their own Lindy Hop bring back had the answer |
| "in explore, basic Charleston, for a brief second the follower right leg goes up at first" | A curve that leads the foot out from behind the other one after a cutoff was written on the next figure's first step, so it was there from the start position too | The figure that leaves the foot there says how it gets out (`"leave"`); a test in `EngineTest`: every first move goes straight |
| "there shouldn't be a touch step between every two kick throughs" | The way into a figure was made part of the figure | Two versions: with the touch step from the left foot, without it from the right one |

- **Which foot is free** decides everything in the Charleston: both often stand on the same foot, and a kick or a touch does not change it. Follow it through the whole dance.
- Words alone are not enough: of 28 figures written from a description, 9 had a slip that the stills showed at once.
- Two phones are worth much more than one: what is hidden from one is mostly seen by the other.
- **Ask one question at a time.** Three rounds of "is this figure right?" passed kicks that went the wrong way; "where does every kick go?" found them in seven minutes.
- Rock step or touch behind at the end of a figure: both leave the same foot free, so only what the other foot does gives a mistake away.
- The same figure danced twice is never danced the same; the clearest time is drawn, and the notes say what is larger in the video.

## The files

| File | Role |
| --- | --- |
| `drafts/<dance>/` | the drafts, one element per file, and `routine.json`: which course it is, the dance's running order with the seconds in the video |
| `drafts/week_all_<course>/` | the course's two compositions, daily exercise and quick recap (the only ones: the user wants none lesson by lesson), and its building blocks in a row |
| `drafts/aside_<course>/` | figures set aside until they are fixed (`"aside": true`): in the editor, not in the app |
| `positions.json` | the positions the Charleston needs and the user does not have yet: hand to hand and the same reversed, face to face a foot's length apart, front to back (the follower behind the leader; for the hallelujahs), a jump apart. They come along when a draft is taken over |
| `class_videos.js` | the whole process |
| `WATCHER.md`, `WRITER.md`, `READER.md`, `CHECKER.md`, `examples/` | the agents' instructions; the examples are two of the user's own figures as they were measured |
| `events.py`, `look.py`, `sheets.py`, `measure.py`, `view3d.py` | videos into events; stills on sheets; marks on shoes into places on the floor; the drawn dancers laid over a still |
| `routine.py`, `review.py`, `figures.py`, `check_drafts.py`, `beside.py` | the running order; the rules for one draft; a sheet per figure; the rules for all; the review video |
| `feet.py` | what was seen of the feet (up, down) and what follows from it: steps, touches, kicks, the beat |
| `beat.py` | how long a beat is, and whether the counts fit it: on what was watched, before anything is drawn, and on the drafts |
| `pick.py`, `pick.html` | the picking page |
| `paths.py` | lets a free foot go round the standing one, where it was drawn through it |
| `joins.py` | every figure of a course after every figure that can come before it: where shoes still run into each other on the way |
| `score.py`, `fake_class.py` | for tests: a draft against the user's element; a pretend class video of a known dance |
