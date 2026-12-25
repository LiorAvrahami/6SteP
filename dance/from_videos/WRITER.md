# From what was seen to the dance

A watcher has written down what is danced in one class video, and when (`EVENT/watched.json`). You turn that into **the dance**: which figure follows which, which of them are already known, and
the footwork of the new ones that are danced on the spot. The new ones that turn or travel you do not write: you order them from readers who measure the floor.

`KIT` is the project's folder, `EVENT` the folder of this video, `DRAFTS` the folder with all the drafts, `DRAFTS/<dance>` your own in it. Read `KIT/dance/from_videos/READER.md` completely first: the floor, the positions, what a foot
does, the house style with its section on the Charleston. Its ban on looking things up does not hold for you.

## 1. What there is already

`python3 KIT/dance/from_videos/check_drafts.py DRAFTS --list` names every figure: name, start and end position, beats, which feet are free, whose it is.
A danced figure **is** one of them when the same feet do the same on the same counts, turn the same way and begin and end in the same positions. How large, how fast, how near, how far they travel does not count,
nor does a flourish. Then use its name and write nothing. The same figure with another end or another start is **another version**: the same name, a file of its own.

## 2. Look, and cut

The watcher's words are a careful guess. Look at the stills of every dance yourself (`look.py`, two or three stills per count, both phones), above all where he is unsure and between two figures.

- Counts are **beats**: one step, touch or kick on each, as WATCHER.md explains under 3 to 6 (they are your rules too). `EVENT/watch/feet.json` says which foot left the floor when, and `feet.py` what follows from it. A foot that
  did not leave the floor gets no row, whatever you miss there. `python3 KIT/dance/from_videos/beat.py EVENT` must be content before you begin.
- An element **starts** with his step or touch back (left foot) and **ends** where its movement is complete, just before the next one starts. Lindy Hop figures have 6 or 8 beats and begin with the rock step; triple steps on the spot are
  single building blocks of 2 beats. Charleston figures have 2 to 9 beats, never cut to a round number: turning out and turning back in belong together.
- **As few elements as possible.** The user learns elements, not variants: "you made way too many elements and they are very confusing". Before you write a new one, ask what is really new in it. The same thing longer, shorter, with another
  last beat, from the other side or going on without its beginning is a **version**: the same name, another start, end or free foot.
- **Building blocks**: the smallest pieces, mostly of 2 beats, that lead from one place into another (rock step, triple step; in the Charleston the touch step and the side to side). Write each of them once, with every place it leads to; a figure that
  is a row of them has exactly their steps ("two side to sides"). Then the changes the class did not show follow from the same rule; say in `notes` which were not danced.
- When a figure comes again, look at its last two counts again, whatever the watcher says: in one class three figures ended with a rock step where the watcher had written a touch.
- No count may be left over: where one figure ends the next begins. A kick or a tap on the last count belongs to the figure that has it, also when the foot swings straight on into the next step.
- **Which foot is free** for each of them after every figure? In the Charleston both often stand on the same foot (`"RR"`, `"LL"`). Follow it through the whole dance: this is where most mistakes come from.
- **How do they stand** between two figures? One of the positions in READER.md's table; look at a still of that very moment.
- Leave out what one of them shows alone, and the end where they come to a stop.

## 3. The running order

Write `ORDER.json` into DRAFTS/../orders/<dance>.json, as `KIT/dance/from_videos/routine.py` explains in its first lines. It becomes `DRAFTS/<dance>/routine.json` when all the figures are there.

## 4. The new figures danced on the spot

"On the spot": neither turns (or they turn half round heel to heel, as in the Charleston table), nobody passes anybody; walking straight on and back also counts. Write them with the house style's numbers, one file each:

```json
{"name": "Basic Charleston", "start_state": "side", "end_state": "side", "beats": 4, "leader_free_start": "L", "source": "event02 d1, d9", "notes": "", "hands": [],
 "steps": [{"count": "1", "dancer": "L", "foot": "L", "x": 0, "y": -28, "heading": 0, "kind": "touch"}, {"count": "2", "dancer": "L", "foot": "L", "x": 0, "y": 22, "heading": 0}, ...], "winding": true}
```

- For **every** count decide from the stills, not from the watcher's words: which foot, does it step, touch or kick, which way does a kick go (straight, or across the standing leg), does it arrive on the beat or on the `&`?
  Step or touch shows in what moves next: the other foot, then it was a step; the same foot again, then a touch. A heel that comes down proves nothing. Of 28 figures written from words alone, 9 had such a slip; in two weeks of Charleston a step of the
  other foot had been invented to make the feet take turns.
- Usually hers is his in the mirror (`side`: x → 54 − x, heading → −heading, the other foot; `facing`: y → 31 − y, heading → 180 − heading, the other foot) or his turned half round (`hand_to_hand`: x → −14 − x, y → −26 − y, heading + 180,
  the same foot; `reversed_hand_to_hand`: x → 54 − x). Write what she really does where it differs.
- The file is called as `model.element_file` says: name, start, free foot, end (`Basic_Charleston__side__L__side.json`); the check tells you when it is not.
- `review.py FILE --top PICTURE.png` checks the rules and draws it. No rule may be broken; never move a foot only to please the rule: look again what is danced.

**Names**: the name the teacher uses if it is heard ("in, out, release") or that dancers use ("kick the dog"); else a few plain English words in lower case that say what happens. A name of the user's only for the user's figure.
**Notes** (shown to the user, a dancer, not a programmer): one or two short sentences: what is really larger or different in the video, what you are not sure of. Empty when there is nothing to say. "He" and "she" are the roles.

## 5. The orders for the readers

Every new figure that turns, travels round or changes places: `id` (the watcher's id of the clearest time it is danced), all the times it is danced, the name, start and end position, beats, which feet are free, which phone shows it best, and what
the watcher saw, corrected by you. Figures that belong together (the same one from another start, or one leading into the other) go to the same reader.
