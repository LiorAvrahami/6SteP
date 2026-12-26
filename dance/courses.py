"""The courses the app keeps apart (courses.json), and what each of them is made of.

    python dance/courses.py            what is in each course, and what could not go in

The user, 2026-12-25: "it's best to have separation between the courses". So every course has its own data in the app: its own
elements, compositions, daily exercise and quick recap; nothing that is added to one can change another.

- An element or a composition of the user's says which course it belongs to with "course"; without it, it is the default course's
  (their first one). The editor writes it, nobody else.
- A course also holds the drafts from its class videos (from_videos/drafts, each dance's routine.json says which course it is) until the
  user takes them over; they are marked "draft": true, and the app says so. What was taken over replaces its draft ("taken_from"), also in the
  draft dances and under a new name.
- What a course's dances need from another one (the rock step in a dance of the second course) comes along, marked "borrowed": true: exactly
  the versions they dance. Explore lists it with the building blocks.
- What is danced in the app is what the editor dances: build() compares the two.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import model

FILE = os.path.join(HERE, 'courses.json')
DRAFTS = os.path.join(HERE, 'from_videos', 'drafts')
SWING = 0.67


def _read(*path):
    with open(os.path.join(*path), encoding='utf-8') as f:
        return json.load(f)


def load():
    return _read(FILE)

def ids():
    return [c['id'] for c in load()['courses']]

def of(thing, main=None):
    """the course an element or a composition belongs to"""
    return thing.get('course') or main or load()['default']

def positions():
    """the positions that the drafts need and the user may not have yet"""
    return _read(HERE, 'from_videos', 'positions.json')['states']


# ---------- the drafts

def dances(top=DRAFTS, aside=False):
    """[(folder, routine)] of the drafts: the dances of the class videos in the order of the weeks, then what was put together from
    them (it has no seconds in a video: the daily exercises). aside: with the figures that the user has set aside until they are fixed ("aside" in
    their routine.json): the editor shows them, the app does not have them"""
    if not os.path.isdir(top): return []
    all_ = [(d, _read(top, d, 'routine.json')) for d in sorted(os.listdir(top)) if os.path.exists(os.path.join(top, d, 'routine.json'))]
    all_ = [(d, r) for d, r in all_ if aside or not r.get('aside')]
    return sorted(all_, key=lambda x: (not any(f.get('times') for p in x[1]['passages'] for f in p['figures']), x[0]))

def draft_files(top=DRAFTS, course=None):
    """{file: element} of the drafts, of one course or of all. Two courses may have drafts of the same name: ask for one course where that matters"""
    return {x: _read(top, d, x) for d, r in dances(top) if course is None or r.get('course') == course
            for x in sorted(os.listdir(os.path.join(top, d))) if x.endswith('.json') and x != 'routine.json'}

def drafts_of(course, top=DRAFTS):
    """the drafts of a course: its elements, [(file, element)] in the order they are first danced, and its compositions"""
    files, by = draft_files(top, course), {}
    for x, e in files.items(): by.setdefault((e['name'], e['start_state'], e['end_state']), []).append(x)   # two may differ in the free foot alone
    elements, comps = [], []
    for d, r in dances(top):
        if r.get('course') != course: continue
        for p in r['passages']:
            state = p['start_state']
            for f in p['figures']:
                for x in by.get((f['name'], state, f['end']), []):
                    if x not in elements: elements.append(x)
                state = f['end']
        comps += r.get('compositions', [])
    return [(x, files[x]) for x in elements], comps

def draft_parts(comp, routine, files, user):
    """What a draft dance dances, entry by entry: [[file of a draft or key of an element of the user's, ...], ...], nothing for a "say:".
    Its routine says how every figure ends, so a version that the user makes later changes nothing. files: the drafts of its course; user: the
    user's elements, as that course finds them."""
    parts = [model.expand_sequence([t], []) for t in comp['elements']]; names = [x[0] for p in parts for x in p]
    run = next((p for p in routine['passages'] if [f['name'] for f in p['figures']] == names), None)
    if run is None: return None
    pool = {'states': {**positions(), **user['states']}, 'elements': list(files.values()) + [e for e in user['elements'] if model.element_file(e, False) not in files]}
    r = model.compose(pool, names, run['start_state'], SWING, leader_free=run['free'][0], follower_free=run['free'][1:] or None, ends=[f['end'] for f in run['figures']])
    if r['errors']: return None
    file_of = {key(e): x for x, e in files.items()}; ks = [danced_key(e) for e in r['elements']]; out = []
    for p in parts: out.append([file_of.get(k, k) for k in ks[:len(p)]]); ks = ks[len(p):]
    return out


# ---------- a course

def key(e):
    return (e['name'], e['start_state'], model.feet_key(model.free_start(e)), e['end_state'])

def danced_key(c):
    """the same of an element in what model.compose returns"""
    return (c['name'], c['start_state'], model.feet_key({'L': c['free'], 'F': c['free_f']}), c['end_state'])

def danced(comp, data, subs):
    """the elements that a composition dances with this data, as keys, or None and why it cannot be danced"""
    r = model.compose(data, model.composition_sequence(comp, subs, data['elements']), comp.get('start_state', 'side'), SWING, ends=model.composition_ends(comp, subs, data['elements']))
    return (None, r['errors']) if r['errors'] else ([danced_key(e) for e in r['elements']], [])

def blocks_in(entries, subs, inside=()):
    """the names of the building blocks that a list of entries opens"""
    out = set()
    for t in entries:
        name = '' if str(t).strip().lower().startswith('say:') else model.parse_entry_full(t)[0]
        if name in subs and name not in inside: out |= {name} | blocks_in(subs[name]['elements'], subs, (*inside, name))
    return out

def renamed(entries, parts, name_of, end_of, apart=False):
    """a draft dance's entries with the names that its figures have now, each with its ending where all its repetitions have the same;
    apart: an entry of its own for every change of the ending too"""
    out = []
    for t, ks in zip(entries, parts):
        if not ks: out.append(t); continue
        quiet, runs = model.parse_entry_full(t)[3], []
        for k in ks:
            if runs and runs[-1][0] == name_of(k) and not (apart and end_of(k) not in runs[-1][1]): runs[-1][1].append(end_of(k))
            else: runs.append((name_of(k), [end_of(k)]))
        out += [model.make_entry(n, len(ends), ends[0] if len(set(ends)) == 1 else None, quiet) for n, ends in runs]
    return out


def build(course, data=None, doc=None):
    """What the app gets for a course: the skeletons file, the compositions file, what was left out and why, and what is wrong: a
    composition or a building block of the user's that the app would dance otherwise than the editor.
    data, doc: the user's skeletons and compositions, when they are not the ones on disk."""
    main = load()['default']; data = data or model.load(); doc = doc or _read(model.COMPOSITIONS); seen = model.of_course(data, None if course == main else course)
    user = data['elements']; place = {id(e): i for i, e in enumerate(user)}; mine = [e for e in user if of(e, main) == course]; files = draft_files(course=course)
    all_subs = doc.get('sub_compositions', [])
    subs = [c for c in all_subs if of(c, main) == course]; comps = [c for c in doc.get('compositions', []) if of(c, main) == course]

    # the user's version of a draft: what it became when it was taken over, whatever they call it now, or one of the same name, start, feet and
    # ending that they made in this course themselves. (One that they made in another course is no reason to hide the draft. The editor can take
    # that draft over only after one of the two has another name: an element's file is called after these four.)
    now = {model.element_file(e, False): e for e in mine}; now.update({e['taken_from']: e for e in user if e.get('taken_from')})
    draft_elements, _ = drafts_of(course)
    elements, waiting = [], []
    for x, e in draft_elements:      # in the order of the classes, the user's own in the place of their drafts
        own = now.get(x)
        if own is None: waiting.append({**{k: v for k, v in e.items() if k not in ('source', 'notes')}, 'draft': True}); elements.append(waiting[-1])
        elif of(own, main) == course and not any(own is q for q in elements): elements.append(own)
    elements += [e for e in mine if not any(e is q for q in elements)]

    # what they need from another course: exactly the versions that are danced, and none that this course has itself (model.of_course)
    lent, lent_subs = [], []
    def lend(k):
        for e in seen['elements']:
            if key(e) == k and of(e, main) != course and not any(e is q for q in lent): lent.append(e)
    want = {}      # the user's own, as the editor dances them: with everything they have
    for c in subs + comps:
        want[id(c)], _why = danced(c, seen, all_subs)
        for k in want[id(c)] or []: lend(k)
        block = {s['name']: s for s in model.blocks_for(c, all_subs, user)}      # as this one finds them: its own course's first
        for n in sorted(blocks_in(c['elements'], block)):
            if of(block[n], main) != course and not any(q['name'] == n for q in lent_subs): lent_subs.append(block[n])
    # a dance that the user made for this course with another course's figure, of which there is a draft here with the same name, start, feet and
    # ending: theirs is danced, and the draft waits outside
    clash = {model.element_file(e, False) for e in lent} & {model.element_file(e, False) for e in waiting}
    elements = [e for e in elements if not (any(e is q for q in waiting) and model.element_file(e, False) in clash)]
    drafts, left = [], [f'the draft {x}: one of the compositions dances another figure of that name' for x in sorted(clash)]      # the draft dances, as they were written, with the figures that the user has now
    # (two courses may each have a "Quick recap": only one of this course's own keeps the draft of that name away)
    have = {c['name'] for c in doc.get('compositions', []) if of(c, main) == course} | {c['taken_from'] for c in doc.get('compositions', []) if c.get('taken_from')}
    for _d, r in dances():
        for c in r.get('compositions', []) if r.get('course') == course else []:
            if c['name'] in have: continue
            parts = draft_parts(c, r, files, seen)
            if parts is None: left.append(f"{c['name']}: its figures do not fit together any more"); continue
            if any(k in clash for ks in parts for k in ks): left.append(f"{c['name']}: a draft that it dances waits outside"); continue
            as_now = {k: now.get(k) or (files[k] if isinstance(k, str) else next(e for e in seen['elements'] if key(e) == k)) for ks in parts for k in ks}
            for e in as_now.values():
                if any(e is q for q in user): lend(key(e))
            drafts.append((c, parts, as_now))

    # the versions of one name in the order in which the editor tries them, the drafts after the user's own; the names in the order of the classes
    # (the first course: as the user has them)
    every = elements + [{**e, 'borrowed': True} for e in lent]; index = {id(e): place.get(id(e), len(user)) for e in elements}
    for e, src in zip(every[len(elements):], lent): index[id(e)] = place[id(src)]
    names = {}
    for e in every: names.setdefault(e['name'], len(names))
    every.sort(key=(lambda e: index[id(e)]) if course == main else (lambda e: (names[e['name']], index[id(e)])))
    subs = subs + [{**c, 'borrowed': True} for c in lent_subs]
    # the positions of the drafts only where the course dances them, also once they are the user's; theirs win
    new = positions(); used = {k for e in every for k in (e['start_state'], e['end_state'])}
    states = {k: v for k, v in {**new, **data['states']}.items() if k in used or k not in new}
    lead = lead_in(course, every)
    out = {**{k: v for k, v in data.items() if k != 'elements'}, **({'lead_in': lead} if lead else {}), 'states': states, 'elements': every}

    wrong = []
    for c in [c for c in subs if not c.get('borrowed')] + comps:
        got, why = danced(c, out, subs)
        if want[id(c)] is not None and got != want[id(c)]:
            wrong.append(f"{c['name']}: the app would dance it otherwise than the editor" + (f' ({"; ".join(why)})' if why else ': ' + next(f'{b[0]} from {b[1]} to {b[3]}, not to {a[3]}' if a[:3] == b[:3] else f'{b[0]}, not {a[0]}' for a, b in zip(want[id(c)], got) if a != b)))
    fit = []
    for c, parts, as_now in drafts:
        wants = [key(as_now[k]) for ks in parts for k in ks]
        for apart in (False, True):
            d = {**c, 'elements': renamed(c['elements'], parts, lambda k: as_now[k]['name'], lambda k: as_now[k]['end_state'], apart), 'draft': True}
            got, why = danced(d, out, subs)
            if got == wants: fit.append(d); break
        else: left.append(f"{c['name']}: " + ('; '.join(why) if why else 'a building block of the course has the name of one of its figures'))
    # a daily exercise first and then the quick recap, as in the user's own list
    fit.sort(key=lambda c: 0 if 'exercise' in c['name'].lower() else 1 if c['name'] == 'Quick recap' else 2)
    return out, {**{k: v for k, v in doc.items() if k not in ('compositions', 'sub_compositions')}, 'compositions': comps + fit, 'sub_compositions': subs}, left, wrong


def lead_in(course, elements):
    """The name of the element with which a course's dancers come into a part that a swipe went to ("lead_in"), as it is called now; nothing when the
    course names none. It has to fill the four beats before the part and to end as it begins, or the app could not use it."""
    want = next(c for c in load()['courses'] if c['id'] == course).get('lead_in')
    if not want: return None
    for e in elements:
        if want.lower() not in (e['name'].lower(), first_name(e)): continue
        if e['beats'] == 4 and e['start_state'] == e['end_state'] and model.free_start(e) == model.element_free_feet_end(e): return e['name']
    sys.exit(f'REFUSING: {FILE}: the lead-in of the course {course}, "{want}", is not an element of four beats that ends as it begins')

def first_name(e):
    """what an element was called as a draft, before the user took it over, in small letters"""
    return str(e.get('taken_from', '')).split('__')[0].replace('_', ' ').lower()


def picks(course, elements):
    """The rows of a course's Elements list for the app: the user's own list ("elements"), or every element of its own but for the building blocks
    that "blocks" names; nothing when the course says neither. course: its entry in courses.json; elements: as build() returns them."""
    if 'elements' in course or 'blocks' not in course: return course.get('elements')
    short, names = course['blocks'].get('beats', 1), {n.lower() for n in course['blocks'].get('names', [])}; own = [e for e in elements if not e.get('borrowed')]
    block = lambda e: e['beats'] <= short or e['name'].lower() in names or first_name(e) in names; out = []
    for name in dict.fromkeys(e['name'] for e in own):
        its = [e for e in own if e['name'] == name]; yes = [e for e in its if not block(e)]
        if yes: out.append(name if len(yes) == len(its) else {'name': name, 'only': [[e['start_state'], e['end_state']] for e in yes]})
    return out


def main():
    for c in load()['courses']:
        sk, co, left, wrong = build(c['id']); n = lambda test: sum(1 for e in sk['elements'] if test(e))
        print(f"{c['name']}: {n(lambda e: not e.get('draft') and not e.get('borrowed'))} elements of the user's, {n(lambda e: e.get('draft'))} drafts, "
              f"{n(lambda e: e.get('borrowed'))} borrowed; compositions: {', '.join(x['name'] + (' (draft)' if x.get('draft') else '') for x in co['compositions']) or 'none'}")
        for x in left: print('   left out:', x)
        for x in wrong: print('   WRONG:', x)


if __name__ == '__main__': main()
