"""The courses the app keeps apart (courses.json), and what each of them is made of.

    python dance/courses.py            what is in each course, and what could not go in

The user, 2026-12-25: "it's best to have separation between the courses". So every course has its own data in the app: its own
elements, compositions, daily exercise and quick recap; nothing that is added to one can change another.

- An element or a composition of the user's says which course it belongs to with "course"; without it, it is the default course's
  (their first one). The editor writes it, nobody else.
- A course also holds the drafts from its class videos (from_videos/drafts, each dance's routine.json says which course it is) until the
  user takes them over; they are marked "draft": true, and the app says so. What was taken over replaces its draft, also under a new
  name ("taken_from").
- What a course's dances need from another one (the rock step in a dance of the second course) comes along, marked "borrowed": true;
  Explore lists it with the building blocks.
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


def dances(top=DRAFTS):
    """[(folder, routine)] of the drafts: the dances of the class videos in the order of the weeks, then what was put together from
    them (it has no seconds in a video: the daily exercises)"""
    if not os.path.isdir(top): return []
    all_ = [(d, _read(top, d, 'routine.json')) for d in sorted(os.listdir(top)) if os.path.exists(os.path.join(top, d, 'routine.json'))]
    return sorted(all_, key=lambda x: (not any(f.get('times') for p in x[1]['passages'] for f in p['figures']), x[0]))


def drafts_of(course, top=DRAFTS):
    """the drafts of a course: its elements in the order they are first danced, and its compositions"""
    files = {}
    for d, _ in dances(top):
        for x in sorted(os.listdir(os.path.join(top, d))):
            if x.endswith('.json') and x != 'routine.json': files[x] = _read(top, d, x)
    by = {(e['name'], e['start_state'], e['end_state']): x for x, e in files.items()}
    elements, comps = [], []
    for d, r in dances(top):
        if r.get('course') != course: continue
        for p in r['passages']:
            state = p['start_state']
            for f in p['figures']:
                x = by.get((f['name'], state, f['end'])); state = f['end']
                if x and x not in elements: elements.append(x)
        comps += r.get('compositions', [])
    return [(x, files[x]) for x in elements], comps


def build(course, data=None, doc=None):
    """What the app gets for a course: (the skeletons file, the compositions file, what was left out and why).
    data, doc: the user's skeletons and compositions, when they are not the ones on disk."""
    main = load()['default']; data = data or model.load(); doc = doc or _read(model.COMPOSITIONS)
    mine = [e for e in data['elements'] if of(e, main) == course]
    draft_elements, draft_comps = drafts_of(course)
    # the user's version wins over its draft, whatever they call it now
    taken = {model.element_file(e) for e in data['elements']} | {e['taken_from'] for e in data['elements'] if e.get('taken_from')}
    known = {model.element_file(e): e for e in mine}; named = {e['taken_from']: e for e in mine if e.get('taken_from')}
    elements = []
    for x, e in draft_elements:      # in the order of the classes, the user's own in the place of their drafts
        own = named.get(x) or known.get(x)
        if own is not None:
            if not any(own is q for q in elements): elements.append(own)
        elif x not in taken: elements.append({**{k: v for k, v in e.items() if k not in ('source', 'notes')}, 'draft': True})
    elements += [e for e in mine if not any(e is q for q in elements)]
    subs = [c for c in doc.get('sub_compositions', []) if of(c, main) == course]
    comps = [c for c in doc.get('compositions', []) if of(c, main) == course]
    have = {c['name'] for c in doc.get('compositions', [])} | {c['taken_from'] for c in doc.get('compositions', []) if c.get('taken_from')}
    waiting = [{**c, 'draft': True} for c in draft_comps if c['name'] not in have]

    # what they dance that is another course's: the building blocks they name, and every version of the elements that the course
    # does not have at all. (An element of the same name in another course is no reason: this course has its own.)
    all_subs = {c['name']: c for c in doc.get('sub_compositions', [])}; own_subs = {c['name'] for c in subs}; own_names = {e['name'] for e in elements}
    lent_subs, lent = [], []
    def lend(name):
        lent.extend({**e, 'borrowed': True} for e in data['elements'] if e['name'] == name and of(e, main) != course and not any(q['name'] == name and model.element_file(q) == model.element_file(e) for q in elements + lent))
    def named_in(entries, inside=()):
        """the elements that a list of entries dances, its building blocks opened (and lent, when they are another course's)"""
        out = set()
        for t in entries:
            if str(t).strip().lower().startswith('say:'): continue
            name = model.parse_entry_full(t)[0]
            if name in all_subs and name not in inside:
                if name not in own_subs and not any(c['name'] == name for c in lent_subs): lent_subs.append({**all_subs[name], 'borrowed': True})
                out |= named_in(all_subs[name]['elements'], (*inside, name))
            else: out.add(name)
        return out
    wanted = {id(c): named_in(c['elements']) for c in subs + comps + waiting}
    for name in sorted(set().union(*wanted.values()) if wanted else ()):
        if name not in own_names: lend(name)
    subs += lent_subs

    states = dict(data['states']); extra = _read(HERE, 'from_videos', 'positions.json')['states']
    if course != main:
        used = {s for e in elements for s in (e['start_state'], e['end_state'])}
        states = {k: v for k, v in {**extra, **data['states']}.items() if k in used or k in data['states']}
    out = {**{k: v for k, v in data.items() if k != 'elements'}, 'states': states, 'elements': elements + lent}
    left = []
    def errors(c):
        return model.compose(out, model.composition_sequence(c, subs), c.get('start_state', 'side'), SWING, ends=model.composition_ends(c, subs))['errors']
    def fits(c):
        """whether it can be danced; when it cannot with the course's own versions of its elements, with another course's as well"""
        e = errors(c)
        if e:
            before = list(lent)
            for name in sorted(wanted.get(id(c), ())): lend(name)
            out['elements'] = elements + lent
            if errors(c): lent[:] = before; out['elements'] = elements + lent; left.append(f"{c['name']}: " + '; '.join(e)); return False
        return True
    for c in comps: fits(c)      # one of the user's that cannot be danced stays (make_assets.py refuses it by name)
    drafts_that_fit = [c for c in waiting if fits(c)]    # one that dances a figure the user has renamed no longer fits: theirs is the newer word
    # a daily exercise first, as in the user's own list
    drafts_that_fit.sort(key=lambda c: 'exercise' not in c['name'].lower())
    return out, {**{k: v for k, v in doc.items() if k not in ('compositions', 'sub_compositions')}, 'compositions': comps + drafts_that_fit, 'sub_compositions': subs}, left


def main():
    for c in load()['courses']:
        sk, co, left = build(c['id']); n = lambda test: sum(1 for e in sk['elements'] if test(e))
        print(f"{c['name']}: {n(lambda e: not e.get('draft') and not e.get('borrowed'))} elements of the user's, {n(lambda e: e.get('draft'))} drafts, "
              f"{n(lambda e: e.get('borrowed'))} borrowed; compositions: {', '.join(x['name'] + (' (draft)' if x.get('draft') else '') for x in co['compositions']) or 'none'}")
        for x in left: print('   left out:', x)


if __name__ == '__main__': main()
