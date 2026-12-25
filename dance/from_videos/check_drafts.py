"""Checks the drafts of all the dances: python dance/from_videos/check_drafts.py [folder, else dance/from_videos/drafts] [--list]

Every figure keeps the rules of dance/check.py; its file has the name the editor would give it, and no file of the user's has that name (but
the element that they made of it, by taking it over);
every dance's running order fits together from its first figure to its last, with the beats it takes in the video; its composition (what
the editor's "take over the whole dance" gives the user) is the same dance; and no draft lies there that nobody dances; every dance says which course it is. Exit 1 on any fault.
the counts are beats, one step, touch or kick on each (beat.py). A dance that is faster or slower than any the user has counted says in its routine.json why that is right: "beat".
LOOK is no fault:
- a join that turns the couple by more than 25 degrees, because a free foot is left far from where it would stand beside
  the other one. When it swings or touches at the end in the video, draw that kick or touch, and the join is straight;
- a figure that ends with the leader's touch back or rock step: that is mostly the first beat of the next one (the user, 2026-12-25);
- two figures with the same feet but for the last beat, or one only longer: versions of one element.

--list only says which figures there are, the user's own and the drafts: name, start, end, beats, which feet are free at the start."""
import glob, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import model, check, courses, beside, beat


def by_beat(e):
    """what is done on every beat of an element, without the legs that only swing"""
    out = {}
    for s in e['steps']:
        if not (beat.half(s['count']) and s.get('kind') == 'kick'): out.setdefault(beat.whole(s['count']), set()).add((s['dancer'], s['foot'], s.get('kind'), beat.half(s['count']), round(s['x'] / 9), round(s['y'] / 9), round(s['heading'] / 45)))
    return out

def ends_back(P, i):
    """does figure i of a passage end with the leader's touch back, or with his rock step"""
    mine = [(s, back) for s, back in zip(P.comp['steps'], beat.swings(P)) if s['element'] == i and s['dancer'] == 'L' and not back]
    if len(mine) < 3: return None
    t = P.comp['elements'][i]['start']
    def behind(s):      # how far behind the foot that carries before it
        q = P.feet(s['t'] - 0.02)['L.' + model.OTHER[s['foot']]]; a = math.radians(q[2]); return -((s['x'] - q[0]) * math.sin(a) + (s['y'] - q[1]) * math.cos(a))
    last, before = mine[-1][0], mine[-2][0]
    if last['kind'] == 'touch' and behind(last) > 15: return 'touch back'
    if not last['kind'] and not before['kind'] and last['t'] - before['t'] <= 1.01 and before['t'] > t + 0.9 and behind(before) > 25 and before['foot'] == 'L': return 'rock step'

