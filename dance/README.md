# dance/ — footwork skeletons, rule checks, video, editor

Built 2026-10-17, revised 2026-10-18 from the user's feedback. **Since 2026-10-25 the user writes every element by hand in
the web editor** (`python RunWeb.py`); the lurklurk notes are disconnected (the step codes, source tags and notes are gone
from the data), and the elements and compositions the daily exercise did not use then are set aside in `old_elements/`.

## What is here

| File | Role |
| --- | --- |
| `skeletons/` | **The element data, one file per element** (since 2026-10-25, so that several people can edit different elements and git merges them): `elements/<name>__<start state>__<free foot>__<end state>.json` holds one element's steps (count, dancer, foot, landing x, y, heading), `_states.json` the facing states. `model.load()` assembles the usual document; `model.save()` writes back only what changed. The editor writes it after every edit; `tools/make_assets.py` assembles one `skeletons.json` for the app. |
| `compositions.json` | Compositions and sub-compositions: named lists of entries (an element, a sub-composition such as RTT, or either "x N"); edited in the editor. |
| `courses.json`, `courses.py` | **The courses the app keeps apart** (since 2026-12-25): their names, colours and order, and what each is made of. `python dance/courses.py` lists it; `test_courses.py` checks that nothing taken over changes another course. See "Courses" below. |
| `old_elements/` | The elements and compositions set aside on 2026-10-25, with the retired lurklurk authoring script, its baseline and `diff.py`. See its README. |
| `model.py` | Shared model: units, rule constants, facing states, element lookup, composing a sequence of elements into a world timeline, compositions. |
| `check.py` | Checks every skeleton against the hard rules; `--storyboard` draws one PNG per skeleton into `out/` for review by eye. Exit 1 on any error. |
| `render.py` | Element names or `--composition NAME` -> MP4 with the music, timed on the track's beat grid. |
| `draw.py` | Feet as shoe soles (no arrow or letter, as in the app), bodies, arms (shared by the storyboards and the video). |
| `shoe.py` | The shoe-sole outline every picture uses: `draw.py`, `design/make_icon.py`, and a Kotlin copy in the app's `FloorView.kt`. |
| `editor/server.py`, `editor/index.html` | The web app on <http://127.0.0.1:8771> : element editor, composition viewer, and the drafts from the class videos. |
| `from_videos/` | **From class videos to footwork** (since 2026-12-24): how agents read a video, the tools for it, and the drafts of ten dances (Lindy Hop and Charleston). See its README. |
| `out/` | Storyboards and rendered videos (generated; safe to delete). |

## Commands

```
python dance/check.py --storyboard                      # rules + out/storyboard_<element>_<state>_<free>.png
python dance/render.py --list                           # elements that exist, by start state and free foot
python dance/render.py --composition "rock double triple step" --track hot
python dance/render.py "rock step" "left triple step" "right triple step" --start side --track sunday --out dance/out/x.mp4
python RunWeb.py                                        # the editor: starts the server and opens http://127.0.0.1:8771
```

Needs Python 3.11 with Pillow, and ffmpeg on the PATH (the video). Nothing else (`from_videos/` also numpy and scipy). Newer Pythons
accept things in an f-string that 3.11 does not even start with (the same quotes, or a backslash, inside its braces): compile what you
changed with 3.11 before you push.

## Courses (2026-12-25)

The user: "I want separation between the courses ... Like it's best to have separation between the courses." The button in the app's top left corner
chooses between them, in this order: Charleston, Lindy Hop, Lindy Hop course 2. Each has its own files in the app (`tools/make_assets.py` writes them
with `courses.build`), so its own elements, compositions, daily exercise and quick recap, and nothing added to one can change another.

