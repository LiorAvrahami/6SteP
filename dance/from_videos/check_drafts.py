"""Checks the drafts of all the dances: python dance/from_videos/check_drafts.py [folder, else dance/from_videos/drafts] [--list]

Every figure keeps the rules of dance/check.py; its file has the name the editor would give it, and no file of the user's has that name (but
the element that they made of it, by taking it over);
every dance's running order fits together from its first figure to its last, with the beats it takes in the video; its composition (what
the editor's "take over the whole dance" gives the user) is the same dance; and no draft lies there that nobody dances; every dance says which course it is. Exit 1 on any fault.
LOOK is no fault: a join that turns the couple by more than 25 degrees, because a free foot is left far from where it would stand beside
the other one. When it swings or touches on the last count in the video, draw that kick or touch, and the join is straight.

--list only says which figures there are, the user's own and the drafts: name, start, end, beats, which feet are free at the start."""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import model, check, courses, beside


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
        for comp in doc.get('compositions', []):
            c = model.compose(data, model.composition_sequence(comp, []), comp['start_state'], beside.SWING, ends=model.composition_ends(comp, []))
            if c['errors'] or [key(e) for e in c['elements']] not in runs: bad.append(f"{dance}: the composition {comp['name']} is not the dance: {c['errors'] or [e['name'] for e in c['elements']]}")
        print(f"{dance:18} {doc['title']}: {sum(len(p['figures']) for p in doc['passages'])} figures in {len(doc['passages'])} passage(s)")
    bad += [f'nobody dances {k}' for k in sorted({key(e) for e in data['elements'] if e.get('draft')} - danced)]
    for x in look: print('  LOOK ', x)
    for x in bad: print('  FAULT', x)
    print(f"{n} drafts, {len(bad)} faults"); sys.exit(1 if bad else 0)


if __name__ == '__main__': main()
