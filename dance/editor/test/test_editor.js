// Logic test of dance/editor/index.html's script under Node with a stubbed DOM (no rendering checks).
// It reads frozen copies of the data (skeletons_fixture.json = the 14 elements of 2026-10-23, compositions_fixture.json), so
// the elements the user adds or edits in the editor never change what it expects.
const fs = require('fs');
const path = require('path');
const ROOT = path.resolve(__dirname, '..', '..');   // dance/
const html = fs.readFileSync(ROOT + '/editor/index.html', 'utf8');
let js = html.match(/<script>([\s\S]*)<\/script>/)[1];
js = js.replace('(function () {', 'globalThis.__editor = (function () {');
js = js.replace(/\}\)\(\);\s*$/, '  return { get undo() { return undo; }, get sel() { return sel; }, get data() { return data; }, get ei() { return ei; }, get view() { return view; }, get mode() { return mode; }, get compView() { return compView; }, get comps() { return comps; }, px, world, elem, standsAtEnd, endExpected, flipTurn, curveAt, parseEntryFull, makeEntry, get arrowHits() { return arrowHits; }, get anchorHits() { return anchorHits; }, buildTimeline, placementAt, weightsAt, actAt, heelOf, get overlayKind() { return overlayKind; } };\n})();');

class El {
  constructor(tag) { this.tagName = tag.toUpperCase(); this.listeners = {}; this.children = []; this._cls = new Set(); this.classList = { add: c => this._cls.add(c), remove: c => this._cls.delete(c), has: c => this._cls.has(c), toggle: (c, on) => on ? this._cls.add(c) : this._cls.delete(c) }; this.style = {}; this.value = ''; this.textContent = ''; this.title = ''; this.width = 1000; this.height = 700; this.disabled = false; this.src = ''; this.max = '0'; }
  addEventListener(t, fn) { (this.listeners[t] = this.listeners[t] || []).push(fn); }
  dispatch(t, ev) { (this.listeners[t] || []).forEach(fn => fn(Object.assign({ preventDefault() {}, target: { tagName: 'BODY' } }, ev))); }
  appendChild(c) { this.children.push(c); return c; }
  // as in a browser, HTML written into an element makes new elements: the ids it names start fresh (no listeners left over)
  set innerHTML(v) { this._html = v; if (v === '') this.children = []; for (const m of String(v).matchAll(/id="([^"]+)"/g)) delete els[m[1]]; }
  get innerHTML() { return this._html; }
  get className() { return [...this._cls].join(' '); }
  set className(v) { this._cls = new Set(String(v).split(' ').filter(Boolean)); }
  querySelector() { return null; }
  getBoundingClientRect() { return { left: 0, top: 0, width: 1000, height: 700 }; }
  getContext() { return new Proxy({}, { get: (o, k) => (k in o ? o[k] : () => {}), set: (o, k, v) => { o[k] = v; return true; } }); }
  scrollIntoView() {}
  play() { return Promise.resolve(); }
  pause() {}
}
const els = {};
const SELECTS = new Set(['element', 'track', 'compState', 'addElement', 'variant', 'feStart', 'feFree', 'feEnd', 'feFrom']);
const document = {
  getElementById: id => els[id] || (els[id] = new El(id === 'floor' ? 'canvas' : SELECTS.has(id) ? 'select' : (id === 'compName' || id === 'compRepeat' || id === 'feName') ? 'input' : 'div')),
  createElement: tag => new El(tag),
  addEventListener: (t, fn) => document._l.push([t, fn]), _l: [],
  dispatchKey: ev => document._l.filter(x => x[0] === 'keydown').forEach(x => x[1](Object.assign({ preventDefault() {}, target: { tagName: 'BODY' } }, ev))),
};
const window = { addEventListener: (t, fn) => window._l.push([t, fn]), _l: [], dispatch: (t, ev) => window._l.filter(x => x[0] === t).forEach(x => x[1](Object.assign({ preventDefault() {} }, ev))) };
let saved = null, rendered = null, savedComps = null, composeCalls = [];
const saves = []; let refuseOnce = false;   // what was saved in which order; a save that is refused once because the file changed on disk
// two dances as they come from the class videos, for the page "from videos": a figure the user has, one that needs a position the
// user does not have, one the user dances differently, and one more
const DRAFTS = (() => {
  const mine = JSON.parse(fs.readFileSync(path.join(__dirname, 'skeletons_fixture.json'), 'utf8')).elements, copy = nm => JSON.parse(JSON.stringify(mine.find(e => e.name === nm)));
  const s = (count, dancer, foot, x, y, heading, kind) => ({ count, dancer, foot, x, y, heading, ...(kind ? { kind } : {}) });
  const past = { name: 'walk past', start_state: 'side', end_state: 'hand_to_hand', beats: 2, leader_free_start: 'L', source: 'class 1', notes: 'Not sure of count 2.', hands: [], winding: true,
    steps: [s('1', 'L', 'L', 0, 10, 0), s('1', 'F', 'R', 54, 10, 0), s('2', 'L', 'R', 20, 40, 0, 'kick'), s('2', 'F', 'L', 34, 40, 0, 'kick')] };
  const tap = { name: 'tap', start_state: 'side', end_state: 'side', beats: 1, leader_free_start: 'L', source: 'class 2', notes: '', hands: [], winding: true, steps: [s('1', 'L', 'L', 0, 20, 0, 'touch'), s('1', 'F', 'R', 54, 20, 0, 'touch')] };
  const circle = copy('circle'); circle.steps[0].x += 5;
  return { states: { hand_to_hand: { desc: 'right side to right side', feet: { 'L.L': [0, 0, 0], 'L.R': [20, 0, 0], 'F.L': [54, -26, 180], 'F.R': [34, -26, 180] }, leader_free: 'R', hands: ['LR-FR'] } },
    dances: [{ title: 'Class 1', course: 'second', figures: [{ e: copy('triple step'), at: [3] }, { e: past, at: [12.3, 75], file: 'walk_past.json' }], compositions: [{ name: 'Class 1', start_state: 'side', repeat: 1, elements: ['say: hello', 'triple step', '(walk past x2 → hand_to_hand)'], notes: '', dances: [[], [null], ['walk_past.json', 'walk_past.json']] }] },
      { title: 'Class 2', figures: [{ e: circle, at: [5] }, { e: tap, at: [null] }], compositions: [] },
      { title: 'Class 3', course: 'second', figures: [{ e: { ...copy('triple step'), beats: 3 }, at: [7], file: 'triple_step.json' }], compositions: [] }] };   // the other course's own triple step
})();
let strictCompose = false;   // the fake server composes only what is on its disk
const COURSES = { default: 'first', courses: [{ id: 'second', name: 'Second course' }, { id: 'first', name: 'First course' }] };
const fetch = async (url, opts) => {
  if (url === '/api/courses') return { ok: true, json: async () => JSON.parse(JSON.stringify(COURSES)) };
  if (url === '/api/drafts') return { ok: true, json: async () => JSON.parse(JSON.stringify(DRAFTS)) };
  if (refuseOnce && url.startsWith('/api/save')) { refuseOnce = false; return { ok: false, status: 409, text: async () => 'conflict' }; }
  if (url === '/api/skeletons') return { ok: true, json: async () => JSON.parse(fs.readFileSync(path.join(__dirname, 'skeletons_fixture.json'), 'utf8')) };
  if (url === '/api/compositions' && !opts) return { ok: true, json: async () => JSON.parse(fs.readFileSync(path.join(__dirname, 'compositions_fixture.json'), 'utf8')) };
  if (url === '/api/compositions' && opts) { savedComps = JSON.parse(opts.body); saves.push('compositions'); return { ok: true, text: async () => 'saved' }; }
  if (url === '/api/compose') { const req = JSON.parse(opts.body); composeCalls.push(req);
    if (req.elements.join(',') === 'rock step,triple step,triple step' && req.repeat === 4 && req.start_state === 'side') return { ok: true, json: async () => JSON.parse(fs.readFileSync(path.join(__dirname, 'comp_rdts.json'), 'utf8')) };
    // a draft of one triple step: two versions start alike (side, left foot free) and end apart
    if (req.elements.length === 1 && /^triple step/.test(req.elements[0]) && req.start_state === 'side' && !req.pad)
      return { ok: true, json: async () => ({ steps: [], start: {}, start_hands: [], end_state: 'side', end_free: 'R', length: 2, errors: [],
        elements: [{ name: 'triple step', start: 0, beats: 2, start_state: 'side', end_state: /facing/.test(req.elements[0]) ? 'facing' : 'side', free: 'L', end_free: 'R', end_options: ['side', 'facing'] }] }) };
    // a tiny fake for drafts: one element per entry, no geometry
    if (strictCompose) { const disk = new Set((saved || JSON.parse(fs.readFileSync(path.join(__dirname, 'skeletons_fixture.json'), 'utf8'))).elements.map(e => e.name)), blocks = new Set(req.sub_compositions.map(s => s.name));
      const gone = req.elements.filter(t => !/^say:/.test(t)).map(t => t.replace(/^\(|\)$/g, '').replace(/ *→.*$/, '').replace(/ x\d+$/, '')).filter(n => !disk.has(n) && !blocks.has(n)); return { ok: true, json: async () => ({ steps: [], elements: [], start: {}, start_hands: [], end_state: req.start_state, end_free: 'L', length: 0, errors: gone.map(n => `no skeleton for '${n}'`) }) }; }
    const st = req.start_state; const errs = req.elements.includes('circle') && st === 'side' ? ["no skeleton for 'circle' starting from state 'side'; stopping"] : [];
    return { ok: true, json: async () => ({ steps: [], elements: [], start: {}, start_hands: [], end_state: st, end_free: 'L', length: 0, errors: errs }) }; }
  if (url === '/api/save') { saved = JSON.parse(opts.body); saves.push('elements'); return { ok: true, text: async () => 'saved' }; }
  if (url === '/api/render') { rendered = JSON.parse(opts.body); return { ok: true, json: async () => ({ ok: true, url: '/out/test.mp4', log: '' }) }; }
  if (url.startsWith('/api/track/')) return { ok: true, json: async () => ({ swing: 0.67, duration: 60, bars: [4], beats: Array.from({ length: 100 }, (_, i) => i * 0.5) }) };
  if (url.startsWith('/music/')) return { ok: true, arrayBuffer: async () => new ArrayBuffer(8) };
  if (url === '/api/version') return { ok: true, json: async () => ({ stale: false }) };
  return { ok: true, text: async () => 'stub' };
};
const vm = require('vm');
const ctx = vm.createContext({ document, window, fetch, console, Math, JSON, Date, Set, Promise, setTimeout, clearTimeout, encodeURIComponent, confirm: () => true, requestAnimationFrame: () => 0, cancelAnimationFrame: () => {} });
vm.runInContext(js, ctx);
const E = ctx.__editor;
const $ = id => document.getElementById(id);
const tick = (ms = 60) => new Promise(r => setTimeout(r, ms));
const near = (a, b, tol = 0.05) => Math.abs(a - b) < tol;
function assert(c, msg) { if (!c) { console.error('FAIL:', msg); process.exitCode = 1; } else console.log('ok  :', msg); }

(async () => {
  await tick(120);
  const NSK = 14, NEL = 7, NCO = 5, NSUB = 3;
  assert(E.data && E.data.elements.length === NSK, 'loaded ' + NSK + ' skeletons');
  assert(els['element'].children.length === NEL, 'the element dropdown lists ' + NEL + ' merged elements');
  assert(E.comps.length === NCO, 'loaded ' + NCO + ' compositions');
  // variants: triple step has 4 starting conditions
  els['element'].dispatch('change', { target: { value: 'triple step' } });
  assert(E.elem().name === 'triple step' && E.elem().start_state === 'side' && (E.elem().leader_free_start || 'L') === 'L', 'triple step selected: variant from side, left foot free');
  assert($('variant').children.length === 4, 'the starting-condition dropdown lists 4 options for the triple step');
  $('variant').dispatch('change', { target: { value: '1' } });
  assert(E.elem().start_state === 'side' && E.elem().leader_free_start === 'R', 'option 2 = side, right foot free');
  $('variant').dispatch('change', { target: { value: '3' } });
  assert(E.elem().start_state === 'facing' && E.elem().leader_free_start === 'R', 'option 4 = facing, right foot free');
  els['element'].dispatch('change', { target: { value: 'rock step' } });
  assert(E.elem().name === 'rock step' && E.elem().start_state === 'facing' && E.elem().leader_free_start === 'R', 'changing the element keeps the starting condition when it exists');
  els['element'].dispatch('change', { target: { value: 'circle' } });
  assert(E.elem().name === 'circle' && E.elem().start_state === 'facing' && $('variant').disabled, 'an element with one starting condition disables the dropdown');
  // the cutoff: selection and editing
  els['element'].dispatch('change', { target: { value: 'rock back cutoff' } });
  const CUT = E.ei; const n = E.elem().steps.length;
  assert(E.elem().name === 'rock back cutoff' && n === 16, 'cutoff selected, 16 steps');
  // the selection goes count by count: the leader's and the follower's step of a count move together
  const st = E.elem().steps;
  assert(E.sel.start === 0 && E.sel.len === 2, 'the first count is selected: both dancers\' steps of count 1');
  document.dispatchKey({ key: 'ArrowDown' }); document.dispatchKey({ key: 'ArrowDown' });
  assert(E.sel.start === 4 && E.sel.len === 2 && st[4].count === '3' && st[5].count === '3' && st[4].dancer !== st[5].dancer, 'ArrowDown moves count by count (count 3: leader and follower together)');
  document.dispatchKey({ key: 'ArrowDown', shiftKey: true }); document.dispatchKey({ key: 'ArrowDown', shiftKey: true }); document.dispatchKey({ key: 'ArrowDown', shiftKey: true });
  assert(E.sel.start === 4 && E.sel.len === 8, 'shift+ArrowDown grows by a count at the end');
  document.dispatchKey({ key: 'ArrowDown', shiftKey: true, ctrlKey: true });
  assert(E.sel.start === 4 && E.sel.len === 6, 'ctrl+shift+ArrowDown shrinks by a count at the end');
  document.dispatchKey({ key: 'ArrowUp', shiftKey: true });
  assert(E.sel.start === 2 && E.sel.len === 8, 'shift+ArrowUp grows by a count at the start');
  document.dispatchKey({ key: 'ArrowUp', shiftKey: true, ctrlKey: true });
  assert(E.sel.start === 4 && E.sel.len === 6, 'ctrl+shift+ArrowUp shrinks by a count at the start');
  for (let i = 0; i < 4; i++) document.dispatchKey({ key: 'ArrowDown' });
  assert(E.sel.start === 0 && E.sel.len === 2, 'selection wraps around past the last count');
  document.dispatchKey({ key: 'ArrowUp' });
  assert(E.sel.start === n - 2 && E.sel.len === 2, 'ArrowUp wraps to the last count');
  document.dispatchKey({ key: 'ArrowDown', shiftKey: true });
  assert(E.sel.start === n - 2 && E.sel.len === 4, 'a range can wrap round');
  let prevented = false; const selVal = $('variant').value;
  document.dispatchKey({ key: 'ArrowUp', target: { tagName: 'SELECT' }, preventDefault() { prevented = true; } });
  assert(prevented && E.sel.start === n - 4 && E.sel.len === 2 && $('variant').value === selVal, 'an arrow key on a focused dropdown does not change it; it steps the counts');
  prevented = false; document.dispatchKey({ key: 'ArrowLeft', target: { tagName: 'SELECT' }, preventDefault() { prevented = true; } });
  assert(prevented && E.sel.start === n - 4 && E.sel.len === 2, 'left/right do nothing on a dropdown');
  els['rows'].children[4].dispatch('click', {});
  assert(E.sel.start === 4 && E.sel.len === 2, 'click on a row selects its count');
  els['rows'].children[7].dispatch('click', { shiftKey: true });
  assert(E.sel.start === 4 && E.sel.len === 4, 'shift-click extends to the end of the clicked count');
  els['rows'].children[5].dispatch('click', { ctrlKey: true });
  assert(E.sel.start === 5 && E.sel.len === 1, 'ctrl-click selects one foot alone');
  assert(els['rows'].children[5].className.includes('last') && !els['rows'].children[4].className.includes('last'), 'only that row is marked');
  assert(els['head']._html.includes('<th>head</th>') && !els['head']._html.includes('code') && !els['head']._html.includes('hands'), 'the table shows #, count, who, x, y, head and nothing else');
  els['rows'].children[8].dispatch('click', {});
  const s = E.elem().steps[8]; const sx = s.x, sy = s.y, sh = s.heading;
  assert(s.count === '4' && s.dancer === 'L', 'step 8 is count 4 L.L');
  let p = E.px([s.x, s.y]); const sc = E.view.scale;
  els['floor'].dispatch('mousedown', { button: 0, clientX: p[0], clientY: p[1] });
  window.dispatch('mousemove', { clientX: p[0] + 10 * sc, clientY: p[1] + 10 * sc });
  window.dispatch('mouseup', {});
  assert(s.x === sx + 10 && s.y === sy - 10, `left-drag moved the foot to (${s.x},${s.y})`);
  // a right-drag turns the foot about the centre of its heel: the heel stays, the centre swings round it
  const heel = E.heelOf(s.x, s.y, s.heading); const hp = E.px(heel);
  p = E.px([s.x, s.y]);
  els['floor'].dispatch('mousedown', { button: 2, clientX: p[0], clientY: p[1] });
  window.dispatch('mousemove', { clientX: hp[0] + 50, clientY: hp[1] - 50 });
  window.dispatch('mouseup', {});
  const heel2 = E.heelOf(s.x, s.y, s.heading);
  assert(s.heading === 45, `right-drag turned the foot to ${s.heading}° (the mouse is up-right of the heel)`);
  assert(near(heel2[0], heel[0], 0.1) && near(heel2[1], heel[1], 0.1), `the heel stayed where it was (${heel2.map(v => v.toFixed(1))} vs ${heel.map(v => v.toFixed(1))})`);
  assert(!(near(s.x, sx + 10) && near(s.y, sy - 10)), 'so the centre of the foot moved');
  document.dispatchKey({ key: 'z', ctrlKey: true }); document.dispatchKey({ key: 'z', ctrlKey: true });
  assert(s.x === sx && s.y === sy && s.heading === sh, 'ctrl-z twice restores the step');
  p = E.px([s.x, s.y]);
  els['floor'].dispatch('mousedown', { button: 0, clientX: p[0], clientY: p[1] });
  window.dispatch('mousemove', { clientX: p[0] + 5 * sc, clientY: p[1] });
  window.dispatch('mouseup', {});
  await tick(600);
  assert(saved && saved.elements.length === NSK && saved.states && saved.elements[CUT].steps[8].x === sx + 5, 'the edit saved itself to disk (the whole document, within half a second)');
  assert(els['status'].textContent.includes('saved to dance/skeletons/'), 'the status line says so');
  document.dispatchKey({ key: 'z', ctrlKey: true });
  // ---- the timeline port: compare with render.py's numbers for the cutoff (elements mode, swing 0.68)
  const ref = JSON.parse(fs.readFileSync(path.join(__dirname, 'timeline_ref.json'), 'utf8')).cutoff;
  const tl = E.buildTimeline(0.68);
  let worst = 0;
  for (const row of ref) for (const d of ['L', 'F']) { const w = E.weightsAt(tl.tracks[d], row.b); for (const f of ['L', 'R']) { const q = E.placementAt(tl.tracks[d].tracks[f], row.b); const r = row[d + '.' + f];
    worst = Math.max(worst, Math.abs(q[0] - r[0]), Math.abs(q[1] - r[1]), Math.abs(((q[2] - r[2]) % 360 + 540) % 360 - 180), Math.abs(w[f] - r[3])); } }
  assert(worst < 1e-3, `timeline port matches render.py at ${ref.length} sample beats (worst difference ${worst.toExponential(2)})`);
  assert(tl.length === 6 && tl.steps.length === 16 && tl.steps[0].t === 0 && Math.abs(tl.steps[6].t - 2.68) < 1e-9, 'element timeline: 6 beats, 16 steps, the & at 2.68');
  E.elem().and = 0.5; const even = E.buildTimeline(0.68); delete E.elem().and;   // an element may say where its "&" falls (the Charleston: half way)
  assert(Math.abs(even.steps[6].t - 2.5) < 1e-9 && even.steps[8].t === 3, 'an element with "and": 0.5 has its & half way, whatever the music');
  // ---- the help and the checker open in the overlay
  $('help').dispatch('click', {});
  assert(E.overlayKind === 'help' && $('overlay').style.display === 'flex' && $('ovBody').textContent.includes('about its heel'), 'the ? button opens the help in the overlay');
  document.dispatchKey({ key: 'Escape' });
  assert(E.overlayKind === null && $('overlay').style.display === 'none', 'Esc closes it');
  $('check').dispatch('click', {}); await tick();
  assert(E.overlayKind === 'text' && $('ovBody').textContent === 'stub', 'check shows the checker\'s output in the overlay');
  $('ovClose').dispatch('click', {});
  assert(E.overlayKind === null, 'close closes it');
  // ---- compositions mode
  els['modeCompositions'].dispatch('click', {});
  await tick(120);
  const RD = E.comps.findIndex(c => c.name === 'rock double triple step');
  els['element'].dispatch('change', { target: { value: 'c' + RD } }); await tick(120);
  assert(E.mode === 'compositions' && E.compView && E.compView.steps.length === 64, 'compositions mode composes the selected composition (64 steps)');
  assert(composeCalls[composeCalls.length - 1].elements.join(',') === 'rock step,triple step,triple step', 'the draft is composed from its element list');
  assert(els['element'].children.length === NCO + NSUB && els['rows'].children.length === 64, 'dropdown lists compositions and sub-compositions, the flow lists every composed step');
  assert(els['mapStrip'].children.length === 12, 'the map has one box per element (12)');
  assert(els['compList'].children.length === 3 && els['compList'].children[1]._html.includes('side (L) → side (R)'), 'composition rows show the derived start and end condition');
  assert(els['addElement'].children.length >= 1 && els['addElement'].children.every(o => ['rock step', 'triple step', 'rock back cutoff', 'follower underarm pass', 'RTT', 'follower pass & back', 'pass+circle'].includes(o.value)) && els['addElement'].children.some(o => o.value === 'RTT'), 'the add list only offers elements and sub-compositions that can follow (from side, left foot free)');
  assert(els['undo'].disabled && $('variantRow').style.display === 'none' && $('elemEdit').style.display === 'none', 'undo, the starting-condition dropdown and the element buttons are off in compositions mode');
  els['mapStrip'].children[5].dispatch('click', {});
  assert(E.sel.start === 26 && E.sel.len === 6, 'clicking a map box selects that element\'s steps (element 5 = steps 26-31)');
  const cs = E.elem().steps[26]; const before = [cs.x, cs.y];
  p = E.px([cs.x, cs.y]);
  els['floor'].dispatch('mousedown', { button: 0, clientX: p[0], clientY: p[1] });
  window.dispatch('mousemove', { clientX: p[0] + 10 * sc, clientY: p[1] });
  window.dispatch('mouseup', {});
  assert(cs.x === before[0] && cs.y === before[1], 'dragging does nothing on a composition floor');
  const ctl = E.buildTimeline(0.68);
  assert(ctl.length === 24 && ctl.steps.length === 64 && Math.abs(ctl.steps[4].t - 2) < 1e-9 && Math.abs(ctl.steps[6].t - 2.68) < 1e-9, 'composition timeline: 24 beats, triple on 3 at beat 2 and its & at 2.68');
  // new composition, add elements, reorder, remove, save
  els['newComp'].dispatch('click', {});
  await tick(80);
  const NC = E.comps.length - 1;
  assert(E.comps.length === NCO + 1 && E.comps[NC].name === 'composition ' + (NCO + 1) && E.comps[NC].elements.length === 0, 'new composition appended and selected');
  $('addElement').value = 'rock step'; els['addElementBtn'].dispatch('click', {}); await tick(80);
  $('addElement').value = 'triple step'; els['addElementBtn'].dispatch('click', {}); await tick(80);
  assert(E.comps[NC].elements.join(',') === 'rock step,triple step' && composeCalls[composeCalls.length - 1].elements.length === 2, 'adding elements recomposes the draft');
  $('addElement').value = 'RTT'; $('addTimes').value = '3'; els['addElementBtn'].dispatch('click', {}); await tick(80);
  assert(E.comps[NC].elements.join(',') === 'rock step,triple step,RTT x3' && els['compList'].children[2]._html.includes('x 3') && els['compList'].children[2]._html.includes('sub'), 'a sub-composition entry with a repeat is added and shown');
  els['compList'].children[2].children[2].dispatch('click', {}); await tick(80);
  $('addTimes').value = '1';
  els['compList'].children[1].children[0].dispatch('click', {}); await tick(80);
  assert(E.comps[NC].elements.join(',') === 'triple step,rock step', 'the up button reorders');
  els['compList'].children[0].children[2].dispatch('click', {}); await tick(80);
  assert(E.comps[NC].elements.join(',') === 'rock step', 'the remove button removes');
  $('compName').dispatch('input', { target: { value: 'my basic' } });
  $('compRepeat').dispatch('change', { target: { value: '3' } }); await tick(80);
  assert(E.comps[NC].name === 'my basic' && E.comps[NC].repeat === 3 && composeCalls[composeCalls.length - 1].repeat === 3, 'name and repeat edits are kept and recomposed');
  await tick(500);
  assert(savedComps && savedComps.compositions.length === NCO + 1 && savedComps.compositions[NC].name === 'my basic', 'the compositions save themselves to disk too');
  els['deleteComp'].dispatch('click', {}); await tick(80);
  assert(E.comps.length === NCO, 'delete removes the composition (after confirm)');
  els['element'].dispatch('change', { target: { value: 'c' + RD } }); await tick(600);
  $('track').value = 'sunday';
  els['render'].dispatch('click', {});
  await tick();
  assert(rendered && rendered.composition === 'rock double triple step' && rendered.track === 'sunday', 'render posts the saved composition and the track');
  els['play'].dispatch('click', {}); await tick(80);
  assert(els['status'].textContent.includes('no Web Audio'), 'play reports the missing Web Audio in this stub instead of failing');
  els['modeElements'].dispatch('click', {});
  assert(E.mode === 'elements' && !els['undo'].disabled && E.elem().name === 'rock back cutoff', 'back to elements mode with the previous element');

  // ---- adding, editing and removing elements and steps
  els['element'].dispatch('change', { target: { value: 'lead underarm pass' } });
  const LUP = E.ei, NB = E.data.elements.length;
  assert(E.elem().start_state === 'facing' && $('elemEdit').style.display === 'flex', 'lead underarm pass (facing only); the element buttons show in elements mode');
  $('newElem').dispatch('click', {});
  assert(E.overlayKind === 'form' && $('ovBody')._cls.has('form'), 'new element opens the form in the overlay');
  $('feName').value = 'lead underarm pass'; $('feStart').value = 'side'; $('feFree').value = 'L'; $('feEnd').value = 'side'; $('feFrom').value = String(LUP);
  saved = null; $('feOk').dispatch('click', {}); await tick(600);
  const NE = E.data.elements[E.ei], T = E.data.elements[LUP];
  assert(E.data.elements.length === NB + 1 && NE.name === 'lead underarm pass' && NE.start_state === 'side' && NE.end_state === 'side' && NE.leader_free_start === 'L', 'create adds a new starting condition of the element');
  assert(NE.steps.length === T.steps.length && NE.beats === T.beats && NE.steps.every(x => Object.keys(x).sort().join() === 'count,dancer,foot,heading,x,y'), 'the copy keeps every count; a step is count, dancer, foot, x, y, heading and nothing else');
  assert(NE.steps.filter(x => x.dancer === 'L').every((x, k) => { const t = T.steps.filter(y => y.dancer === 'L')[k]; return near(x.x, t.x) && near(x.y, t.y) && near(x.heading, t.heading); }), 'the leader dances the same (his left foot is the origin in every state)');
  const f1 = NE.steps.find(x => x.dancer === 'F' && x.count === '1'), f2 = NE.steps.find(x => x.dancer === 'F' && x.count === '2');
  assert(near(f1.x, 54) && near(f1.y, -30) && near(f1.heading, 0) && near(f2.x, 34) && near(f2.y, 0), `the follower dances the same from her side start: count 1 at (${f1.x},${f1.y},${f1.heading}), count 2 at (${f2.x},${f2.y})`);
  assert(saved && saved.elements.length === NB + 1, 'the new element saved itself');
  assert(els['element'].children.some(o => o.value === 'lead underarm pass' && o.textContent.includes('2 starting conditions')), 'the dropdown counts the new starting condition');
  $('newElem').dispatch('click', {});
  $('feName').value = 'lead underarm pass'; $('feStart').value = 'side'; $('feFree').value = 'L'; $('feEnd').value = 'side'; $('feFrom').value = '';
  $('feOk').dispatch('click', {});
  assert(E.data.elements.length === NB + 1 && $('feMsg').textContent.includes('already exists'), 'the same starting condition twice is refused');
  document.dispatchKey({ key: 'Escape' });
  // a mirror onto the other feet: the circle from facing with the right foot free
  els['element'].dispatch('change', { target: { value: 'circle' } });
  const CIR = E.ei;
  $('newElem').dispatch('click', {});
  $('feName').value = 'circle'; $('feStart').value = 'facing'; $('feFree').value = 'R'; $('feEnd').value = 'side'; $('feFrom').value = String(CIR);
  $('feOk').dispatch('click', {});
  const MC = E.elem();
  const m0 = MC.steps.find(x => x.dancer === 'L' && x.count === '1'), m1 = MC.steps.find(x => x.dancer === 'F' && x.count === '1');
  assert(MC.leader_free_start === 'R' && m0.foot === 'R' && near(m0.x, 20) && near(m0.y, -30), `mirrored: his count 1 is on the right foot at (${m0.x},${m0.y})`);
  assert(m1.foot === 'L' && near(m1.x, 20) && near(m1.y, 25) && near(m1.heading, 180), `mirrored: her count 1 is on the left foot at (${m1.x},${m1.y},${m1.heading})`);
  // a blank element, built count by count
  $('newElem').dispatch('click', {});
  $('feName').value = 'my move'; $('feStart').value = 'side'; $('feFree').value = 'L'; $('feEnd').value = 'facing'; $('feFrom').value = '';
  $('feOk').dispatch('click', {});
  const MM = E.elem();
  assert(MM.name === 'my move' && MM.steps.length === 0 && MM.beats === 0 && E.overlayKind === null, 'a blank element has no steps yet');
  const menu = () => $('ctxMenu').children, pick = txt => { const it = menu().find(c => c.textContent.startsWith(txt)); assert(!!it, 'the menu offers "' + txt + '"'); it.dispatch('click', {}); };
  $('head').dispatch('contextmenu', { clientX: 10, clientY: 10 });
  assert($('ctxMenu').style.display === 'block' && menu().length === 1, 'right-click on the column titles opens the menu');
  pick('insert the first count');
  $('rows').children[0].dispatch('contextmenu', { clientX: 10, clientY: 10 });
  const item = txt => menu().find(c => c.textContent.startsWith(txt)), off = txt => item(txt).className === 'off';
  assert(off('make 1 half a count') && off('make 1 a step') && !off('make 1 a touch') && !off('make 1 a kick') && off('switch left and right after 1') && !off('put her last step') && !off('hold: one more beat') && off('one held beat less'),
    'right-click on the only count: "half after previous" and "a step" are off, a touch and a kick are offered (it is also the last count: her last step, a hold)');
  pick('insert a count after 1');
  const lineup = () => E.elem().steps.map(x => x.count + x.dancer + x.foot).join(' ');
  assert(lineup() === '1LL 1FR 2LR 2FL' && E.elem().beats === 2, 'add count twice: each dancer\'s free foot in place, alternating: ' + lineup());
  $('rows').children[0].dispatch('contextmenu', { clientX: 10, clientY: 10 }); pick('insert a count after 1');
  assert(lineup() === '1LL 1FR 2LR 2FL 3LR 3FL', 'inserting after 1 makes the new 2 and moves the old 2 to 3: ' + lineup());
  document.dispatchKey({ key: 'z', ctrlKey: true });
  $('head').dispatch('contextmenu', { clientX: 10, clientY: 10 }); pick('insert a count before the first');
  assert(lineup() === '1LL 1FR 2LL 2FR 3LR 3FL', 'inserting before the first makes a new 1 and moves the others a beat later: ' + lineup());
  document.dispatchKey({ key: 'z', ctrlKey: true });
  $('rows').children[2].dispatch('click', {});
  $('addTriple').dispatch('click', {});
  assert(lineup() === '1LL 1FR 2LR 2FL 3LL 3FR 3&LR 3&FL 4LL 4FR' && E.elem().beats === 4 && E.sel.start === 4 && E.sel.len === 2, 'add triple: counts 3, 3&, 4 with the feet alternating, the first count selected: ' + lineup());
  document.dispatchKey({ key: 'z', ctrlKey: true });
  assert(lineup() === '1LL 1FR 2LR 2FL', 'ctrl-z removes the whole triple');
  $('rows').children[2].dispatch('click', {});
  $('halfAfter').dispatch('click', {});
  assert(lineup() === '1LL 1FR 1&LR 1&FL' && E.elem().beats === 2, 'half after previous: count 2 becomes 1&: ' + lineup());
  $('addTriple').dispatch('click', {});
  assert(lineup() === '1LL 1FR 1&LR 1&FL 2LL 2FR 2&LR 2&FL 3LL 3FR', 'a triple after it starts on the next count: ' + lineup());
  E.elem().steps.slice(4).forEach(st => { st.count = String(parseInt(st.count, 10) + 2) + (st.count.endsWith('&') ? '&' : ''); });
  $('rows').children[4].dispatch('click', {}); $('halfAfter').dispatch('click', {});
  assert(lineup() === '1LL 1FR 1&LR 1&FL 2LL 2FR 2&LR 2&FL 3LL 3FR', 'a count after 1& becomes 2 and the later counts move back with it: ' + lineup());
  document.dispatchKey({ key: 'z', ctrlKey: true }); document.dispatchKey({ key: 'z', ctrlKey: true }); document.dispatchKey({ key: 'z', ctrlKey: true });
  assert(lineup() === '1LL 1FR 2LR 2FL', 'ctrl-z undoes them: ' + lineup());
  // ---- follower mirrors leader (side by side: the mirror line is halfway between his right foot and her left, x = 27)
  const at = (d, c) => E.elem().steps.find(st => st.dancer === d && st.count === c);
  $('rows').children[0].dispatch('click', {});
  { const f0 = at('F', '1'), q0 = E.px([f0.x, f0.y]), k = E.view.scale;   // her step out of place first, to see the mirror put it back
    els['floor'].dispatch('mousedown', { button: 0, clientX: q0[0], clientY: q0[1] }); window.dispatch('mousemove', { clientX: q0[0] + 16 * k, clientY: q0[1] }); window.dispatch('mouseup', {}); }
  assert(at('F', '1').x === 70, 'her step moved out of place (70)');
  $('mirrorChk').checked = true; $('mirrorChk').dispatch('change', {});
  assert(E.elem().mirror === true && at('F', '1').x === 70, 'ticking changes nothing by itself: her step stays at ' + at('F', '1').x);
  $('rows').children[0].dispatch('click', {});
  let ls = at('L', '1'), q = E.px([ls.x, ls.y]); const sc2 = E.view.scale;
  els['floor'].dispatch('mousedown', { button: 0, clientX: q[0], clientY: q[1] });
  window.dispatch('mousemove', { clientX: q[0] + 10 * sc2, clientY: q[1] + 10 * sc2 }); window.dispatch('mouseup', {});
  assert(ls.x === 10 && ls.y === -10 && at('F', '1').x === 44 && at('F', '1').y === -10 && at('F', '1').heading === 0, 'dragging his foot moves hers to the reflected place: (' + at('F', '1').x + ',' + at('F', '1').y + ')');
  ls = at('L', '1'); q = E.px([ls.x, ls.y]);
  els['floor'].dispatch('mousedown', { button: 2, clientX: q[0], clientY: q[1] });
  window.dispatch('mousemove', { clientX: q[0] + 200, clientY: q[1] - 200 * 0.0001 }); window.dispatch('mouseup', {});
  assert(ls.heading > 0 && at('F', '1').heading === -ls.heading, 'turning his foot turns hers the other way: ' + ls.heading + ' / ' + at('F', '1').heading);
  document.dispatchKey({ key: 'z', ctrlKey: true });
  assert(at('L', '1').heading === 0 && at('F', '1').heading === 0, 'ctrl-z undoes the turn of both feet');
  let fs_ = at('F', '1'), q2 = E.px([fs_.x, fs_.y]);
  els['floor'].dispatch('mousedown', { button: 0, clientX: q2[0], clientY: q2[1] });
  window.dispatch('mousemove', { clientX: q2[0] + 6 * sc2, clientY: q2[1] }); window.dispatch('mouseup', {});
  assert(at('F', '1').x === 50 && at('L', '1').x === 10 && at('L', '1').y === -10, 'dragging her foot does not touch his');
  $('rows').children[2].dispatch('click', {}); $('addTriple').dispatch('click', {});
  assert(['3', '3&', '4'].every(c => at('F', c).foot !== at('L', c).foot && at('F', c).x === 54 - at('L', c).x && at('F', c).y === at('L', c).y), 'add triple: her new steps are the mirror of his');
  $('rows').children[0].dispatch('click', { ctrlKey: true }); $('removeSteps').dispatch('click', {});
  assert(!at('L', '1') && !at('F', '1'), 'removing his step removes her step on that count');
  document.dispatchKey({ key: 'z', ctrlKey: true });
  $('mirrorChk').checked = false; $('mirrorChk').dispatch('change', {});
  const before3 = JSON.stringify(E.elem().steps);
  assert(!E.elem().mirror && before3 === JSON.stringify(E.elem().steps), 'unticking changes nothing');
  $('rows').children[0].dispatch('click', {}); ls = at('L', '1'); q = E.px([ls.x, ls.y]);
  els['floor'].dispatch('mousedown', { button: 0, clientX: q[0], clientY: q[1] });
  window.dispatch('mousemove', { clientX: q[0] + 4 * sc2, clientY: q[1] }); window.dispatch('mouseup', {});
  assert(at('L', '1').x === 14 && at('F', '1').x === 50, 'unticked: dragging his foot leaves hers');
  for (let k = 0; k < 7; k++) document.dispatchKey({ key: 'z', ctrlKey: true });
  assert(lineup() === '1LL 1FR 2LR 2FL' && at('F', '1').x === 54 && at('L', '1').x === 0 && !E.elem().mirror, 'ctrl-z takes it all back: ' + lineup());
  $('rows').children[2].dispatch('click', {});
  assert(near(E.elem().steps[0].x, 0) && near(E.elem().steps[1].x, 54) && E.sel.start === 2 && E.sel.len === 2, 'the new feet stand where the free feet are; the new count is selected');
  let row = $('rows').children[2]; row.children[1].dispatch('dblclick', {});
  let inp = row.children[1].children[0]; inp.value = '3'; inp.dispatch('keydown', { key: 'Enter' });
  assert(E.elem().steps[2].count === '3' && E.elem().steps[3].count === '3' && E.elem().beats === 3, 'double-click a selected count: both steps of the count change, beats follow (3)');
  row = $('rows').children[0]; row.children[1].dispatch('dblclick', {});
  inp = row.children[1].children[0]; inp.value = '2x'; inp.dispatch('keydown', { key: 'Enter' });
  assert(E.elem().steps[0].count === '1' && $('status').textContent.includes('is not a count'), 'a count that is not a count label is refused');
  $('rows').children[1].children[2].dispatch('dblclick', {});
  assert(E.elem().steps[1].foot === 'L', 'double-click who switches the foot');
  document.dispatchKey({ key: 'z', ctrlKey: true });
  assert(E.elem().steps[1].foot === 'R', 'ctrl-z undoes the switch');
  $('rows').children[0].dispatch('click', {});
  $('removeSteps').dispatch('click', {});
  assert(E.elem().steps.length === 2 && E.elem().steps[0].count === '3' && E.elem().beats === 1, 'remove steps removes the selected count');
  document.dispatchKey({ key: 'z', ctrlKey: true });
  assert(E.elem().steps.length === 4, 'ctrl-z brings them back');
  document.dispatchKey({ key: 'Delete' });
  assert(E.elem().steps.length === 2, 'the Delete key removes the selected steps');
  document.dispatchKey({ key: 'z', ctrlKey: true });
  // edit the element: its end state
  $('editElem').dispatch('click', {});
  $('feName').value = 'my move'; $('feStart').value = 'side'; $('feFree').value = 'L'; $('feEnd').value = 'side';
  $('feOk').dispatch('click', {});
  assert(E.elem().name === 'my move' && E.elem().end_state === 'side' && E.elem().steps.length === 4, 'edit changes the end state, the steps stay');
  // delete, and bring back
  const NM = E.data.elements.length;
  $('deleteElem').dispatch('click', {});
  assert(E.data.elements.length === NM - 1 && !E.data.elements.some(x => x.name === 'my move'), 'delete removes the element (after confirm)');
  document.dispatchKey({ key: 'z', ctrlKey: true });
  assert(E.data.elements.length === NM && E.elem().name === 'my move', 'ctrl-z brings the deleted element back');
  await tick(600);
  assert(saved && saved.elements.length === NM, 'and that saved itself too');
  // ---- which way a foot turns: the arrow at the toe of its previous place, a click flips it (winding, user 2026-10-25)
  els['element'].dispatch('change', { target: { value: 'rock back cutoff' } });
  const cs2 = E.elem().steps, turnOf = j => { const st = cs2[j]; let prev = E.data.states.side.feet[st.dancer + '.' + st.foot][2];
    for (let k = 0; k < j; k++) if (cs2[k].dancer === st.dancer && cs2[k].foot === st.foot) prev = cs2[k].heading; return st.heading - prev; };
  const J = cs2.findIndex((st, j) => Math.abs(turnOf(j)) > 1);
  const later = cs2.findIndex((st, j) => j > J && st.dancer === cs2[J].dancer && st.foot === cs2[J].foot);
  assert(J >= 0 && later > J, 'the cutoff has a turning step (#' + J + ', ' + turnOf(J) + '°) and a later step of that foot (#' + later + ')');
  $('rows').children[J].dispatch('click', {});
  const hit = E.arrowHits.find(h => h.i === J);
  assert(!!hit, 'a turning step has an arrow on the floor');
  const t0 = turnOf(J), tl0 = turnOf(later), h0 = cs2[J].heading;
  els['floor'].dispatch('mousedown', { button: 0, clientX: hit.x, clientY: hit.y });
  assert(Math.abs(turnOf(J) - (t0 > 0 ? t0 - 360 : t0 + 360)) < 0.01 && Math.abs(cs2[J].heading - h0) === 360, 'clicking the arrow makes it turn the other way round: ' + t0 + '° -> ' + turnOf(J) + '°');
  assert(Math.abs(turnOf(later) - tl0) < 0.01, 'the foot\'s later step keeps its turn (' + tl0 + '°)');
  assert(saved === null || true, '');
  document.dispatchKey({ key: 'z', ctrlKey: true });
  assert(cs2[J] === undefined || E.elem().steps[J].heading === h0, 'ctrl-z flips it back');
  assert(E.data.elements.every(x => x.winding), 'every element is marked as keeping its winding after the page loads');
  // ---- the last count's menu: her last step where the end position expects it
  els['element'].dispatch('change', { target: { value: 'rock back cutoff' } });
  const ce = E.elem().steps, lastF = ce.filter(st => st.dancer === 'F').pop(), orig = [lastF.x, lastF.y, lastF.heading];
  $('rows').children[2].dispatch('contextmenu', { clientX: 5, clientY: 5 });
  assert(!$('ctxMenu').children.some(c => c.textContent.startsWith('put her last step')), 'only the last count offers the end position');
  lastF.x += 30; lastF.y -= 12;
  $('rows').children[ce.length - 1].dispatch('contextmenu', { clientX: 5, clientY: 5 });
  const snapItem = $('ctxMenu').children.find(c => c.textContent.startsWith('put her last step'));
  assert(!!snapItem, 'the last count offers the end position');
  snapItem.dispatch('click', {});
  assert(Math.hypot(lastF.x - orig[0], lastF.y - orig[1]) < 3 && Math.abs(lastF.heading - orig[2]) < 10, 'her last step is back at the end position (within check.py\'s 3 cm): (' + lastF.x + ',' + lastF.y + ')');
  document.dispatchKey({ key: 'z', ctrlKey: true });
  assert(E.elem().steps.filter(st => st.dancer === 'F').pop().x === orig[0] + 30, 'ctrl-z undoes it');
  // ---- curved paths (user 2026-10-25): anchors on the dashed line, set by right-click, dragged, mirrored, copied, undone
  const cref = JSON.parse(fs.readFileSync(path.join(__dirname, 'curve_ref.json'), 'utf8'));
  let cworst = 0; for (const c of cref) for (const [f, q] of c.at) { const r = E.curveAt(c.pts, f); cworst = Math.max(cworst, Math.abs(r[0] - q[0]), Math.abs(r[1] - q[1])); }
  assert(cworst < 1e-6, 'the page\'s curve matches model.curve_at (videos, app) on ' + cref.length + ' paths (worst ' + cworst.toExponential(1) + ')');
  els['element'].dispatch('change', { target: { value: 'rock step' } });
  assert(E.elem().start_state === 'side' && E.sel.start === 0 && E.sel.len === 2, 'rock step, count 1 selected: his left foot goes from (0,0) to (0,-30)');
  const onPath = E.px([0, -12]);   // a point of the dashed line (not within 15 cm of the landing, which would be the foot)
  els['floor'].dispatch('mousedown', { button: 2, clientX: onPath[0], clientY: onPath[1] });
  const addItem = $('ctxMenu').children.find(c => c.textContent.startsWith('add an anchor'));
  assert($('ctxMenu').style.display === 'block' && !!addItem, 'right-click on the dashed line offers "add an anchor here"');
  addItem.dispatch('click', {});
  assert(at('L', '1').via && at('L', '1').via.length === 1 && Math.abs(at('L', '1').via[0][0]) < 0.6 && Math.abs(at('L', '1').via[0][1] + 12) < 0.6, 'the anchor sits on the line where it was clicked: ' + JSON.stringify(at('L', '1').via));
  let ah = E.anchorHits.find(h => h.i === 0);
  assert(!!ah, 'the anchor is drawn on the floor');
  const sc3 = E.view.scale;
  els['floor'].dispatch('mousedown', { button: 0, clientX: ah.x, clientY: ah.y });
  window.dispatch('mousemove', { clientX: ah.x + 12 * sc3, clientY: ah.y }); window.dispatch('mouseup', {});
  assert(Math.abs(at('L', '1').via[0][0] - 12) < 0.6 && Math.abs(at('L', '1').via[0][1] + 12) < 0.6, 'dragging the anchor moves it: ' + JSON.stringify(at('L', '1').via));
  const tlc = E.buildTimeline(0.68), mid = E.placementAt(tlc.tracks.L.tracks.L, -0.3), want = E.curveAt([[0, 0], at('L', '1').via[0], [0, -30]], 0.5);
  assert(Math.abs(mid[0] - want[0]) < 1e-9 && Math.abs(mid[1] - want[1]) < 1e-9 && mid[0] > 6, 'when it plays, the foot travels along the curve (halfway: x=' + mid[0].toFixed(1) + ', not 0)');
  assert(E.placementAt(tlc.tracks.L.tracks.L, -0.6)[1] === 0 && Math.abs(E.placementAt(tlc.tracks.L.tracks.L, 0)[1] + 30) < 1e-9, 'the curve starts where the foot was and ends where it lands');
  $('mirrorChk').checked = true; $('mirrorChk').dispatch('change', {});
  ah = E.anchorHits.find(h => h.i === 0);
  els['floor'].dispatch('mousedown', { button: 0, clientX: ah.x, clientY: ah.y });
  window.dispatch('mousemove', { clientX: ah.x + 2 * sc3, clientY: ah.y }); window.dispatch('mouseup', {});
  assert(Math.abs(at('L', '1').via[0][0] - 14) < 0.6 && at('F', '1').via && Math.abs(at('F', '1').via[0][0] - 40) < 0.6 && Math.abs(at('F', '1').via[0][1] + 12) < 0.6, 'mirrored: her path gets the reflected anchor: ' + JSON.stringify(at('F', '1').via));
  ah = E.anchorHits.find(h => h.i === 0);
  els['floor'].dispatch('mousedown', { button: 2, clientX: ah.x, clientY: ah.y });
  const rmItem = $('ctxMenu').children.find(c => c.textContent.startsWith('remove this anchor'));
  assert(!!rmItem, 'right-click on the anchor offers "remove this anchor"'); rmItem.dispatch('click', {});
  assert(!at('L', '1').via && !at('F', '1').via, 'removed from his path, and from hers (mirrored)');
  document.dispatchKey({ key: 'z', ctrlKey: true });
  assert(at('L', '1').via && Math.abs(at('L', '1').via[0][0] - 14) < 0.6 && at('F', '1').via, 'ctrl-z brings both anchors back');
  $('mirrorChk').checked = false; $('mirrorChk').dispatch('change', {});
  const RSI = E.ei;
  $('newElem').dispatch('click', {});
  $('feName').value = 'rock step'; $('feStart').value = 'reversed_side'; $('feFree').value = 'R'; $('feEnd').value = 'reversed_side'; $('feNotes').value = ''; $('feFrom').value = String(RSI);   // a starting condition the fixture does not have
  $('feOk').dispatch('click', {});
  const cp = E.elem();
  assert(cp.leader_free_start === 'R' && cp.steps[0].foot === 'R' && cp.steps[0].via && Math.abs(cp.steps[0].via[0][0] - 6) < 0.6 && Math.abs(cp.steps[0].via[0][1] + 12) < 0.6, 'a mirrored copy of the element mirrors the anchors about the leader\'s middle: ' + JSON.stringify(cp.steps[0].via));
  $('deleteElem').dispatch('click', {});
  assert(E.elem().name === 'rock step' && E.elem().leader_free_start === 'L', 'the copy is deleted again');
  // ---- versions that start alike and end apart (user 2026-10-25)
  els['modeElements'].dispatch('click', {});
  els['element'].dispatch('change', { target: { value: 'triple step' } });
  const TSI = E.ei, NV = E.data.elements.length;
  $('newElem').dispatch('click', {});
  $('feName').value = 'triple step'; $('feStart').value = 'side'; $('feFree').value = 'L'; $('feEnd').value = 'facing'; $('feNotes').value = ''; $('feFrom').value = String(TSI);
  $('feOk').dispatch('click', {});
  assert(E.data.elements.length === NV + 1 && E.elem().name === 'triple step' && E.elem().start_state === 'side' && E.elem().end_state === 'facing', 'a second triple step with the same start and another ending is made');
  assert(E.data.elements.filter(x => x.name === 'triple step' && x.start_state === 'side' && x.leader_free_start === 'L').length === 2, 'both versions are kept side by side');
  $('newElem').dispatch('click', {});
  $('feName').value = 'triple step'; $('feStart').value = 'side'; $('feFree').value = 'L'; $('feEnd').value = 'facing'; $('feFrom').value = '';
  $('feOk').dispatch('click', {});
  assert(E.data.elements.length === NV + 1 && $('feMsg').textContent.includes('ending in facing'), 'the same start and the same ending twice is refused');
  $('ovClose').dispatch('click', {});
  rendered = null; els['render'].dispatch('click', {}); await tick();
  assert(rendered && rendered.end === 'facing' && rendered.elements[0] === 'triple step', 'the elements tab renders exactly the version it shows (end: facing)');
  // the composition editor: an "ends in" dropdown, auto by default, pins the version
  els['modeCompositions'].dispatch('click', {}); await tick(100);
  $('newComp').dispatch('click', {}); await tick(80);
  const NC2 = E.comps.length - 1;
  document.getElementById('addElement').value = 'triple step'; document.getElementById('addTimes').value = '1'; els['addElementBtn'].dispatch('click', {}); await tick(80);
  const row0 = $('compList').children[0], endSel = row0 && row0.children.find(x => x.tagName === 'SELECT');
  assert(!!endSel && endSel.children.map(o => o.value).join(',') === ',side,facing' && endSel.value === '', 'an element entry has an "ends in" dropdown: auto, side, facing (auto chosen)');
  endSel.value = 'facing'; endSel.dispatch('change', {}); await tick(80);
  assert(E.comps[NC2].elements[0] === 'triple step → facing' && composeCalls[composeCalls.length - 1].elements[0] === 'triple step → facing', 'picking "facing" pins the entry: ' + E.comps[NC2].elements[0]);
  const endSel2 = $('compList').children[0].children.find(x => x.tagName === 'SELECT');
  endSel2.value = ''; endSel2.dispatch('change', {}); await tick(80);
  assert(E.comps[NC2].elements[0] === 'triple step', 'back to auto removes the pin');
  E.comps[NC2].elements[0] = '(triple step x2 → facing)';
  const pe2 = E.parseEntryFull(E.comps[NC2].elements[0]);
  assert(pe2.name === 'triple step' && pe2.times === 2 && pe2.end === 'facing' && pe2.quiet && E.makeEntry(pe2) === '(triple step x2 → facing)', 'a quiet repeated pinned entry reads and writes back the same');
  els['deleteComp'].dispatch('click', {}); await tick(80);
  // ---- touches and kicks (user 2026-12-24: on some beats of the Charleston the leg moves and the weight stays)
  els['modeElements'].dispatch('click', {});
  $('newElem').dispatch('click', {}); $('feName').value = 'kick test'; $('feStart').value = 'side'; $('feFree').value = 'L'; $('feEnd').value = 'side'; $('feFrom').value = '';
  $('feOk').dispatch('click', {});
  assert(E.elem().name === 'kick test' && !E.elem().steps.length, 'a new, empty element for the kicks');
  $('head').dispatch('contextmenu', { clientX: 10, clientY: 10 }); pick('insert the first count');
  const last = () => E.elem().steps.slice(-2), rowMenu = i => $('rows').children[i].dispatch('contextmenu', { clientX: 10, clientY: 10 }), feetOf = c => E.elem().steps.filter(s => s.count === c).map(s => s.dancer + s.foot).join(' ');
  rowMenu(0); pick('insert a kick after 1');
  assert(last().every(s => s.count === '2' && s.kind === 'kick') && feetOf('2') === 'LR FL', 'a kick is made by the free feet: ' + feetOf('2'));
  rowMenu(2); pick('insert a count after 2');
  assert(last().every(s => s.count === '3' && !s.kind) && feetOf('3') === 'LR FL', 'after a kick the same foot is still free: ' + feetOf('3'));
  rowMenu(4); pick('insert a touch after 3'); rowMenu(6); pick('insert a triple step after 4');
  assert(feetOf('4') === 'LL FR' && feetOf('5') === 'LL FR' && feetOf('5&') === 'LR FL' && feetOf('6') === 'LL FR', 'a touch keeps its foot free, and the triple step starts with it');
  // the keys, and what they say about the later feet
  $('rows').children[4].dispatch('click', {}); document.dispatchKey({ key: 't' });
  assert(E.elem().steps[4].kind === 'touch' && E.elem().steps[5].kind === 'touch' && /count 4 moves his left foot, but the right one is free/.test($('status').textContent), 'the key t makes the count a touch, and the status says the later feet are now the wrong ones');
  rowMenu(4); pick('switch left and right after 3');
  assert(feetOf('4') === 'LR FL' && feetOf('5') === 'LR FL' && feetOf('6') === 'LR FL' && !/is free/.test($('status').textContent), '"switch left and right after" puts them right');
  document.dispatchKey({ key: 'z', ctrlKey: true }); $('rows').children[4].dispatch('click', {}); document.dispatchKey({ key: 's' });
  assert(!('kind' in E.elem().steps[4]) && feetOf('4') === 'LL FR', 'ctrl-z brings the feet back, and the key s makes the count a step again');
  $('rows').children[4].children[3].dispatch('dblclick', {});
  assert(E.elem().steps[4].kind === 'touch' && !E.elem().steps[5].kind && $('rows').children[4].children[3].textContent === 'touch', 'a double-click on "does" changes that foot alone: step, touch, kick, both feet, step');
  $('rows').children[4].children[3].dispatch('dblclick', {}); assert(E.elem().steps[4].kind === 'kick', '... kick'); $('rows').children[4].children[3].dispatch('dblclick', {});
  assert(E.elem().steps[4].kind === 'both' && $('rows').children[4].children[3].textContent === 'both feet', '... both feet'); $('rows').children[4].children[3].dispatch('dblclick', {}); assert(!E.elem().steps[4].kind, '... and a step again');
  $('mirrorChk').checked = true; $('mirrorChk').dispatch('change', {}); $('rows').children[4].children[3].dispatch('dblclick', {});
  assert(E.elem().steps[5].kind === 'touch', 'with "follower mirrors leader" her step becomes a touch with his');
  await tick(500);
  assert(saved && saved.elements.find(e => e.name === 'kick test').steps.filter(s => s.kind === 'kick').length === 2, 'the kinds are saved with the element');
  // what the reviewers of the kicks found (2026-12-24)
  { document.dispatchKey({ key: 'z', ctrlKey: true }); assert(!E.elem().steps[5].kind, 'count 3 is a step again'); }
  const K = () => E.elem().steps, rowEl = i => $('rows').children[i], ctrlZ = () => document.dispatchKey({ key: 'z', ctrlKey: true });
  rowEl(0).dispatch('click', {});
  { const s0 = K()[0], q = E.px([s0.x, s0.y]), undoLen = E.undo.length;
    els['floor'].dispatch('mousedown', { button: 0, clientX: q[0], clientY: q[1] }); window.dispatch('mousemove', { clientX: q[0], clientY: q[1] - 10 * E.view.scale });
    document.dispatchKey({ key: 't' }); document.dispatchKey({ key: 'Delete' }); document.dispatchKey({ key: 'z', ctrlKey: true });
    assert(!s0.kind && K()[0] === s0 && E.undo.length === undoLen + 1, 'while a foot is dragged the keys t, Delete and ctrl-z do nothing');
    window.dispatch('mouseup', {}); const at0 = [s0.x, s0.y]; window.dispatch('mousemove', { clientX: q[0] + 99, clientY: q[1] + 99 });
    assert(s0.x === at0[0] && s0.y === at0[1], 'and the foot stays where it was let go'); ctrlZ(); }
  { rowEl(2).dispatch('click', {}); const f = K()[3], keep = JSON.stringify([f.x, f.y, f.heading]); f.x += 7; const moved = f.x, undoLen = E.undo.length;
    document.dispatchKey({ key: 'k' }); assert(E.undo.length === undoLen && f.x === moved, 'making a kick a kick changes nothing, also with the mirror box ticked');
    document.dispatchKey({ key: 't' }); assert(K()[2].kind === 'touch' && K()[3].kind === 'touch' && K()[3].x === moved, 'a new kind leaves her foot where it was put by hand, and gives her the kind with his');
    ctrlZ(); K()[3].x = JSON.parse(keep)[0]; }
  { const gone = K().findIndex(s => s.count === '2' && s.dancer === 'F'); E.undo.length = 0; const all = JSON.stringify(E.data.elements); K().splice(gone, 1); rowEl(2).dispatch('click', {});
    $('rows').children.length = 0; els['element'].dispatch('change', { target: { value: 'kick test' } }); rowEl(2).children[3].dispatch('dblclick', {});
    assert(K()[2].count === '2' && K()[3].count === '2' && K()[3].dancer === 'F' && K()[2].kind === 'both' && K()[3].kind === 'both', 'with the mirror box, her missing row comes in at its own count: ' + K().slice(0, 6).map(s => s.count + s.dancer + s.foot).join(' '));
    E.data.elements.splice(0, E.data.elements.length, ...JSON.parse(all)); E.undo.length = 0; els['element'].dispatch('change', { target: { value: 'kick test' } }); }
  $('mirrorChk').checked = false; $('mirrorChk').dispatch('change', {});
  { const c = String(K()[0].count), f0 = feetOf('3'), before = JSON.stringify(E.data.elements); rowEl(0).children[3].dispatch('dblclick', {});   // only his count 1 becomes a touch
    assert(K()[0].kind === 'touch' && !K()[1].kind && /moves his (left|right) foot, but/.test($('status').textContent), 'his touch alone makes only his later feet wrong');
    rowMenu(0); pick('switch left and right after 1'); const now = K().filter(s => s.count === '2').map(s => s.dancer + s.foot).join(' ');
    assert(/^his left and right are switched/.test($('status').textContent) && !/is free/.test($('status').textContent) && now === 'LL FL', 'the advice repairs his feet and leaves hers alone: ' + now);
    E.data.elements.splice(0, E.data.elements.length, ...JSON.parse(before)); els['element'].dispatch('change', { target: { value: 'kick test' } }); }
  // the end position goes by the last steps that carry the weight, not by a touch after them
  rowMenu(E.elem().steps.length - 1); pick('insert a touch after 6'); rowMenu(E.elem().steps.length - 1);
  const f6 = E.elem().steps.filter(s => s.count === '6'); f6[1].x += 20; pick('put her last step');
  assert(near(f6[1].x - f6[0].x, 54, 0.2) && E.elem().steps.slice(-1)[0].count === '7', '"put her last step ..." moves her last step, not the touch after it');
  // a hold: beats at the end on which nothing moves
  { const n = E.elem().beats, last = () => K().length - 1; rowMenu(last()); pick('hold: one more beat'); rowMenu(last()); pick('hold: one more beat');
    assert(E.elem().beats === n + 2 && $('hold').children.length === 2 && /count 8: nothing moves/.test($('hold').children[0].children[0].textContent), 'two held beats at the end: ' + E.elem().beats + ' beats, and the table shows them');
    rowMenu(last()); pick('insert a count after 7');
    assert(E.elem().beats === n + 2 && $('hold').children.length === 1, 'a count added at the end takes the place of a held beat: ' + E.elem().beats);
    rowMenu(0); pick('insert a count after 1'); assert(E.elem().beats === n + 3 && $('hold').children.length === 1, 'a count added in the middle makes it longer and keeps the hold: ' + E.elem().beats);
    rowMenu(last()); pick('one held beat less'); assert(E.elem().beats === n + 2 && !$('hold').children.length, 'and the hold can go again'); ctrlZ(); ctrlZ(); ctrlZ(); ctrlZ(); ctrlZ();
    assert(E.elem().beats === n && !$('hold').children.length, 'ctrl-z takes the held beats back'); }
  // a jump: a landing on both feet is two steps of one dancer on one count, and then either foot may go
  { const n = K().length; rowMenu(0); pick('land 1 on both feet'); const g = K().filter(s => s.count === '1').map(s => s.dancer + s.foot).join(' ');
    assert(K().length === n + 2 && g === 'LL LR FR FL' && K().every(s => s.count !== '1' || !s.kind) && !/is free/.test($('status').textContent), 'count 1 lands on both feet of both: ' + g);
    rowMenu(0); assert(off('land 1 on both feet'), 'it is a jump already');
    pick('switch left and right after 1'); assert(!/is free/.test($('status').textContent), 'after a jump the next step may be on either foot'); ctrlZ(); ctrlZ(); assert(K().length === n, 'ctrl-z takes the jump back'); }
  // half of the weight on each foot (a mess around, a squat): one step of each dancer, and then either foot may go
  { const n = K().length; rowMenu(0); pick('stand on both feet after 1');
    assert(K().length === n && K().filter(s => s.count === '1').every(s => s.kind === 'both') && /the weight is on both feet: either may move next$/.test($('status').textContent), 'count 1 puts the weight on both feet: ' + $('status').textContent);
    rowMenu(0); assert(off('stand on both feet after 1'), 'they stand on both already');
    pick('switch left and right after 1'); assert(!/is free/.test($('status').textContent), 'then the next step may be on either foot'); ctrlZ();
    rowEl(0).dispatch('click', {}); document.dispatchKey({ key: 's' }); assert(K().every(s => s.count !== '1' || !s.kind), 'the key s makes it a step');
    document.dispatchKey({ key: 'b' }); assert(K().filter(s => s.count === '1').every(s => s.kind === 'both'), 'and the key b a stand on both feet'); ctrlZ(); ctrlZ(); ctrlZ(); assert(!K()[0].kind, 'ctrl-z takes it back'); }
  // the foot they stand on at the end may be one that never moved: a mess around, then a touch of the foot that went out
  { const n = K().length, all = JSON.stringify(E.data.elements); E.undo.length = 0; const st = E.data.states.side.feet, was = K().splice(0, n);
    K().push({ count: '1', dancer: 'L', foot: 'L', x: -4, y: 6, heading: 0, kind: 'both' }, { count: '1', dancer: 'F', foot: 'R', x: 58, y: 6, heading: 0, kind: 'both' }, { count: '7', dancer: 'L', foot: 'L', x: 0, y: -28, heading: 0, kind: 'touch' }, { count: '7', dancer: 'F', foot: 'R', x: 54, y: -28, heading: 0, kind: 'touch' });
    E.elem().start_state = E.elem().end_state = 'side'; const s0 = JSON.stringify(K()); $('rows').children.length = 0; els['element'].dispatch('change', { target: { value: 'kick test' } });
    const at = E.standsAtEnd(E.elem(), 'L'), exp = E.endExpected(E.elem());
    assert(at.foot === 'R' && at.count === undefined && near(at.x, st['L.R'][0]) && ['L.L', 'L.R', 'F.L', 'F.R'].every(k => near(exp[k][0], st[k][0]) && near(exp[k][1], st[k][1])), 'they end where they began: ' + JSON.stringify(exp));
    rowMenu(K().length - 1); pick('put her last step'); assert(JSON.stringify(K()) === s0 && /^she ends on her left foot, which does not move/.test($('status').textContent), '"put her last step ..." has no step to put there and says so: ' + $('status').textContent);
    E.data.elements.splice(0, E.data.elements.length, ...JSON.parse(all)); E.undo.length = 0; els['element'].dispatch('change', { target: { value: 'kick test' } }); assert(K().length === n && was.length === n, 'and back'); }
  $('deleteElem').dispatch('click', {});
  // both dancers on the same foot (hand to hand, side by side): she does what he does, from her own place
  $('newElem').dispatch('click', {}); $('feName').value = 'same foot test'; $('feStart').value = 'side'; $('feFree').value = 'RR'; $('feEnd').value = 'side'; $('feFrom').value = '';
  $('feOk').dispatch('click', {});
  assert(E.elem().leader_free_start === 'R' && E.elem().follower_free_start === 'R', 'a figure that both begin with the right foot');
  assert(/both on the right foot/.test($('variant').children[0].textContent), 'the starting-condition dropdown says so: ' + $('variant').children[0].textContent);
  $('head').dispatch('contextmenu', { clientX: 10, clientY: 10 }); pick('insert the first count'); rowMenu(0); pick('insert a kick after 1');
  assert(feetOf('1') === 'LR FR' && feetOf('2') === 'LL FL', 'both begin with the right foot and kick with the left: ' + feetOf('1') + ', ' + feetOf('2'));
  $('mirrorChk').checked = true; $('mirrorChk').dispatch('change', {}); rowEl(0).dispatch('click', {});
  { const st = K()[0], q = E.px([st.x, st.y]); els['floor'].dispatch('mousedown', { button: 0, clientX: q[0], clientY: q[1] }); window.dispatch('mousemove', { clientX: q[0] + 6 * E.view.scale, clientY: q[1] + 30 * E.view.scale }); window.dispatch('mouseup', {});
    assert(near(st.x, 26) && near(st.y, -30) && near(K()[1].x, 60) && near(K()[1].y, -30) && K()[1].foot === 'R', `"follower mirrors leader": her right foot does what his does, from her own place (${K()[1].x},${K()[1].y})`); }
  await tick(500); assert(saved.elements.find(e => e.name === 'same foot test').follower_free_start === 'R' && !saved.elements.some(e => e.name !== 'same foot test' && 'follower_free_start' in e), 'her own free foot is saved only where it is not the mirror of his');
  { const m = composeCalls.length, src = { connect() {}, start() {}, stop() {}, disconnect() {} };   // a stand-in for the browser's sound
    window.AudioContext = class { constructor() { this.state = 'running'; this.currentTime = 0; this.destination = {}; } createBufferSource() { return Object.assign({}, src); } createGain() { return { connect() {}, gain: {} }; } async decodeAudioData() { return { duration: 60 }; } };
    $('play').dispatch('click', {}); await tick(100); const req = composeCalls.slice(m).find(c => c.pad);
    assert(req && req.leader_free === 'R' && req.follower_free === 'R', 'play asks for both right feet'); if ($('play').textContent === 'stop') $('play').dispatch('click', {}); delete window.AudioContext; }
  $('deleteElem').dispatch('click', {});
  // the moving picture is the one render.py makes (acts_ref.json, from make_acts_ref.py)
  const aref = JSON.parse(fs.readFileSync(path.join(__dirname, 'acts_ref.json'), 'utf8'));
  for (const sq of aref.sequences) {
    const tl = E.buildTimeline(aref.swing, JSON.parse(JSON.stringify(sq.composed))); let worst = 0, wrong = 0;
    for (const f of sq.frames) for (const k of ['L.L', 'L.R', 'F.L', 'F.R']) {
      const [d, s] = k.split('.'), p = E.placementAt(tl.tracks[d].tracks[s], f.b), w = E.weightsAt(tl.tracks[d], f.b)[s], a = E.actAt(tl.tracks[d].tracks[s], f.b), r = f[k];
      worst = Math.max(worst, Math.abs(p[0] - r[0]), Math.abs(p[1] - r[1]), Math.abs(p[2] - r[2]), Math.abs(w - r[3]), Math.abs((a.lift || 0) - r[5]), Math.abs((a.touch || 0) - r[6]), Math.abs((a.ring === undefined || a.ring === null ? -1 : a.ring) - r[7]), Math.abs((a.line || 0) - r[8]));
      if ((a.act || '') !== r[4]) wrong++;
    }
    assert(worst < 2e-3 && !wrong, `${sq.elements.join(' + ')}: ${sq.frames.length} moments as render.py makes them (worst difference ${worst.toExponential(1)}, ${wrong} other signs)`);
  }
  // ---- opening a composition composes it afresh, after saving an element edit that was still waiting
  els['modeElements'].dispatch('click', {});
  els['element'].dispatch('change', { target: { value: 'rock step' } });
  $('rows').children[0].dispatch('click', {});
  { const st = E.elem().steps[0], q = E.px([st.x, st.y]);
    els['floor'].dispatch('mousedown', { button: 0, clientX: q[0], clientY: q[1] }); window.dispatch('mousemove', { clientX: q[0] + 3 * E.view.scale, clientY: q[1] }); window.dispatch('mouseup', {}); }
  saved = null; const nCalls = composeCalls.length;
  els['modeCompositions'].dispatch('click', {}); await tick(150);
  assert(saved !== null && composeCalls.length > nCalls, 'switching to a composition saves the waiting element edit first, then composes');
  document.dispatchKey({ key: 'z', ctrlKey: true });
  // ---- the page "from videos": what was read from the class videos; it becomes the user's by a click and not before
  els['modeElements'].dispatch('click', {}); await tick(500);
  { const names = () => E.data.elements.map(keyOf).join(), keyOf = e => [e.name, e.start_state, e.leader_free_start, e.end_state].join('|'), show = i => els['element'].dispatch('change', { target: { value: String(i) } });
    const before = names(), nComps = E.comps.length, words = () => $('draftText').textContent, listed = () => els['element'].children.flatMap(g => g.children.map(o => g.label + ': ' + o.textContent)), undoBtn = () => $('undo').dispatch('click', {});
    assert($('modeDrafts').style.display === '' && $('draftBox').style.display === 'none', 'there are drafts, so there is a page "from videos"');
    $('modeDrafts').dispatch('click', {}); saves.length = 0;
    assert(E.mode === 'drafts' && $('draftBox').style.display === 'block' && $('elemEdit').style.display === 'none' && $('compEdit').style.display === 'none', 'the page shows its own box and no editing buttons');
    assert(listed().join('; ') === 'Class 1: ✓ triple step (2 beats); Class 1: walk past (2 beats); Class 2: ✓ circle (8 beats); Class 2: tap (1 beat); Class 3: triple step (3 beats)', 'the dropdown lists the figures dance by dance and marks the ones the user has: ' + listed().join('; '));
    assert(E.elem().name === 'triple step' && /it is in your elements/.test(words()) && $('takeDraft').disabled, 'a figure the user has cannot be taken over again');
    show(1); assert(E.elem().name === 'walk past' && $('draftDance').textContent === 'Class 1 (course: Second course)' && /from side, left foot free → hand to hand/.test(words()) && /0:12, 1:15/.test(words()) && /Not sure of count 2/.test(words()) && !$('takeDraft').disabled, 'a new figure: from where to where, when it is danced in the video, what is unsure: ' + words());
    const was = JSON.stringify(E.elem()), steps0 = E.undo.length; $('rows').children[0].dispatch('click', {});
    for (const key of ['k', 't', 's', 'b', 'Delete', 'ArrowDown']) document.dispatchKey({ key }); $('rows').children[0].dispatch('contextmenu', { clientX: 10, clientY: 10 });
    { const st = E.elem().steps[0], q = E.px([st.x, st.y]); for (const button of [0, 2]) { els['floor'].dispatch('mousedown', { button, clientX: q[0], clientY: q[1] }); window.dispatch('mousemove', { clientX: q[0] + 30, clientY: q[1] + 30 }); window.dispatch('mouseup', {}); } }
    await tick(500); assert(JSON.stringify(E.elem()) === was && E.undo.length === steps0 && !saves.length, 'nothing on this page can be changed by keys, mouse or menu, and nothing is saved');
    undoBtn(); assert(names() === before && E.undo.length === steps0, 'ctrl-z does not reach edits made on the other page');
    $('takeDraft').dispatch('click', {}); await tick(500);
    { const got = E.data.elements[E.data.elements.length - 1];
      assert(E.mode === 'drafts' && got.name === 'walk past' && !('source' in got) && !('notes' in got) && got.steps.length === 4 && got.steps[2].kind === 'kick', '"take it over" makes it one of the user\'s elements');
      assert(saves.join() === 'elements' && saved.elements.some(e => e.name === 'walk past') && saved.states.hand_to_hand && saved.states.hand_to_hand.hands[0] === 'LR-FR', 'and saves it with the position it needs');
      assert(got.course === 'second' && got.taken_from === 'walk_past.json', 'it belongs to the course of its class, and remembers the draft it was: ' + got.course + ', ' + got.taken_from);
      // the user calls it something else: it is still that draft, which is neither offered again nor shown beside it in the app
      got.name = 'strut'; show(1); assert($('takeDraft').disabled && /as "strut"/.test(words()), 'a figure taken over and renamed is still theirs: ' + words()); got.name = 'walk past'; show(1);
      // the list of the elements page, by course now that there are two; the first element is one of the first course's
      els['modeElements'].dispatch('click', {}); const groups = els['element'].children;
      assert(groups.map(g => g.label).join() === 'Second course,First course' && groups[0].children.map(o => o.textContent).join() === 'walk past (1 starting condition)' && groups[1].children.length === new Set(before.split(',').map(k => k.split('|')[0])).size, 'the elements are listed course by course: ' + groups.map(g => g.label + ' ' + g.children.length).join('; '));
      els['element'].dispatch('change', { target: { value: groups[0].children[0].value } }); assert(E.elem().name === 'walk past', 'and one is picked from its course\'s group');
      $('modeDrafts').dispatch('click', {}); show(1); }
    assert($('takeDraft').disabled && listed()[1].startsWith('Class 1: ✓ ') && /now in your elements/.test($('status').textContent), 'now it is marked: ' + $('status').textContent);
    $('takeDraft').dispatch('click', {}); await tick(100); assert(saves.length === 1 && E.data.elements.filter(e => e.name === 'walk past').length === 1, 'a second click does nothing');
    undoBtn(); await tick(100); assert(names() === before && !E.data.states.hand_to_hand && !saved.elements.some(e => e.name === 'walk past') && !saved.states.hand_to_hand && !$('takeDraft').disabled, 'undo takes it back, the position too');
    saves.length = 0; $('takeDance').dispatch('click', {}); $('takeDance').dispatch('click', {}); await tick(100);   // twice: the second click does nothing
    assert(saves.join() === 'elements,compositions' && E.data.elements.some(e => e.name === 'walk past') && E.comps.length === nComps + 1 && savedComps.compositions.some(c => c.name === 'Class 1' && c.course === 'second' && c.taken_from === 'Class 1'), '"take over the whole dance" saves the missing figures, then the dance as a composition: ' + saves.join());
    assert($('takeDance').disabled && /in your compositions as "Class 1"/.test($('status').textContent), 'and says so: ' + $('status').textContent);
    E.comps.find(c => c.name === 'Class 1').name = 'my own name for it';
    undoBtn(); await tick(100); assert(names() === before && E.comps.length === nComps && !savedComps.compositions.some(c => c.taken_from === 'Class 1'), 'undo takes the whole dance back, also when it has got another name');
    // a figure taken over first and renamed: the dance comes with the new name, whatever stands round it in its entry
    strictCompose = true; show(1); $('takeDraft').dispatch('click', {}); await tick(100); E.data.elements[E.data.elements.length - 1].name = 'strut';
    $('takeDance').dispatch('click', {}); await tick(100); $('takeDance').dispatch('click', {}); await tick(100);
    assert(E.comps.length === nComps, 'a dance that cannot be danced (the new name is not saved yet) does not go into the compositions'); assert(/is not taken over: it cannot be danced with your figures \(no skeleton for 'strut'\)/.test($('status').textContent), 'and the page says why: ' + $('status').textContent);
    saved.elements.push({ name: 'strut' }); show(1); $('takeDance').dispatch('click', {}); await tick(100);
    assert(JSON.stringify(E.comps[E.comps.length - 1].elements) === JSON.stringify(['say: hello', 'triple step', '(strut x2 → hand_to_hand)']) && !('dances' in E.comps[E.comps.length - 1]), 'a dance names the figure as the user does: ' + JSON.stringify(E.comps[E.comps.length - 1].elements));
    undoBtn(); await tick(100); undoBtn(); await tick(100); undoBtn(); await tick(100); undoBtn(); await tick(100); strictCompose = false; assert(names() === before && E.comps.length === nComps, 'and all of it back: ' + E.comps.length);
    const circles = () => JSON.stringify(E.data.elements.filter(e => e.name === 'circle')), was2 = circles(); show(2);
    assert(/yours is different and stays as it is/.test(words()) && $('takeDraft').disabled && !$('takeDance').disabled, 'a figure the user dances differently: ' + words());
    saves.length = 0; $('takeDance').dispatch('click', {}); await tick(100);
    assert(saves.join() === 'elements' && circles() === was2 && E.data.elements.some(e => e.name === 'tap' && !('course' in e)), 'the dance brings its new figure and leaves the user\'s own circle alone');
    undoBtn(); await tick(100); assert(names() === before, 'and back');
    // two courses may have a figure of the same name, start, feet and ending: the Charleston's "send out" is no Lindy Hop send out
    { const triples = () => E.data.elements.filter(e => e.name === 'triple step' && e.beats === 3), n = E.data.elements.length; show(4); assert(!$('takeDraft').disabled, 'a figure of another course with the name of one of theirs can be taken over: ' + words());
      $('takeDraft').dispatch('click', {}); await tick(100);
      assert(E.data.elements.length === n + 1 && triples().length === 1 && triples()[0].course === 'second' && saved.elements.length === n + 1 && $('takeDraft').disabled, 'and stands beside theirs, in its own course'); undoBtn(); await tick(100); assert(names() === before, 'and back again'); }
    refuseOnce = true; show(1); $('takeDraft').dispatch('click', {}); await tick(100);
    assert(!refuseOnce && saved.elements.some(e => e.name === 'walk past') && saved.states.hand_to_hand, 'the file changed on disk meanwhile: the figure is put into the newer file, with its position');
    const m = composeCalls.length, src = { connect() {}, start() {}, stop() {}, disconnect() {} };
    window.AudioContext = class { constructor() { this.state = 'running'; this.currentTime = 0; this.destination = {}; } createBufferSource() { return Object.assign({}, src); } createGain() { return { connect() {}, gain: {} }; } async decodeAudioData() { return { duration: 60 }; } };
    show(3); $('play').dispatch('click', {}); await tick(100); const req = composeCalls.slice(m).find(c => c.pad);
    assert(req && req.drafts === true && req.elements[0] === 'tap', 'play asks for the draft, not for an element of the user\'s'); if ($('play').textContent === 'stop') $('play').dispatch('click', {}); delete window.AudioContext;
    rendered = null; $('render').dispatch('click', {}); await tick(50); assert(rendered === null && /take it over first/.test($('status').textContent), '"render video" says to take it over first'); }
  // ---- an element renamed or deleted: the page names the dances that this breaks, in every course
  { els['modeElements'].dispatch('click', {}); strictCompose = true; saved = { elements: JSON.parse(JSON.stringify(E.data.elements)) }; const n = E.comps.length, name = 'lead underarm pass'; E.comps.push({ name: 'a dance', course: 'second', start_state: 'facing', repeat: 1, elements: [name + ' x2'], notes: '' });
    const at = nm => els['element'].dispatch('change', { target: { value: nm } }), form = (nm, e) => { $('editElem').dispatch('click', {}); $('feName').value = nm; $('feStart').value = e.start_state; $('feFree').value = e.leader_free_start; $('feEnd').value = e.end_state; $('feCourse').value = 'first'; $('feOk').dispatch('click', {}); };
    const all = E.data.elements.filter(e => e.name === name).length; at(name); for (let i = 0; i < all; i++) { at(name); form('changed places', E.elem()); await tick(700); }
    assert(/no longer be danced: .*\ba dance\b/.test($('status').textContent), 'renaming the last of its versions names the dance: ' + $('status').textContent); for (let i = 0; i < all; i++) { document.dispatchKey({ key: 'z', ctrlKey: true }); await tick(500); }
    assert(E.data.elements.filter(e => e.name === name).length === all, 'and back');
    // the dance is given the new name, and then the renaming is undone: that breaks it too
    at(name); for (let i = 0; i < all; i++) { at(name); form('changed places', E.elem()); await tick(700); } E.comps[n].elements = ['changed places x2']; document.dispatchKey({ key: 'z', ctrlKey: true }); await tick(700);
    if (all > 1) for (let i = 1; i < all; i++) { document.dispatchKey({ key: 'z', ctrlKey: true }); await tick(700); }
    assert(/^undone; now these can no longer be danced: a dance\b/.test($('status').textContent), 'an undo that breaks a dance says so too: ' + $('status').textContent); E.comps.splice(n, 1); strictCompose = false; }
  // ---- the course of an element and of a composition (the app keeps the courses apart)
  { els['modeElements'].dispatch('click', {}); els['element'].dispatch('change', { target: { value: 'rock step' } }); const cur = E.elem(), was = JSON.stringify(cur);
    assert(!('course' in cur), 'an element of the first course does not say so');
    $('editElem').dispatch('click', {}); assert(/id="feCourse"/.test($('ovBody').innerHTML) && /<option value="first" selected>First course/.test($('ovBody').innerHTML), 'the form shows the course it belongs to');
    const fill = course => { $('feName').value = cur.name; $('feStart').value = cur.start_state; $('feFree').value = cur.leader_free_start; $('feEnd').value = cur.end_state; $('feCourse').value = course; $('feOk').dispatch('click', {}); };
    fill('second'); await tick(600); assert(E.elem().course === 'second' && saved.elements.some(e => e.name === 'rock step' && e.course === 'second'), 'and moves it to another one');
    $('editElem').dispatch('click', {}); fill('first'); await tick(600); assert(JSON.stringify(E.elem()) === was, 'and back: it is what it was');
    els['modeCompositions'].dispatch('click', {}); await tick(150); const n = E.comps.length; $('newComp').dispatch('click', {}); await tick(150); const c = E.comps[n];
    assert(c && !('course' in c) && $('compCourse').value === 'first', 'a new composition belongs to the course of the one that was open');
    $('compCourse').dispatch('change', { target: { value: 'second' } }); await tick(600); assert(c.course === 'second' && savedComps.compositions[n].course === 'second', 'until it is given another');
    assert(els['element'].children.map(g => g.label).join() === 'Second course,First course', 'the compositions are listed course by course too: ' + els['element'].children.map(g => g.label).join()); }
})();
