# One figure, from the stills to the footwork

A follower underarm pass from side by side to face to face, 6 counts, danced once at 49.35-52.03 s, seen by one phone.
In the picture: she wears red shoes and stands nearer to the camera, he wears white ones. Both begin facing the right of the picture.

1. The stills, wide and near, of start, 1, 2, 3, 3&, 4, 5, 5&, 6 with the ruler. They show people and are not in this public project; the numbers below tell the story without them.
   (Whoever has the video, the first of the first course: `look.py EVENT --times 49.35,49.73,50.20,50.64,50.92,51.10,51.55,51.82,52.03 --names start,1,2,3,3\&,4,5,5\&,6 --view A --ruler --px 990 --cols 2 --rows 3`.)
2. `marks.json`: what was read off them. Fixed points: four plank ends (p1 to p4, always the far end of the little dark line), the end of the
   white skirting board (corner), the two ends of the column's foot (colL, colR). Shoes: heel and toe; `null` where trousers or the partner hide an end; `"?"` where the heel was up.
3. measure.py also draws its answer back on the stills (`on_A_01.jpg` ...). The outlines lay on the shoes: the marks are good. A typical mark is 1 pixel off.
4. `top.png` and `floor.json`: the measured floor.
5. `element.json`, `element.png`: the finished footwork, as the teacher's own collection has it.

How 4 became 5:

| count | measured (his front is up) | written |
|---|---|---|
| 1 | both step back: his L from y 55 to -34, her R from 54 to -37 | his L (0, -30), her R (54, -30): a rock step is 30 cm |
| 2 | his R and her L stay or shift by a few cm | R (20, 0), L (34, 0): in place |
| 3 3& 4 | he goes forward by 35 to 50 cm and never turns: that is the couple's drift | L (0, 0), R (20, 0), L (0, 0): on the spot |
| 3 3& 4 | she walks forward past his right side: R at y 57, L closes at 48, R at 94, pointing 0 to -30 | R (54, 18), L (39, 27), R (51, 41, -5): the same walk, a third of the length, the middle step closing |
| 5 | her L lands in front of him, at y 132, already turned out by 17 | L (34, 60) heading 65: in front of him, half way round |
| 5& | her R lands beside it, pointing 125 | R (1, 36) heading 180: she has turned right round to face him |
| 6 | her L closes, pointing 151, a metre in front of him | L (20, 31) heading 180: exactly the end position, 31 cm in front of him |
| 5 5& 6 | his feet on the spot | R (20, 0), L (0, 0), R (20, 0) |

She turns clockwise (her headings grow: 0, 65, 180): she turns past the camera, which stands on the couple's right.