- **Which course something belongs to:** `"course": "charleston"` or `"lindy2"` in the element or the composition, written by the editor ("edit…", the
  composition's own line, and "take over", which takes the course of the class). Without it, it is the first course's, "Lindy Hop".
- **Drafts:** a course also holds the drafts from its class videos that the user has not taken over (`from_videos/drafts/*/routine.json` says
  `"course"`), marked `"draft": true`; the app writes "draft" before where they start and end. `"taken_from"` in an element or a composition is the
  draft it was: the draft then stays away, also when the user has renamed it, and the draft dances go on with the user's figure.
- **Borrowed:** what a course's dances need of another course comes along (`"borrowed": true`), among the building blocks: exactly the versions they dance.
- **The app dances what the editor dances:** `courses.build` composes every composition and building block of the user's both ways, and
  `tools/make_assets.py` refuses to write anything when they differ. Two courses may have elements, building blocks or compositions of the same name; a
  composition finds its own course's building block first (`model.blocks_for`).
- **Explore's Elements list:** for "Lindy Hop" the user's own list, in the order they learned them (in `courses.json`; user 2026-11-15: the rock step and the triple
  step are building blocks, and so are the follower underarm pass from side by side; the one from face to face to face to face stays an element). A course
  without such a list shows every element of its own, in the order of its classes. The Charleston says instead which of its
  elements are building blocks (`"blocks"` in `courses.json`: all of 2 beats or less; `"names"` there would add longer ones); `courses.picks` makes the list from that, so a figure that the user renames stays an element.
- **Two compositions a course** (the user, 2026-12-25: "remove all the lesson by lesson compositions. we have two compositions: daily exercise and quick recap"). The class dances stay as running orders in the drafts, for the editor and the clips.
- **Set aside:** figures that are broken lie in a drafts folder whose `routine.json` says `"aside": true` (`from_videos/drafts/aside_charleston/`: the two spins and the jump, "I will fix them later"): the editor lists them, the app does not have them.
- **The daily exercise** of a course is its composition with "exercise" in the name; the quick recap is made from it when the course has none (the Charleston has its own since its exercise repeats every element). The Charleston's
  is 360 beats, "3 minutes on 120 BPM", and starts with the Basic Charleston five times (the user, 2026-12-25; a test in `EngineTest` holds both).
- **The way into a part after a swipe** while a composition plays is two triple steps on the spot, unless the course names an element for it: `"lead_in"` in `courses.json` (the Charleston: its basic; the user, 2026-12-26). It has to last four beats and to end as it
  begins; `courses.lead_in` follows a new name and refuses anything else, and `DanceFloor.basicInto` dances it from wherever the two stand.
- **A new course** is a new line in `courses.json`. After any change: `python dance/test_courses.py`, `python tools/make_assets.py`, `python tools/check_engine.py`.

## Elements (2026-10-18; set aside 2026-10-25)

Since 2026-10-25 `skeletons.json` holds only the elements the daily exercise (then "5 minutes exercise") uses: rock step (side L), triple step
(side L and R), rock back cutoff, follower underarm pass (side and facing), lead underarm pass, recapture underarm pass. The
others (rock step side R and facing, triple step facing, circle) are in `old_elements/skeletons.json`. The "built from" column
below is history: the lurklurk codes it names are no longer in the data.

One element = one name; it has one skeleton per **starting condition** (start state, which of the leader's feet is free), and
the app's dropdown picks the variant. In a composition the starting condition of an element is dictated by the end of the
previous one, so the composer picks the variant itself and refuses a sequence that has none.

| Element | Starting conditions | Beats | Built from |
| --- | --- | --- | --- |
| rock step | side L/R, facing L/R | 2 | lurklurk counts 1-2; back step 30 cm (guess); the right-foot variants are mirrors ("same for rock step") |
| triple step | side L/R, facing L/R | 2 | 6-beat rhythm; side by side it drifts 10 cm to the side of the free foot (user); facing it is m_closed_basic's side-close-side |
| rock back cutoff | side L | 6 | leader placed by the user in the editor: both feet back, lunge across her path, back onto his own line 45 cm ahead facing back; she swings round behind him onto his right (agent); both end facing back |
| follower underarm pass | side L, facing L | 6 | from side: user Q2, confirmed 2026-10-18 (she turns clockwise); from facing: she turns anticlockwise as in m_changing_places (FR1L, TL, FR1L, BL1L, TR, BL1L) while he follows her round from behind (a step forward turned 90 right and a triple, twice; user 2026-10-18) |
| lead underarm pass | facing L | 6 | Changing Places with the roles swapped (user Q3), confirmed 2026-10-18 |
| recapture underarm pass | facing L | 6 | user 2026-10-18 (working name), brings the couple back to side by side; he rocks and triples in place. Since 2026-10-19 she turns LEFT (user): her codes are m_changing_places' follower (FR1L, TL, FR1L, BL1L, TR, BL1L), she faces east on 4 and backs round onto his right |
| circle | facing L | 8 | m_lindy_circle, hinge-out exit |

## Conventions

- **Units**: cm. Natural stance 20 cm between a dancer's feet (user). Feet are drawn as shoe soles 26 x 10 cm (`shoe.py`): the
  pointed toe shows where the foot faces and sits on the big-toe side (drawing only; the editor still draws arrows).
- **Frame**: each skeleton is written in the frame of its start: the leader's left foot at (0, 0), heading 0 = +y = the leader's
  forward, +x = his right. Heading in degrees, clockwise seen from above (lurklurk's `R` is positive).
- **Facing states** (`states` in the JSON) fix all four feet relative to the leader's left foot:
  `side` (follower on his right, both facing the same way, his right shoe and her left shoe 4 cm apart = 34 cm between body centres, user 2026-10-19; it was 45, an agent guess),
  `hand_to_hand` (the Charleston: side by side, but facing opposite ways, left sides together, the left feet free: where the user's side to sides start), `reversed_hand_to_hand` (right sides together, the right feet free),
  `face_to_face` (the Charleston's own: the toes a foot's length apart, the user 2026-12-25; the first course's `facing` stays as it is), `follower_behind_leader` (front to back; no figure uses it at the moment) and
  `apart` come from `from_videos/positions.json` until the user takes a figure over that needs them;
  hand to hand **the leg with the weight is turned 30 degrees towards the partner** (the right one -30, reversed the left one +30) while the kicks go straight on (the user, 2026-12-25: "hand to hand is with the legs rotated like this").
  So a foot may point elsewhere than its dancer faces: who needs that direction asks `model.faces` (the leg that is out in a kick or a touch shows it), never the heading of the standing foot;
  `facing` (open hold, the facing shoes 5 cm apart toe to toe = 31 cm between centres, user 2026-10-19; it was 70, user Q5), `reversed_side` (follower on his left; defined, no element leads there now).
  Each state also lists its default hand connections and that the leader starts with his left foot free (6-beat_rhythm.html).
- **Lookup key** for a skeleton: (element name, start state, which of the leader's feet is free) = the element and its starting condition. Two courses may have an element of the same name and
  condition (the Charleston's "send out" is no Lindy Hop send out): the file's name then ends with the course, and a dance finds its own course's (`model.of_course`).
  Hers is the mirror of his unless the element says otherwise (`follower_free_start`, since 2026-12-24).
- **Counts**: musical labels (`1`..`8`, `3&`). A two-beat triple keeps its own numbering (5, 5&, 6). The `&` lands at the
  track's measured swing fraction of the beat (0.68 on Hot Swing, 0.69 and 0.71 on the two Laughing Manny tracks).
  The numbers are **beats**, and on a beat the dancers do one thing: a step, a touch or a kick (the user, 2026-12-25). **In the Charleston there is
  hardly ever an `&`** (the user, the same day: "it's just a kick on the beat ... yes, the leg does rotate as the kick happens. no need to separate the
  rotation from the movement"): a leg that swings back or turns on its way is no row. Only the boogie has it, where they kick between two steps.
  How the feet and the beat are read from a class video: `from_videos/feet.py`, `from_videos/beat.py`.
  An element may say where its `&` falls, `"and": 0.5`: the boogie's kicks come exactly half way between two beats, while the middle of a triple step waits
  for the music's swing.
- **A step** is count, dancer, foot, x, y, heading (since 2026-10-25; the lurklurk codes, source tags and notes are gone), and
  optionally `via`: the anchors of the foot's curved path from its previous place, `[[x, y], ...]` in the element's frame. The
  foot travels along a Catmull-Rom spline through its previous place, the anchors and the landing (the ends duplicated),
  walked by length; `"note": "weight"` on a step says that the foot stands there already and only takes the weight; the same algorithm in `model.curve_at` (videos, `render.py`), the editor's `curveAt` and the app's
  `Curve.at`. Without anchors the path is the straight line, as before. The composer moves the anchors with the element. `check.py` verifies that the feet alternate.
- **Touches, kicks, both feet** (since 2026-12-24, for the Charleston; the user: "you move the leg, but you don't transfer your weight
  to it"). A row may have a `kind`. None: a step, it takes the weight. `touch`: the free foot taps the floor. `kick`: it swings through the
  air, and its place is the point of the floor under it. After either the same foot is still free. `both`: the foot takes half of the
  weight and the other keeps half, so either may move next (a mess around, a squat). Two steps of one dancer on one count are a landing
  on both feet (a jump), after which either may move too. `beats` may be more than the counts need: a hold at the end. In the hand to
  hand Charleston both begin with the same foot (`follower_free_start`). The end position goes by the foot that carries the weight.
  **On its way into a kick or a touch the foot turns early**, near the standing one, and out of a kick late (`render.turned`, `Timeline.turned`, the editor's `turned`; other steps turn evenly along the way): so a kick needs no `&` for the turn,
  and two legs that kick between the partners do not sweep across each other. `via` leads the foot round the standing one.
- **The way out of a figure** (since 2026-12-26): `"leave": {"L": [[x, y], ...], "F": [[x, y], ...]}` on an element: the points that a dancer's free foot passes on its first move of the *next* element, in this element's own
  frame. For a figure that leaves a foot behind the other one (half a turn on the spot, the cutoff). The first step of a figure has no `via` for that: danced from the start position the foot would make the detour there too (the user: "for a brief second
  the follower right leg goes up at first"). The composers put it in front of the step's own `via` (`model.compose`, `Composer.compose`, where a step's `out` says how many of its points these are); `joins.py` finds the figures that need one.
  Drawn, in the videos, the editor and the app alike: a touch is the shoe's outline with a dot, and a ring spreads from it on the
  count; a kick is a white shoe a little larger, with a shadow. One set of rules in `model.py`, the editor's page and the shared engine
  (`DanceData.kt`, `Timeline.kt`), held together by `editor/test/acts_ref.json`.
- **Hands** (`hands` list per element: changes at a count, in force until the next change): `LL-FR` leader's left hand holds
  the follower's right; `LR-back` his right hand on her back; `FL-rshoulder` her left hand on his right shoulder; `LR-lhip`
  his right hand on her left hip; `LL-FR^F` the joined hands raised with the follower passing under them (`^L`: the leader).
  An empty list means no connection. Arms are drawn shoulder -> elbow -> hand; each has a maximum length (65 cm: agent guess)
  and no minimum, so the elbow is a slight outward bend. Since 2026-10-19 the arms and the body circles are not drawn
  (`draw.SHOW_HANDS`, `draw.SHOW_BODIES`; the app and the editor have the same switches): hands are set aside for now.
- **Weight and the free foot**: a state fixes the weighted feet and the headings strictly; the free foot's resting place is
  nominal. `check.py` warns if an element leaves a free foot more than 30 cm from its spot; the next element moves it from
  where it actually is.

## The rules and how they are checked (`check.py`)

1. A weighted foot never moves or rotates: by construction (a step moves only the stepping foot). So one who stands still while only the partner turns into or out of hand to hand
   keeps the foot as it is, 30 degrees off what the position says, until the next step (the user, asked about exactly this on 2026-12-25: "Leader foot stays"); `check.py` allows that (`STAYED_TOL_DEG`).
2. A dancer's two feet are never more than 70 cm apart: checked at every count.
3. The shoe outlines of the two dancers (`shoe.py`) stay at least 4 cm apart (`model.MIN_GAP`): checked at every count with
   `shoe.gap`. User 2026-10-19; until then 20 cm circles on the foot centres, which forbade the 4 cm side gap.
4. Body circles (diameter 20 at the midpoint of the feet) never overlap: checked at every count.
5. Exemption (user Q6): steps marked `exempt` where the notes explicitly describe a close hold (the circle's counts 5 and 6).
   The report lists every exempted overlap; only the circle's count 6 (bodies 19 cm) uses it.
6. Hands in reach (a warning since 2026-10-19: hands are set aside), end state reached (the follower's weighted foot matches the end state's geometry to 3 cm / 10 degrees),
   counts span the declared number of beats (an `&` lies inside its beat, the last one too).

A touch or a kick is made by the free foot and leaves it free; a foot in the air must keep clear of the partner's shoes too.

A failed check means the placements are wrong. There is no nudging, repulsion or correction layer anywhere; fix the data
or ask the user.

## The video (`render.py`)

- Before the first step both dancers stand in the neutral stance with the weight on both feet; the weight moves onto the
  foot that stays over 0.3 beat, ending as the first foot leaves (user 2026-10-19). The storyboard's start panel shows it.
- A foot lands exactly on its count. Its weight then ramps up over 0.3 beat (or 45 percent of the gap to the dancer's next
  step if that is shorter) while the other foot's weight ramps down. A foot travels only while its weight is zero: it is
  released when the other foot has taken the weight and arrives on its own count, with an ease-in-out. A replace does not
  travel. Opacity = weight, drawn over a grey silhouette at 0.2 (user Q7).
- Body circle = midpoint of the two feet, heading = mean of the feet's headings. Shoulders 18 cm either side.
- Camera: fixed if the whole sequence fits at 3.6 px/cm or more; otherwise it follows the couple, smoothed over 3 s.
- The dance starts on the first bar of the track that begins at or after 3 s (`--start-bar N` overrides); the start position is
  shown until then. The video ends one beat after the last step; the audio is cut there. If the dance runs past the end of the
  track the video stops where the music does and the renderer says so (Sunday Reflection is 2:34, Slow Your Roll about 2:10,
  Hot Swing 5:15). Rendering runs at about 40 frames per second, so a four-minute video takes about three minutes.
- Top left: the element being danced; top right: the count.

## The web app (`editor/`)

`python RunWeb.py` starts the server (ending any older one on the port) and opens <http://127.0.0.1:8771>. Three tabs at the
top of the right panel. **Every edit is saved to disk at once** (`skeletons/`, `compositions.json`); there is no save
button and no other version. The page knows the version of the files it read: when they changed meanwhile (another person,
the agent, another tab), the server refuses the save and the page merges its own changed elements into the newer files; with
nothing unsaved it picks up such a change by itself. Before saves the server keeps dated copies in `out/backups/` (also of
any save it refuses). The page warns when the server runs older code than the files on disk.

- **elements**: pick an element and its starting condition (the dropdown). The selection goes **count by count**: a click on a
  row selects the leader's and the follower's steps of that count (the feet step together), ctrl-click one foot alone,
  shift-click extends to the clicked count; the keys s, t, k and b make the selected steps a step, a touch, a kick or a stand on both
  feet (so do the "does" column and the right-click menu); up/down move to the previous or next count (wrapping round; the arrow keys never
  change a dropdown), shift+up/down grow the selection by a count, ctrl+shift+up/down shrink it. The floor shows each moving
  foot in grey where it was, with a dashed line to where it lands, the feet that stay in light grey with a coloured outline,
  and the feet of the last selected count with a dark outline. Left-drag moves a selected foot (1 cm); right-drag turns it
  **about the centre of its heel** (5 degrees, alt for 1; the heel stays, the toe swings). Ctrl-z undoes everything. Wheel
  zooms, dragging empty floor pans, "fit view" resets. "check" shows `check.py`'s output; "?" the help.
  **Writing elements**: "new element…" makes an element, or a new starting condition of an existing one when given its name
  (where it starts: state and free foot; where it ends; the steps: none, or a copy of any skeleton, moved rigidly to the new
  start and mirrored onto the other feet when the free foot differs). "edit…" changes the name and the states; "delete"
  deletes one starting condition (after a confirm that names the compositions that would stop composing). A turning step shows a curved arrow at the toe of the foot's previous place (clockwise or anticlockwise, with
  the degrees); a click on it makes the foot turn the other way round to the same landing. Headings keep their winding
  (since 2026-10-25 a heading of 370 is not 10: a foot turns by the raw difference, in the editor, the videos and the app;
  the composer carries a foot's full turns across element boundaries). Elements made before that are converted once, when
  the server starts or the page loads, so that every foot still turns the short way as it did (`model.unwrap_element`, the
  `winding` mark on each element); the server refuses saves from a page older than that. Right-click
  a count for a menu: insert a count after it (one beat later, each dancer's free foot in place; later counts move later
  just enough to stay a beat after it), insert a triple after it, make it half a count after the previous one, remove it; on the last
  count also "put her last step where the end position expects it" (her weighted foot where the end state puts it in the frame
  of the leader's last step, as check.py checks; her heading keeps its winding);
  right-click the column titles to insert a count before the first; "add triple" inserts a whole triple step (three
  counts N, N&, N+1: the free foot, the other foot, the free foot again, in place); "follower mirrors leader" (a checkbox, saved
  with the element as `mirror`): ticked, every change to a leader step also puts her matching foot in the reflected place,
  across the line halfway between them at the start (his left foot on her right); changes to her steps do not touch his;
  ticking and unticking change nothing by themselves. "½ after previous" turns the selected
  count into a half count after the previous one and moves every later count by the same amount; "remove steps" (or Delete) removes the
  selection; double-click a count to change it (every selected step of that count), the who cell to switch the foot. Steps
  stay sorted by count and `beats` follows the counts. The server refuses to save a duplicate (name, state, free foot), an
  unknown state or a bad count label; an element with no steps for a dancer is kept but cannot be played or shipped
  (`model.element_problem`; `tools/make_assets.py` refuses it).
- **How elements join** (the user's rule, since 2026-10-26; `model.couple_frame`, the app's `Composer.coupleFrame`): each
  element's start position is turned and moved so that it keeps the middle between the two weight-bearing feet (his and
  hers; until the same day the middle of all four feet) and the direction from the
  leader's middle (between his feet) to the follower's (between hers) as they really are. No weighted foot moves at the
  join; this only decides where the next steps land. So an element that ends somewhere a little different from what its
  ending says shares the difference between both dancers, instead of one of them jumping. The editor, the videos and the
  app all join this way (until then each element was placed from the leader's weighted foot). A free foot that is out in a touch or a kick,
  or was left behind by half a turn on the spot (more than 135 degrees), counts as if it stood where the position has it, seen from the other one (`model.stood`). So does a foot whose step has `"note": "loose"`: the follower's right foot lies across
  at the end of the Charleston's bring back and "aligns" with the next move (the user), and that must not turn the couple.
- **Versions that start alike** (since 2026-10-25): an element may have several versions with the same start (state and free
  foot) and different endings; a version is name + start + free foot + end. In a composition, each element entry has an
  "ends:" dropdown: "auto" (the default: the composer picks the first version that lets the rest of the sequence continue,
  worked out from the back, `model.compose` and the app's `Composer` alike) or a pinned ending among those that fit there.
  The pin is written in the entry: `triple step x2 → facing` (inside the parentheses of a quiet entry); the editor, the tools
  and the app read and write it the same way. The elements tab plays and renders exactly the version it shows.
- **compositions**: pick, create ("new composition"), edit (name, start state, repeat, add / reorder / remove entries with
  an "x N" count) and delete compositions; the file is saved as you go. An entry is an element, a **sub-composition** (a
  named list of elements that other compositions use by name, e.g. RTT = rock step, triple step, triple step; the checkbox
  turns a composition into one) or either "x N". Every row shows the starting and ending condition of the whole entry as
  dictated by the previous one; the add list only offers what can follow. The map strip lists the composed elements with
  their sub-composition group; the floor and the step flow show the composed timeline, read-only. "3 minutes exercise"
  ("5 minutes exercise" until 2026-11-16) is the daily routine, about 3 minutes (404 beats): as short as possible with
  as many elements as possible packed in, in the user's own order (its notes in `compositions.json` say why); "Quick
  recap" is every element once, in the order they were learned. Both always start with one rock triple triple.
- **play** (space bar too): the music runs on continuously (the whole track, looped, with a one-bar count-in) and the
  element or composition is danced on it, in the browser, with the same weight and travel model as `render.py`. If the
  dance alone would not loop (ending with the other foot free) the server pads it with triple steps
  picked by the composer from the end condition, named "triple step filler" on screen. A loop that closes (same state and
  free foot at its end) is chained for the whole track, so the dance continues from where the dancers are with no jump,
  and the camera follows the couple when the chain does not fit the floor. An element whose end state differs from its
  start (the passes) restarts from its start position each time, and the status line says so.
- **from videos** (since 2026-12-24): the drafts of `from_videos/drafts/`, dance by dance, to look at count by count and to play. "take it
  over" copies one figure into the user's elements, "take over the whole dance" its figures, the positions they need and the dance as a
  composition; what the user has already is never replaced, and ctrl-z takes it back. Before that click nothing of it is theirs. The last two
  dances of the list are the proposals for the daily exercises of the two new courses.
- **render video**: runs `render.py` on the chosen track and plays the mp4 in the corner of the floor. The file lands in `out/`.

The page's logic is covered by a Node test with a stubbed DOM (`node dance/editor/test/test_editor.js`: selection by count,
dragging, turning about the heel, undo, saving, variants, elements and steps editing, compositions editing, the timeline port
against `render.py`'s numbers). It reads frozen copies of the data in `editor/test/`, so editing the live data never changes
what it expects. `python dance/editor/test/test_files.py`: the server's requests never read the elements while they are being written.

## Known gaps

- Elements that do not exist yet: lead underarm pass from side by side, anything from reversed side. The Charleston and the second Lindy Hop
  course exist as drafts from the class videos (`from_videos/drafts/`) until the user takes them over; the app shows them as drafts.
