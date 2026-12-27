# TODO

Work the user decided to do later. Add to it with the `/todo` command (`.claude/commands/todo.md`), which writes a todo
down without doing it. When one is finished, move it to "Done" with the date and the release number.

## Open

### Feet that move around each other, not through each other
- **Added:** 2026-10-19, by the user ("that is a todo that we will need to settle later", 2026-10-22).
- **What:** "during the dance the feet go through each other instead of moving around each other ... this needs to be a
  calculated offline (not in real time)". A moving foot should travel on a path around the other feet, and turn the way
  the step really turns, instead of a straight line that turns the short way round.
- **Context:**
  - Today every foot travels in a straight line and turns by the smallest angle (`Timeline.kt`, `dance/render.py`, the
    editor's port). An audit on 2026-10-19 found 30 of 107 moving steps passing through another foot, and 4 turns drawn
    the wrong way round (three of them 180-degree turns in the circle). The positions have changed since; rerun it.
  - The user's rules: a foot with weight on it never moves, not even to pivot; a moving foot keeps about 4 cm clear of
    every other foot; where a foot lands never changes.
  - The step codes already hold most of the information: the digit with L or R gives each step's turn, `X` crosses in
    front of the standing foot and `H` hooks behind it. The lurklurk notes are in `reference/lurklurk/lindyhop.zip`
    (git-ignored, copyright) for anything the codes leave open.
  - The plan proposed on 2026-10-19 (not agreed yet): a script in `dance/` computes one curve per moving foot and the
    turn direction, into a generated file kept apart from `skeletons.json` (with a fingerprint of each step, so stale
    entries show); `check.py` gets a sweep test along the curves; the storyboards draw the curves; then `render.py`, the
    editor and the app use them.
  - A hard example (user 2026-10-22: "the follower recapture is example of hard to solve feet collision"): in the
    recapture underarm pass she turns left under the raised hands, and her own feet pass through each other several
    times. The 2026-10-19 audit, made before the spacing changes, found three of her steps going through her standing
    foot: her right foot on 3 and 5&, her left on 5. Use it as a test case for whatever method is chosen.
- **Questions for later:** whether the plan above is the way to do it.

### Hands
- **Added:** 2026-10-19, by the user ("the hands is a whole research project that I don't want to get into now").
- **What:** which hands are held, where, and when, for every element, and drawing the arms again.
- **Context:** the hand data and the reach check (now a warning) are still in the skeletons; nothing draws them
  (`SHOW_HANDS` / `showHands` in `dance/draw.py` and the editor; the app's arm drawing, off since v17, was removed in
  the 2026-10-28 redesign, while its hand data, `Timeline.handsAt` and the composer's hand changes are kept).

### New elements: side to side, pass to arrow, arrow to side, mess around
- **Added:** 2026-10-22, by the user.
- **What:** "add elements side to side, pass to arrow, arrow to side ... add mess around". Four new elements to author as
  skeletons, so that they can be explored and used in compositions.
- **Context:** elements are written in `dance/author_skeletons.py` (run `python dance/diff.py` first), checked with
  `python dance/check.py --storyboard`, and reach the app through `tools/make_assets.py`. An element exists once per
  starting condition (state and the leader's free foot). The states defined today are `side`, `facing` and
  `reversed_side`; there is no "arrow" state yet. The lurklurk notes are in `reference/lurklurk/lindyhop.zip`.
- **Questions for later:** what "arrow" is (a position, and where each dancer stands and faces in it); what "side to
  side" is and which state it starts and ends in; which lurklurk page, if any, each element follows; whether "mess
  around" is danced by both, and from which position.

### Rewrite the circle
- **Added:** 2026-10-22, by the user.
- **What:** "rewrite circle". Author the circle element again rather than adjusting the current one.
- **Context:** today's circle follows lurklurk's Lindy Circle (`m_lindy_circle`), 8 beats from face to face to side by
  side, with counts 5 and 6 exempt from the collision rule as a close hold. It was placed for a 70 cm open position and
  adapted to the 31 cm one in v17 by moving it 10 cm closer from count 3 (`CIRCLE_DY`) and giving two of her steps their
  own spots (`CIRCLE_SPOTS`), all in `dance/author_skeletons.py`. The user removed the circle from the daily exercise on
  2026-10-19; the sub-composition "pass+circle" still uses it.
- **Questions for later:** what is wrong with the current circle, and how the user dances it (start, end, turn, where
  each dancer goes).

### From the first maintainer's backlog (handover section 9)
- Exercises graded by the sections of Slow Your Roll where the beat moves (harder) or does not (easier).
- A licence agreement with Laughing Manny before any public release; more real-band saxophone swing tracks.
- On-device tempo stretching (`PlaybackParams`) as the small-APK alternative to the shipped tempo variants.
- Elements not built yet: anything from `reversed_side`, the lead underarm pass from side by side.

### Path points, so that the legs do not cross
- **Added:** 2026-12-25, by the user, after the week 1 Charleston video: "your footwork here is phenominal. I would add points on the path so that the
  legs don't intersect, but we can deal with that later."
- **What:** `via` points on the drafts' steps wherever a foot's way crosses the dancer's other leg (`from_videos/paths.py` only keeps a foot from passing
  through the other foot).
- **Where it stands:** done for the feet of the whole Charleston in v93, also where two figures join (`python dance/from_videos/joins.py charleston`: none of 138 pairs touches). Not yet: Lindy Hop course 2.

### Fix the hallelujahs (Charleston, week 4)
- **Added:** 2026-12-25, by the user: "remove jump and hallelujahs I think you misunderstood this element completely, make it a todo to fix hallelujahs but for now just remove it completely."
- **What the user said about it before:** "step back in the start is touch, it starts usual touch step and then there is a turn and then the hallelujahs are just moving weight from one leg to the other without moving the legs. there is no kicks and
  no "&" beat here. the hallelujah can continue for as long as the dancers want. but there is no reason for you to continue it for more than two repetitions. note that this is a new orientation, front to back, which can be leader behind follower or
  follower behind leader. here it ends in follower behind leader (with left leg extended but that isn't important because the orientation is the same)."
- **Context:** in the week 4 class at 46.6 to 49.8 s and the way out until 51.6 s. The last draft is in the history (commit 2fd5d01, `dance/from_videos/drafts/week4_charleston/hallelujahs__...` and `out_of_the_hallelujahs__...`): do not start from it, it was
  misunderstood. The position `follower_behind_leader` is still in `positions.json`.
- **Questions first:** ask the user to describe it count by count, as they did for the side to side; that one was right at once.

### Fix the spins and the jump (Charleston, weeks 3 and 4)
- **Added:** 2026-12-25, by the user: "for now remove both spins and jump, they are broken I will fix them later."
- **Where they are:** set aside in `dance/from_videos/drafts/aside_charleston/`; the editor shows them on the page "from videos" under "Charleston: set aside until they are fixed". When one is right: into its week's folder and into that week's `routine.json`,
  then the daily exercise and the quick recap (`drafts/week_all_charleston/routine.json`). "spin into side by side" is a building block for the user, no element.

### Fewer elements, with the user's names
- **Added:** 2026-12-25, by the user: "You made way too many elements and they are very confusing. and their names are wrong."
- **What:** they choose and name on a private page ("Pick the elements": clips of all three courses). Then: drop what they skip, merge clips with the same
  name into one element, rename the rest, rebuild the daily exercises, release.
- **Where it stands:** the Charleston went through five rounds (v93): 12 figures under their names (see also the two entries above), what they skipped is gone, the side to side is a building block of 2 beats, the figures made of it that start hand to hand are called "hand to hand" (v95), the standing leg turned, the daily exercise 3 minutes. The two Lindy tabs wait for them (handover, section 13).

### The drafts from the class videos
- **Added:** 2026-12-24, by the maintainer (the user: "I upload the videos to you and you make the footwork based on
  those videos").
- **What:** the user looks at the 30 drafts of ten dances and the two daily exercises (in the app, or in the editor, page "from videos") and takes over what they
  want. The app shows them already, marked "draft" (v87).
- **Then:** run `tools/make_assets.py` and release, so that the mark goes; correct `READER.md` where the user moved
  things again and again (the house style is theirs).

### The Android app takes its screens' drawing from the shared engine
- **Added:** 2026-11-20, by the maintainer (the user: "try to have the shared part cover as much as possible").
- **Done so far:** since 2026-11-21 (v66) the Android dance floor runs the shared `DanceFloor`: `DanceFloorActivity` is
  its screen (a `FloorHost`), `Playback` its `FloorPlayer`. That switch was compiled on GitHub and read through, never
  run on a phone by the maintainer: if the Android dance floor behaves oddly, look there first.
- **What is left:** `FloorView` and `StepStrip` still hold their own copies of the drawing that `shared/` has
  (`FeetPainter`, `FloorPicture`, `StripPainter`). (`ExploreActivity` runs on the shared `ExploreModel` since v87.) Switch them
  over, so that a change is made once: an Android `Draw` on `Canvas`, the views as thin shells. The sound last
  (handover section 10).
- **Context:** until this is done, a change to the floor's drawing or to the explore list has to be made in both
  places.

### Adding songs: what is left
- **Added:** 2026-11-19 and 2026-11-20, by the user; the web page got "Upload…" on 2026-11-21 (v62, handover section 10).
- **What is left:** the same in the Android app (a file picker, the file's sound through `MediaCodec`, a copy in the
  app's storage, `Playback` taking tracks from there; the recognition is shared code). A way to remove an added song.
  More songs than "Like It Is" (the user sends the recording, the maintainer maps it: handover section 10). The
  artist of "Like It Is", for the window's list.
- **Not yet seen by anybody:** the real "Like It Is" being recognised (the session has its beat map and onset curve,
  not its sound). If the user's own file is refused, ask which words the window showed: "sounds like" means the
  curve half fits (another cut or release), "does not know" means it does not fit at all.

### The web front: what the Android app has and the page does not yet
- **Added:** 2026-11-20, by the maintainer.
- **What:** working without a connection once opened (a service worker). On an iPhone, the Google voice (its browser
  starts an audio element only from a tap, so the page falls back to the browser's own voice there; untried).
  (Done 2026-11-21: sideways and full screen, and an icon and a name for "add to home screen"; then the whole look of
  the app, screen by screen, with the help view's arrows.)
- **The other way round:** the Android app's own menus, switches and messages are Android's plain ones, and the page
  copies them. If the user wants them in the app's own look (black outlines, the pink highlight), change both.

## Done

- **2026-12-27, v94:** after a skip in a composition the dancers step in place, 0, 2 or 4 beats as the settings page says (2 to begin with), instead of the Charleston's basic
  of v93 and the switch of v68 (handover section 6). The rounds v88 to v93 are in the handover, section 13.
- **2026-12-25, v87:** the courses kept apart: a button with a graduation cap in the main page's top left corner chooses between Charleston, Lindy
  Hop and Lindy Hop course 2; the title smaller, with the course's name; each course has its own dances, daily exercise and quick recap; the
  drafts from the class videos are in the two new ones, marked "draft".
- **2026-12-24, the editor (no release):** the page "from videos", with the footwork read from ten class videos to look at,
  play and take over; `dance/from_videos/` does the next videos.
- **2026-12-24, v85:** where two figures join, a foot left behind by half a turn on the spot no longer turns the next one;
  a figure's end goes by the foot that carries the weight.
- **2026-12-24, v84:** the Charleston in the data, the checks, the editor, the videos, the web page and the app: touches,
  kicks, jumps, standing on both feet, held beats, both dancers on the same foot.
- **2026-11-25, v83:** "Share this app with this QR code!" above the share page's QR code.
- **2026-11-25, v82:** a share button on the main page (right of help, left of full screen): a page with the web
  page's address as a QR code and, under it, as a link that copies itself; the main page's left column wider (52
  parts to 48, from 38 to 62) so that no button got smaller.
- **2026-11-23, v81:** the hand hovers one second before every gesture (was two).
- **2026-11-23, v80:** the hints are a hand (Lucide's pointer): it hovers two seconds, then presses; ripples for
  the taps; for the swipes two circles round the fingertip, a slide with a trail, the finger lifting.
- **2026-11-22, v79:** the hints red, 0.8 opaque; the first 8 s after a dance opens; then a random 2 to 5 s after
  each showing, until the gesture is used (no stop after three: a best guess, told the user); the swipe down's top
  bar comes in twice as deep and stays out 1.5 times as long, with a little red arrow on it.
- **2026-11-22, v78:** three hints only (the tap, the swipe down, the swipe to the side): the bottom bar's two are
  gone; the swipe hints repeat every 4.6 s (half of 9.2); the hints that follow a move by a second wait for the
  first 14 s after a dance opens too.
- **2026-11-22, v77:** the swipe-down hint 1 s after a pause; after the swipe down, the hint to swipe to the side on
  the floor 1 s later, before the bottom bar's hints (the user: "like with a lag of 1 second").
- **2026-11-22, v76:** right after a pause the swipe-down hint comes at once; a new hint for the swipe to the side on
  the dance floor (the user: "there needs to be slide side to side hint").
- **2026-11-22, v75:** no hint in the first 14 s after a dance opens; a swipe hint is one slide, 10% slower; 9.2 s
  between a hint's showings (15% more than 8 s).
- **2026-11-22, v74:** the hints remade after the common practice for gesture hints (the user: "can you look it up
  online what is good common practice for such gesture hints and do that?"): eased movements of 200 to 500 ms, a
  fingertip that presses and lets go, the real bars making a little of the move, shown only after a few seconds
  without a touch, three times 8 s apart, cancelled by any touch, still pictures for reduced motion. Open with the
  user: whether three showings per idle stretch is right (they had asked for "every 4 seconds, never give up").
- **2026-11-21, v73:** a swipe up or down on the dance floor brings the bars when they are away and sends them away
  when they are shown (the user: "swiping up or down opens them and swiping up or down closes them").
- **2026-11-21, v72:** the hints after the user tried them: one quick animation (a swipe: two) every 4 seconds, four
  to five times quicker than v71's; the hint to play waits 4 s after a pause; a piece opens with its bars away and
  hints at the swipe down; Settings has "Show the dance floor's hints again".
- **2026-11-21, v71:** hints on the dance floor (the user: "the most minimalistic addition to the interface that will
  make it so that people will engage with it in the ways that they can"): five small pictures, one at a time, each
  with a flag that goes up for good when its gesture is used (handover section 6, "The hints"). Open with the user:
  whether the swipe to the left and right on the floor and the swipe up get hints too (asked on v71, not answered).
- **2026-11-21, v70:** the two face-to-face triple steps are counted 3, 3&, 4 and 5, 5&, 6 (they were written 1, 1&, 2;
  the user: "fix it"). Only the labels changed.
- **2026-11-21, v69:** the web page reads with Google's voice, as the Android app (the browser's own voice when
  Google does not answer); the lead-in after a swipe is two triple steps on the spot, four beats, instead of the rock
  triple triples of v66 (the user: "just 2 triple steps ... completely in place ... more like a pause"); "Rock
  Tripple Tripple facing" moved from the compositions to the building blocks; the underarm bringback became the
  follower underarm pass from face to face to side by side (only its name changed).
- **2026-11-21, v66:** "A lead-in of two rock triple triples after a jump while playing" (asked for on 2026-11-19, the
  user's answers of 2026-11-20, asked for again on 2026-11-21): after a swipe while a composition plays, the dancers
  dance two rock triple triples on the spot where the part starts, in its start position, and flow into it (one
  where only 6 beats of dance come before the part; handover section 6, "The dance floor"). Still a guess:
  compositions only (elements and building blocks loop and jump as before). Also in v66: a tap plays as well as
  pauses (no double tap); no edit button on the dance floor; the heart note without its second paragraph, the
  website and beer buttons hidden for now; the web page takes the full screen by itself at any tap, with the
  launcher's button to leave it; the Android dance floor on the shared `DanceFloor`.
- **2026-11-21, v67:** the lead-in's title names the part it leads to, from the swipe's first moment.
- **2026-11-21, v68:** the lead-in can be switched off on the settings page (the user: "make this feature toggleable
  in the settings so that it's possible to disable it"); off, a swipe goes straight to the part as before v66.
- **2026-11-21, v62 (web page):** "Adding songs: the listener's own files": the song menu's "Upload…", the window
  that lists the supported songs, the file chooser, the recognition by onset curve, the email for an unknown song.
- **2026-11-21, v61:** one tap pauses at once; "Play all" first and "Shuffle play" last in the song menu, the songs
  in the user's order; the voice says "yo-yo"; the web page laid out as the app, the heart page's website and beer
  buttons and the help view's arrows included.

- **2026-11-16, v40:** "Underarm circle: fix the foot placement": placed by the user.
- **2026-11-16, v40:** "Yoyo": YOYO (12 beats, side to side), written by the user from the "send out and bring
  back" copy.
- **2026-10-28, v19 (the redesign):** "the exploration floor's play honouring the snare and hi-hat toggles" (first
  maintainer's backlog) no longer applies: there is one dance floor, it plays on the music, the settings page chooses
  the drums and the mute button silences everything.
