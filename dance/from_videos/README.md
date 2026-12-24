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
   `Workflow({scriptPath: "<project>/dance/from_videos/class_videos.js", args: {project, work, dances: [{event: "WORK/events/event01", folder: "week6_lindy", title: "Week 6 Lindy: ..."}]}})`
   Without that tool: one agent after the other with the same instructions, `WATCHER.md`, `WRITER.md`, `READER.md`, `CHECKER.md`.
4. **Back into the project:** copy the new dances from `WORK/drafts` to `dance/from_videos/drafts` and run `python dance/from_videos/check_drafts.py`: no fault, and look at every `LOOK` line.
5. **The review video**, the class video beside the moving footwork: `python dance/from_videos/beside.py WORK/events/event01 dance/from_videos/drafts/week6_lindy/routine.json --out WORK/week6_lindy.mp4`.
   Look at it yourself, then send it to the user privately; never commit it.
6. The user opens `python RunWeb.py`, page **from videos**: every dance with its figures, playing like their own; "take over" copies one figure, or the whole dance, into their elements.

## Who does what

| Step | Who | What comes out |
| --- | --- | --- |
| Watch | one agent per dance, `WATCHER.md` | who leads, every figure every time it is danced, the second of every count |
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

**Checks with fresh eyes** of the 53 drafts, each time by agents who had not seen the drafts being made: the plain figures 19 right, 9 with a small slip; the turning ones 12 right, 14 small, 1 wrong; those again after the
corrections 9 right, 13 small, none wrong. All of it was corrected; small slips can still be there.

## What was learned

- **Which foot is free** decides everything in the Charleston: both often stand on the same foot, and a kick or a touch does not change it. Follow it through the whole dance.
- Words alone are not enough: of 28 figures written from a description, 9 had a slip that the stills showed at once.
- Two phones are worth much more than one: what is hidden from one is mostly seen by the other.
- A foot that swings on the last count and goes straight into the next step is still a kick. Left out, the next figure began turned by 72 degrees (`check_drafts.py` says `LOOK`).
- The same figure danced twice is never danced the same; the clearest time is drawn, and the notes say what is larger in the video.

## The files

| File | Role |
| --- | --- |
| `drafts/<dance>/` | the drafts, one element per file, and `routine.json`: the dance's running order with the seconds in the video, and the whole dance as a composition |
| `positions.json` | three positions the Charleston needs and the user does not have yet: hand to hand, facing offset, apart. They come along when a draft is taken over |
| `class_videos.js` | the whole process |
| `WATCHER.md`, `WRITER.md`, `READER.md`, `CHECKER.md`, `examples/` | the agents' instructions; the examples are two of the user's own figures as they were measured |
| `events.py`, `look.py`, `sheets.py`, `measure.py`, `view3d.py` | videos into events; stills on sheets; marks on shoes into places on the floor; the drawn dancers laid over a still |
| `routine.py`, `review.py`, `figures.py`, `check_drafts.py`, `beside.py` | the running order; the rules for one draft; a sheet per figure; the rules for all; the review video |
| `score.py`, `fake_class.py` | for tests: a draft against the user's element; a pretend class video of a known dance |
