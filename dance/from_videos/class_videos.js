// From event folders (events.py) to checked footwork drafts, for Claude Code's Workflow tool. README.md says when and how to run it.
//   Workflow({scriptPath: '<project>/dance/from_videos/class_videos.js', args: {
//     project: '/home/user/6SteP', work: '<a folder outside the project>',            work/drafts: a copy of dance/from_videos/drafts, the new dances come beside the old
//     dances: [{event: '<work>/events/event01', folder: 'week6_lindy', title: 'Week 6 Lindy: ...', course: 'lindy2'}, ...], extra: ''}})
// The answer's "choices" are for the user: ask them (numbered, short) in the message that hands over the drafts.
export const meta = {
  name: 'class-videos',
  description: 'From class videos to footwork drafts: who dances what when, the figures, the feet, a check with fresh eyes, the corrections',
  phases: [
    { title: 'Watch', detail: 'one agent per dance: what is danced, the second of every count' },
    { title: 'Write', detail: 'the running order, the figures on the spot, the orders for the others' },
    { title: 'Read', detail: 'the figures that turn or travel, the floor measured' },
    { title: 'Join', detail: 'everything together, pictures for the checkers' },
    { title: 'Check', detail: 'fresh eyes compare every figure with the video' },
    { title: 'Correct', detail: 'what the checkers found, looked at again and put right' },
  ],
}
const { project, work, dances, extra = '' } = args
if (!project || !work || !dances || !dances.length) throw new Error('args: project, work, dances')
const T = `${project}/dance/from_videos`, DRAFTS = `${work}/drafts`
const s = (d) => (d ? { type: 'string', description: d } : { type: 'string' }), n = { type: 'number' }, list = (items, d) => ({ type: 'array', items, ...(d ? { description: d } : {}) })
const obj = (properties, optional = []) => ({ type: 'object', properties, required: Object.keys(properties).filter(k => !optional.includes(k)) })
const one = (...v) => ({ type: 'string', enum: v })
const where = d => `KIT = ${project}\nEVENT = ${d.event}\nDRAFTS = ${DRAFTS}\n`
const data = 'Your final answer is data for the one who runs this, not a message to a person.' + (extra ? '\n' + extra : '')
const facing = 'side by side | hand to hand (side by side, looking opposite ways) | either of the two reversed | face to face | front to back, and who is behind | own words; and which way each faces: to the mirror, to the camera, to the left or right of the picture'
const WATCHED = obj({
  leader: s('looks, clothes, shoes'), follower: s(),
  sound: obj({ music: s(), danced_bpm: n, beats_file: s('does beats.json match the dancers: every beat, every second beat, twice as slow, off, useless; where') }),
  segments: list(obj({ from: n, to: n, kind: one('couple dancing', 'solo dancing', 'talking', 'other'), what: s() })),
  beat: obj({ seconds: { type: 'number', description: 'how long one beat lasts: the usual time from one step, touch or kick to the next' }, beats_file: one('every beat of beats.json', 'every second beat of beats.json', 'does not fit', 'no beats.json'), why: s('how you found it; when beat.py asks, put the question into choices: only the user can say that such a beat is right') }),
  dances: list(obj({
    id: s('d1, d2, ...'), name: s(), name_fits: one('sure', 'likely', 'own words'), from: { type: 'number', description: 'the second of count 1' }, to: { type: 'number', description: 'the second of the last count' }, beats: n,
    count_times: { type: 'object', additionalProperties: n, description: '"start" (just before the first step) and every beat with a step, touch or kick, "3&" for what comes half way between two, in seconds of view A\'s clock' },
    start_position: s(facing), end_position: s(facing), what_happens: s('both dancers, count by count: which foot, who goes where, who turns which way and how far'),
    not_steps: list(obj({ count: s(), who: one('leader', 'follower', 'both'), foot: s(), kind: s('touch, kick, swing back, hop, jump, hold'), where: s() }), 'touches, kicks, hops, jumps, holds, and the legs that only swing back (on their &)'),
    same_as: s('id of the first time this element was danced, also when it is longer, shorter or ends otherwise this time (then say how), or empty'), best_view: s(), clarity: one('good', 'fair', 'poor'), hidden: s(),
  }), 'every figure, every time it is danced, in order'),
  taught: s('what this class seems to be about, in two sentences'), said: list(s(), 'names and words of the teachers that belong to a figure, with their second'),
  choices: list(s(), 'what you had to choose: which beat is 1, one element or two, how to count; one short question each, for the user'), doubts: list(s()), tool_problems: list(s()),
})
const WRITTEN = obj({
  order_file: s(), files: list(s(), 'the figures you wrote'),
  readers: list(list(obj({ id: s(), name: s(), start_state: s(), end_state: s(), beats: n, free: s('L, R, LL or RR'), danced: list(s(), 'the ids of all the times'), best_view: s(), what: s('what is danced, count by count, as you saw it'), notes: s() })),
    'the figures to be measured, up to three per reader'),
  left_out: list(s()), new_positions: list(s(), 'a position that none in the table fits: where the feet stand'), doubts: list(s()),
})
const READ = obj({ figures: list(obj({ id: s(), file: s(), name: s(), how_sure: one('good', 'fair', 'poor'), rules_kept: { type: 'boolean' }, differs_from_order: s('where the stills contradict the order (positions, length, free feet), or empty'), doubts: list(s(), 'in plain words, for a dancer') })), tool_problems: list(s()) })
const JOINED = obj({ fits_together: { type: 'boolean' }, faults: list(s()), changed: list(s()), figures: list(obj({ picture: s(), name: s(), from: s(), to: s() }), 'as figures.py listed them') })
const CHECKED = obj({ figures: list(obj({
  picture: s(), name: s(), from: s(), to: s(), verdict: one('right', 'small differences', 'wrong'),
  differences: list(obj({ count: s(), who: one('he', 'she', 'both'), foot: one('L', 'R', 'both'), drawn: s(), seen: s(), fix: s('what the drawing should show instead, in one sentence'), evidence: s('view and seconds of the stills that show it'), sure: one('sure', 'probably', 'guess') })),
  not_visible: s('counts and feet you could not see in any view, or empty') })) })
