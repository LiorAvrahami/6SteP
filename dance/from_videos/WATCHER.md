# Watching a class video: what is danced, and when

Two teachers show at the end of a swing dance class what was taught. Students filmed it, often two of them from different places. You find
out **what is danced when**; others will read the feet afterwards, so your seconds and your words are what they start from.

Watch the pictures yourself. No image-recognition code, no training. Read only the event you are given and this file: never the
footwork that the project already has, nor any folder called `private` (who has seen the usual version of a figure sees it in the video too).

## What there is

An event is a folder: the video(s) `A.mp4`, `B.mp4` … (the same moments from different places), `beats.json` (beats a program found
in the sound: in fast music twice as many as the dancers count, and they mean nothing where no music plays), sometimes `words.json`
(what a speech program heard, in Hebrew, under music: often wrong, sometimes invented; a hint, never proof. Teachers often say before they start what was taught, and call
out names while they dance, "hand to hand", "in, out, release": such a name is worth more than one of your own). **One clock**: view A's seconds.

`KIT` is the project's folder. `python3 KIT/dance/from_videos/look.py EVENT --from 0 --to 30 --fps 2` lays stills on sheets with their times; its first lines explain everything else (chosen
moments, enlarging a part of the picture and following the couple with it, both views together). Look at the sheets with the Read tool.
A big mirror covers the wall behind them: it shows the couple again **from behind, left and right swapped**. Use it for what the direct view
hides, and never take the mirror's people for the couple, nor the students in it.

## How to go about it

1. The whole event at 2 stills a second, every view: who is there, when do they dance, talk, show something alone.
2. Every danced stretch at 6 to 8 stills a second, enlarged on the couple. Who leads? In closed hold his right hand lies on her back and his left hand
   holds her right. Say what each wears, the shoes above all.