def main():
    args = [a for a in sys.argv[1:] if a != '--list']; top = os.path.abspath(args[0] if args else os.path.join(HERE, 'drafts')); bad, danced, n = [], set(), 0
    if '--list' in sys.argv:
        say = lambda e, whose: print(f"{e['name']} | {e['start_state']} -> {e['end_state']} | {e['beats']} | {model.feet_key(model.free_start(e))} | {whose}" + (f" | {e['notes']}" if e.get('notes') else ''))
        for e in sorted(model.load()['elements'], key=lambda e: (e['name'].lower(), e['start_state'])): say(e, "the user's own")
        for f in sorted(glob.glob(os.path.join(top, '*', '*__*.json'))): say(json.load(open(f, encoding='utf-8')), 'draft of ' + os.path.basename(os.path.dirname(f)))
        return
    dances = sorted(glob.glob(os.path.join(top, '*', 'routine.json')))
    if not dances: sys.exit(f'no dance in {top}')
    data = beside.load_data(os.path.dirname(dances[0])); own = {model.element_file(e) for e in model.load()['elements'] if e.get('taken_from') != model.element_file(e)}; seen = {}
    key = lambda e: (e['name'], e['start_state'], e['end_state'])
    for r in dances:
        d = os.path.dirname(r); dance = os.path.basename(d); course = json.load(open(r, encoding='utf-8')).get('course')
        if course not in courses.ids(): bad.append(f'{dance}: its routine.json does not say which course it is ({course!r}; dance/courses.json has {", ".join(courses.ids())})')
        for f in sorted(glob.glob(os.path.join(d, '*.json'))):
            if f == r: continue
            e = json.load(open(f, encoding='utf-8')); n += 1; name = os.path.basename(f)
            if model.element_file(e) != name: bad.append(f'{dance}/{name}: its file should be called {model.element_file(e)}')
            if name in own: bad.append(f'{dance}/{name}: the user has an element of this name, start and end')
            if name in seen: bad.append(f'{dance}/{name}: also in {seen[name]}')
            seen[name] = dance; bad += [f'{dance}/{name}: {x}' for x in check.check_element(e, data['states'], [])[0]]
    turns, look, join = [], {}, model.couple_frame
    def joined(start, feet, before, weighted=None):
        f = join(start, feet, before, weighted); turns.append(model.norm_angle(f.h - before.h)); return f
    model.couple_frame = joined
    for r in dances:
        dance = os.path.basename(os.path.dirname(r)); doc = json.load(open(r, encoding='utf-8')); runs = []
        for p in doc['passages']:
            turns.clear(); c = model.compose(data, [f['name'] for f in p['figures']], p['start_state'], beside.SWING, leader_free=p['free'][0], follower_free=p['free'][1:] or None,
                                             ends=[f['end'] for f in p['figures']])
            if c['errors']: bad += [f'{dance}: {x}' for x in c['errors']]; continue
            bad += [f"{dance}: {f['name']} is danced in {f['beats']} beats and drawn in {e['beats']}" for f, e in zip(p['figures'], c['elements']) if f['beats'] != e['beats']]
            danced |= {key(e) for e in c['elements']}; runs.append([key(e) for e in c['elements']])
            for a, b, turn in zip(c['elements'], c['elements'][1:], turns[1:]):
                if abs(turn) > 25: look[f"{dance}: {a['name']} > {b['name']}: the couple is turned by {turn:.0f} degrees at this join"] = 1
        if all(f.get('times') for p in doc['passages'] for f in p['figures']):
            ps = [beside.Passage(data, p) for p in doc['passages']]
            for x in beat.words(*beat.of_passages(ps), doc.get('beat')):
                if x.startswith('FAULT'): bad.append(f'{dance}: {x[6:]}')
                else: look[f'{dance}: {x[4:]}'] = 1
            for P in ps:
                for i, e in enumerate(P.comp['elements']):
                    how = ends_back(P, i)
                    if how: look[f"{dance}: {e['name']} ends with his {how}: is that not the first beat of the next figure?"] = 1
        for comp in doc.get('compositions', []):
            c = model.compose(data, model.composition_sequence(comp, []), comp['start_state'], beside.SWING, ends=model.composition_ends(comp, []))
            if c['errors'] or [key(e) for e in c['elements']] not in runs: bad.append(f"{dance}: the composition {comp['name']} is not the dance: {c['errors'] or [e['name'] for e in c['elements']]}")
        print(f"{dance:18} {doc['title']}: {sum(len(p['figures']) for p in doc['passages'])} figures in {len(doc['passages'])} passage(s)")
    bad += [f'nobody dances {k}' for k in sorted({key(e) for e in data['elements'] if e.get('draft')} - danced)]
    drafts = [(e, by_beat(e)) for e in data['elements'] if e.get('draft') and e['beats'] > 2]
    for k, (a, A) in enumerate(drafts):
        for b, B in drafts[k + 1:]:
            m = int(min(a['beats'], b['beats'])) - 1
            if a['name'] != b['name'] and a['start_state'] == b['start_state'] and m > 1 and all(A.get(q) == B.get(q) for q in range(1, m + 1)):
                look[f"{a['name']} and {b['name']} are the same but for the end: versions of one element?"] = 1
    for x in look: print('  LOOK ', x)
    for x in bad: print('  FAULT', x)
    print(f"{n} drafts, {len(bad)} faults"); sys.exit(1 if bad else 0)


if __name__ == '__main__': main()
