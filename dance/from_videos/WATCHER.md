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
2. Every danced stretch at 6 to 8 stills a second, enlarged on the couple, then on the feet.
3. Who leads? In closed hold his right hand lies on her back and his left hand holds her right. Say what each wears, the shoes above all.
4. **Find the beat before you count.** For the user, who was in the class, a beat is what the dancers do **one thing** on: a step, a touch or a kick. Take the stretch they dance most
   evenly, write down the seconds of ten things in a row, and see how far apart they usually are: that is a beat. In all the classes so far it lasted 0.41 to 0.65 s. The music
   of the Charleston pulses every 0.33 s, but its dancers do one thing on every second pulse: count that, not the pulse.
   - Something half way between two beats gets an `&`: the middle one of a triple step (3 3& 4), the quick second step of a rock step in fast music (1 1& 2).
   - A leg that only swings back on its way to the next kick is no thing of its own, and never a beat: `not_steps`, with its `&`.
   - Lindy Hop figures danced to that fast music (a send out or a cutoff with kicks in place of the triple steps) have a step or a kick on every pulse and keep their 6 or 8 beats. `beat.py` will ask; that is the reason.
   - When every second number stays empty you have counted half beats. Write into `beat` how long it is and how you found it.
5. **Cut the dancing into elements.**
   - **Where one starts:** with a step or a touch **back**, as good as always of his left foot (her right). That is beat 1. In Lindy Hop it is the rock step (1 and 2); in the Charleston
     touch back, step forward, touch or kick in front, step back (1 2 3 4), or a quick rock step in place of the touch (1 1& 2). So a touch or a step back at the end of a figure
     is not its end: it is the first beat of the next one. Only where no such step is danced does something else come first (hand to hand Charleston: the kick); say so in `choices`.
   - **Where one ends:** where its movement is complete and the next one can begin: who turned out has turned back in, who went away is back or has arrived. Never after a number of counts: Charleston
     figures have 2 to 9 beats. Two halves that only make sense together (kick and turn out, kick and turn back in) are **one** element.
   - **The same or another one?** Longer, shorter, with another last beat, from the other side or going on without its beginning: the same element (`same_as`), say what differs. Steps that go on as long as
     one likes (walking forward and back) are single steps: name them, "touch back, step forward x3, touch forward, step back x3".
   - List every time an element is danced. Look at its last two beats every time: what ends with a touch once may end with a step the next time. Write "as d2" only of what you have looked at again.
6. Then the second of every beat: the moment the foot takes the weight, touches, or the kick is at its furthest. Beats are even; the feet may come a little early or late, the beat does not.
7. Say what you cannot tell. A guess marked as a guess is worth more than a confident mistake. Where you had to **choose** (which beat is 1, one element or two, how to count), write it into `choices`, one
   short question each: they go to the user, who can answer them in a word. The worst mistakes so far were choices that nobody had asked them about.
8. Save your result as `EVENT/watch/watched.json` and run `python3 KIT/dance/from_videos/beat.py EVENT`. No `FAULT` may be left; an `ASK` needs a good reason in `beat`.

## Words

Positions: **side by side** (both face the same way, she on his right; closed or open hold), **reversed side by side** (she on his left), **face to
face**, **one behind the other** (tandem), or your own words. Actions of a foot: a **step** takes the weight; a **touch** (tap) puts the foot on the floor without
weight; a **kick** swings the leg in the air; say which way: straight, or across in front of the standing leg, towards the partner or away. After a touch or a kick the same foot moves again.
**Step or touch? Look a tenth of a second after the count.** A step back: its heel comes down and the front foot gets light, its sole lifts for a
moment. A touch: only the ball or the heel lands, and the other foot stays flat. Note also hops, jumps onto both feet, slides, and
counts on which nothing moves (a hold).

Names you may recognise (use one only if it fits; otherwise describe in your own words; the class may teach things not listed):
rock step; triple step; the basic (rock step, triple step, triple step: 6 counts on the spot); side to side (a basic in which she changes from
one side of him to the other); follower underarm pass (she passes by him, turning under the joined hands; from side by side or from face to face,
to any of the positions); lead underarm pass (he goes under and they change places); cutoff (from side by side he steps in front of her and they turn half round
together); circle (8 counts: in closed hold they turn round each other); underarm circle (a circle that she leaves turning under the arm); arrow; send out (from
side by side she is sent out to face him); bring back (from face to face into side by side); yoyo (sent out, then pulled and pushed to and fro, then
back); tak turn (face to face, she spins on the spot); swing out; swivels; mess around (standing, the hips circle); boogie back, boogie
forward; breakaway; jig walks; Charleston: the basic (touch back, step forward, touch or kick in front, step back: 4 beats), kick the dog (touch back,
two steps forward, kick, two steps back: 6), side to side (touch back, step, kick, step turning half out, kick, step turning back in: 6), side by side (rock step 1 1&, step, kick, step), hand to hand
(kick, step turning, kick, step turning: 4), tandem, kick-throughs.