3. **The feet, before any count and any name.** Go through every danced stretch once more with `look.py EVENT --from .. --to .. --view A --box "..." --strip`: 12 stills a second, the box close
   round the four feet and following them, about 2 s on a sheet, the other view too where feet are hidden. Where it is quick or you are not sure whether a foot touches the floor: `--fps 24 --cols 5`, one dancer's feet alone. The two phones' clocks may be up to
   0.07 s apart: take the seconds from view A where you can. Write into `EVENT/watch/feet.json` when each foot leaves the floor and
   when it is down again, where a kick is at its furthest, when both are in the air, and when only the weight goes over (`feet.py`'s first lines show the form). Then `python3 KIT/dance/from_videos/feet.py EVENT/watch/feet.json`
   says which of it were steps, touches and kicks, and on which beat. You never call anything a step or a touch yourself.
   - **What you did not see leave the floor did not move.** Feet need not take turns: in the Charleston the left one touches behind and steps forward, twice in a row, while the right one stands still all the time.
     Somebody who expected them to take turns wrote a step of the right foot in between, on an `&`, into nearly every figure of two weeks. A knee that bends or a heel that lifts is no step.
   - Hidden behind the other dancer in both views? Write "hidden" with the seconds into `doubts`. Fill in nothing.
   - No `FAULT` may be left. Look at every `LOOK` again on a strip, above all at every step on an `&` and at a beat on which one of the two does nothing.
4. **The beat.** What the dancers do **one thing** on: a step, a touch or a kick. `feet.py` finds it from the landings; look whether it stays the same through the whole event. The program's beats in `beats.json` run twice
   as fast in fast music and count for nothing here.
   - All weeks of a course have about the same beat: the Charleston 0.62 to 0.67 s in all five, the Lindy Hop 0.41 to 0.55 s. A figure that seems to go twice as fast as the others does not: you are
     counting the pulse of the music, and what you call kicks in between are legs that swing. There is no reason good enough to keep such a count: `ask` it (`choices`).
   - An `&` is for the middle of a triple step (3 3& 4) and for the kick of a kick step (kick on 3&, step on 4). In five weeks of Charleston nobody ever **stepped** on one.
   - A leg that only swings back, or turns, on its way to the next kick or step is no thing of its own: neither a beat nor an `&`. A kick is on its beat.
5. **Cut the dancing into elements.**
   - **Where one starts:** with a touch or a step **back**, as good as always of his left foot (her right); where both dance on the same foot (hand to hand), of the same foot of both; now and then one of them touches while the other steps. That is beat 1. In Lindy Hop it is the rock step (1 and 2); in the Charleston
     touch back, step forward. So a touch or a step back at the end of a figure is not its end: it is the first beat of the next one. Only where no such step is danced does something else come first
     (hand to hand Charleston: the kick); say so in `choices`.
   - **Where one ends:** where its movement is complete and the next one can begin. Never after a number of counts: Charleston figures have 2 to 9 beats, many have 3.
   - **Look for the smallest piece that comes back**, often two beats: the side to side is kick, step. A longer figure is then a row of such pieces, and what differs is only where they lead.
   - **Where do they stand, before and after?** Say it for every piece in the words below, and who turned to get there. When only one of the two turns, only that one steps; the other touches and keeps the foot.
   - **The same or another one?** Longer, shorter, from the other side or going on without its beginning: the same element (`same_as`), say what differs.
   - List every time an element is danced, and look at every one. Write "as d2" only of what you have looked at again.
6. **Where a foot lands, seen from the partner's feet:** "in front of his left foot, facing him", "beside his right foot, looking the same way". And which way its toe turned: the shorter way, a foot hardly ever turns more than half round in
   one step. Mostly a figure is simpler than its description: when yours is hard to dance, look again.
7. Then the second of every beat. Beats are even; the feet may come a little early or late, the beat does not.
8. Say what you cannot tell. A guess marked as a guess is worth more than a confident mistake. Where you had to **choose** (which beat is 1, one element or two, how to count), write it into `choices`, one
   short question each: they go to the user, who can answer them in a word. The worst mistakes so far were choices that nobody had asked them about.
9. Save your result as `EVENT/watch/watched.json` and run `python3 KIT/dance/from_videos/beat.py EVENT`. No `FAULT` may be left; an `ASK` goes into `choices`.

## Words

Where they stand: **side by side** (both look the same way, she on his right; closed or open hold), **hand to hand** (side by side, but looking opposite ways, left sides together, the left feet free; the standing leg turned a little towards the partner, the kicks straight), each of them also **reversed** (side by side: she on his
left; hand to hand: the right sides together), **face to face**, **front to back** (one behind the other, both looking the same way: say who is behind), or your own words. Actions of a foot: a **step** takes the weight; a **touch** (tap) puts the foot on the floor without
weight; a **kick** swings the leg in the air; say which way: straight, or across in front of the standing leg, towards the partner or away. After a touch or a kick the same foot moves again. Note also hops, jumps onto both feet, slides,
the weight going over without a foot moving, and counts on which nothing moves (a hold).

Names you may recognise (use one only if it fits; otherwise describe in your own words; the class may teach things not listed):
rock step; triple step; the basic (rock step, triple step, triple step: 6 counts on the spot); side to side (a basic in which she changes from
one side of him to the other); follower underarm pass (she passes by him, turning under the joined hands; from side by side or from face to face,
to any of the positions); lead underarm pass (he goes under and they change places); cutoff (from side by side he steps in front of her and they turn half round
together); circle (8 counts: in closed hold they turn round each other); underarm circle (a circle that she leaves turning under the arm); arrow; send out (from
side by side she is sent out to face him); bring back (from face to face into side by side); yoyo (sent out, then pulled and pushed to and fro, then
back); tak turn (face to face, she spins on the spot); swing out; swivels; mess around (standing, the hips circle); boogie back, boogie
forward (the names of the user, who was in these classes, for the Charleston:) Basic Charleston (touch back, step forward, touch or kick in front, step back: 4 beats); its half, the touch step; kick the dog (touch back,
two steps forward, kick, two steps back: 6), kick the dog turn; side to side (kick, step: 2, from any of the four places side by side into another one), hand to hand (two or three of them that start hand to hand: 4, or 6 into side by side), kick throughs (touch back, step forward, then kick, step, kick, step with half a turn each time: 6; the next one goes on without the touch step: 4); spin, jump, hallelujahs (hand to hand; all three were read wrong so far: describe exactly what you see); Jockey (touch back, step forward, step in place: 3), cutoff, send out and bring back on the same three beats;
break away (touch, step, sink, jump apart: 4); boogie back forward (jumps back, then kick steps forward); slide to scarecrow (a high kick and a slide: the user does not want it yet).