const CORRECTED = obj({ fits_together: { type: 'boolean' }, corrected: list(obj({ name: s(), count: s(), was: s(), is: s() })), not_taken: list(obj({ name: s(), count: s(), why: s() })), still_unsure: list(s(), 'what the user should look at first, in plain words') })
const chunks = (a, k) => a.reduce((o, x, i) => (i % k ? o[o.length - 1].push(x) : o.push([x]), o), [])

return await pipeline(dances,
  d => agent(`First read ${T}/WATCHER.md completely and follow it.\n${where(d)}Put every file you make into ${d.event}/watch/ (look.py's --out).\nThe feet come before any count and any name: ${d.event}/watch/feet.json, and feet.py without a FAULT. Go through the whole event and return the result: every element every time it is danced, with the second of every beat. The seconds matter: others will look at the stills you name. Before you hand in: beat.py must be content with your counts.\n${data}`,
    { label: `watch:${d.folder}`, phase: 'Watch', schema: WATCHED, effort: 'high' }),
  (w, d) => w && agent(`First read ${T}/WRITER.md completely and follow it.\n${where(d)}<dance> = ${d.folder}, its title: ${d.title}, its course: ${d.course} (both go into the order for routine.py)\n\nThe watcher's log of the feet is ${d.event}/watch/feet.json. The watcher's result; save it first, as it is, as ${d.event}/watched.json:\n${JSON.stringify(w)}\n\nPut stills into ${d.event}/write/. Write ${work}/orders/${d.folder}.json and the figures on the spot into ${DRAFTS}/${d.folder}/, and return the orders for the readers.\n${data}`,
    { label: `write:${d.folder}`, phase: 'Write', schema: WRITTEN, effort: 'high' }).then(o => o && ({ w, o })),
  async (x, d) => {
    if (!x) return null
    const read = await parallel(x.o.readers.filter(r => r.length).map(figs => () => agent(`You read footwork from a class video. First read ${T}/READER.md completely, then both examples it names.
${where(d)}
Your figures (they belong together, so write them in one manner); YOUR FOLDER for each is ${d.event}/read/<id>:
${JSON.stringify(figs, null, 1)}

${d.event}/watched.json has the seconds of every count for every time a figure is danced, and says who is who. The order is a careful guess, not the truth: correct it where the stills say otherwise, and say so.
All of these turn, travel or change places: way of working "measured", steps 1 to 6, marks.json and floor/ in YOUR FOLDER. Then go through the house style line by line, the section on the Charleston included. The finished file: ${DRAFTS}/${d.folder}/<name>__<start>__<free>__<end>.json,
with "source" ("${d.folder} " and the ids) and "notes" (one or two short sentences for a dancer: what is really larger or different in the video, what you are not sure of). review.py must say that all rules are kept. About a quarter of an hour per figure: two rounds of marks, one draft, its check, one correction.
Before you hand in, look once more at each draft beside the stills, count by count: the right foot, going the right way, on the right side of the partner, pointing the right way, and a step, touch or kick as in the video?
${data}`, { label: `read:${d.folder}:${figs.map(f => f.id).join(',')}`, phase: 'Read', schema: READ, effort: 'high' })))
    return { ...x, read: read.filter(Boolean) }
  },
  (x, d) => x && agent(`Put one dance together. The figures are written; read the first lines of ${T}/routine.py, ${T}/check_drafts.py and ${T}/figures.py.
${where(d)}
1. python3 ${T}/routine.py ${d.event} ${work}/orders/${d.folder}.json --out ${DRAFTS}/${d.folder}/routine.json    must say that everything fits together
2. python3 ${T}/check_drafts.py ${DRAFTS}    no fault in ${d.folder} (faults in other folders are not yours: another dance may be unfinished); for a LOOK line of ${d.folder} look at the stills of that last count: a free foot that swings or touches then gets its row
3. python3 ${T}/paths.py ${DRAFTS}/${d.folder} --mend    lets a free foot go round the standing one, not through it
4. python3 ${T}/figures.py ${DRAFTS}/${d.folder} --out ${d.event}/sheets
Where something does not fit (a name spelt differently, a wrong free foot, another length or end), find out from ${d.event}/watched.json and the readers' remarks below which side is right, and correct the order file or the figure's head; never change a step without looking at the stills (look.py).
The writer said: ${JSON.stringify({ left_out: x.o.left_out, new_positions: x.o.new_positions, doubts: x.o.doubts })}
The readers said: ${JSON.stringify(x.read)}
${data}`, { label: `join:${d.folder}`, phase: 'Join', schema: JOINED, effort: 'medium' }).then(j => j && ({ ...x, j })),
  async (x, d) => {
    if (!x) return null
    const found = await parallel(chunks(x.j.figures, 5).map((part, k) => () => agent(`First read ${T}/CHECKER.md completely and follow it.\n${where(d)}SHEETS = ${d.event}/sheets\nBegin with point 0: was every foot that is drawn as stepping really off the floor? Check only these figures: ${part.map(f => `${f.picture} ${f.name} (${f.from} to ${f.to})`).join('; ')}.\nPut your stills into ${d.event}/check${k + 1}/.\n${data}`,
      { label: `check:${d.folder}:${k + 1}`, phase: 'Check', schema: CHECKED, effort: 'high' })))
    return { ...x, checked: found.filter(Boolean).flatMap(c => c.figures) }
  },
  (x, d) => {
    if (!x) return null
    const open = x.checked.filter(f => f.verdict !== 'right' || f.differences.length), sum = { folder: d.folder, title: d.title, taught: x.w.taught, danced: x.w.dances.length, orders: x.o, readers: x.read, joined: x.j, checked: x.checked }
    if (!open.length) return { ...sum, corrected: null, choices: x.w.choices }
    return agent(`Fresh eyes have compared the drafts of one dance with the video; put right what they found. First read ${T}/READER.md completely (its ban on looking things up does not hold for the drafts of this dance).
${where(d)}
What they found: ${JSON.stringify(open)}
Look at the stills they name yourself before you change anything (look.py; put yours into ${d.event}/correct/). Change a step only where you see it too; keep the house style, the start and end positions and every rule. Where the drawing cannot show it (the two stand too close for it, a standing foot swivels), leave the step
and say it in the figure's "notes", in a few plain words for a dancer. If a start or end position changes, the figures before and after it and ${work}/orders/${d.folder}.json change too; then run routine.py again.
At the end: python3 ${T}/routine.py ${d.event} ${work}/orders/${d.folder}.json --out ${DRAFTS}/${d.folder}/routine.json, python3 ${T}/check_drafts.py ${DRAFTS} (no fault in ${d.folder}), python3 ${T}/paths.py ${DRAFTS}/${d.folder} --mend (a row that you moved first loses its "via") and python3 ${T}/figures.py ${DRAFTS}/${d.folder} --out ${d.event}/sheets; look at the pictures of what you changed.
${data}`, { label: `correct:${d.folder}`, phase: 'Correct', schema: CORRECTED, effort: 'high' }).then(c => ({ ...sum, corrected: c, choices: x.w.choices }))
  })
