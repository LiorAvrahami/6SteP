"""The courses stay apart, whatever the user takes over, renames, moves or makes: python dance/test_courses.py (nothing is written)

It starts from the user's first course as it is on disk and does the rest itself, so it says the same before and after they have taken drafts over."""
import copy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import courses, model

FIRST = courses.load()['default']


def main():
    on_disk, doc = model.load(), courses._read(model.COMPOSITIONS)
    own = lambda things: [copy.deepcopy(x) for x in things if courses.of(x) == FIRST and not x.get('taken_from')]
    base = {**on_disk, 'elements': own(on_disk['elements']), 'states': {**courses.positions(), **on_disk['states']}}
    comps = {**doc, 'compositions': own(doc['compositions']), 'sub_compositions': own(doc.get('sub_compositions', []))}
    keys = lambda sk, *marks: sorted(courses.key(e) for e in sk['elements'] if all(bool(e.get(m.strip('!'))) != m.startswith('!') for m in marks))
    first, first_comps, left, wrong = courses.build(FIRST, base, comps)
    assert first['elements'] == base['elements'] and first_comps == comps and not left and not wrong, 'the first course is what the user made for it, and nothing else'
    def same_first(d, m, what):
        sk, co, left, wrong = courses.build(FIRST, d, m)
        assert sk['states'] == first['states'], f'{what}: it has only the positions it dances: {list(sk["states"])}'
        assert not wrong and keys(sk, '!borrowed') == sorted(courses.key(e) for e in d['elements'] if courses.of(e) == FIRST) and co['compositions'] == comps['compositions'] and co['sub_compositions'] == comps['sub_compositions'], f'{what}: {wrong}'
    def take(d, x, e, course, **changes):
        d['elements'].append({**{k: v for k, v in copy.deepcopy(e).items() if k not in ('source', 'notes')}, 'course': course, 'taken_from': x, **changes}); return d['elements'][-1]
    fresh = lambda: (copy.deepcopy(base), copy.deepcopy(comps))

    for course in courses.ids():
        drafts, dances = courses.drafts_of(course)
        if not drafts: continue
        sk, co, left, wrong = courses.build(course, base, comps)
        assert not left and not wrong and len(co['compositions']) == len(dances) and keys(sk, 'draft') == sorted(courses.key(e) for _, e in drafts), f'{course}: every draft and every dance {left}'
        was = {c['name']: courses.danced(c, sk, co['sub_compositions'])[0] for c in co['compositions']}
        assert keys(sk, 'borrowed') == sorted({k for ks in was.values() for k in ks} - set(keys(sk, '!borrowed'))), f'{course} borrows exactly what it dances'
        # one figure taken over under another name: it stands in its draft's place, and the dances go on with it
        for x, e in drafts:
            d, m = fresh(); take(d, x, e, course, name='a name of my own')
            sk1, co1, left, wrong = courses.build(course, d, m); own_key = ('a name of my own', *courses.key(e)[1:])
            assert not left and not wrong and [c['name'] for c in co1['compositions']] == [c['name'] for c in co['compositions']], f'{x}: {left}'
            assert keys(sk1, '!borrowed', '!draft') == [own_key] and courses.key(e) not in keys(sk1), f'{x}: no draft beside the figure it became'
            for c in co1['compositions']: assert courses.danced(c, sk1, [])[0] == [own_key if k == courses.key(e) else k for k in was[c['name']]], f"{x}: {c['name']} is the same dance"
        # everything taken over
        d, m = fresh()
        for x, e in drafts: take(d, x, e, course)
        m['compositions'] += [{**c, 'course': course, 'taken_from': c['name']} for c in dances]
        sk, co, left, wrong = courses.build(course, d, m)
        assert not keys(sk, 'draft') and keys(sk, '!borrowed') == sorted(courses.key(e) for _, e in drafts) and not left and not wrong and not any(c.get('draft') for c in co['compositions']), f'{course}: {left} {wrong}'
        same_first(d, m, f'{course} taken over')
        # a figure of the same name, start, feet and ending that the user made in the first course: the draft stays, and its dances too
        d, m = fresh(); d['elements'].append({k: v for k, v in copy.deepcopy(drafts[-1][1]).items() if k not in ('source', 'notes')})
        sk, co, left, wrong = courses.build(course, d, m); assert courses.key(drafts[-1][1]) in keys(sk, 'draft') and not left, f'{course}: {left}'
        # a building block of the first course with a figure's name: the draft dances dance the figure
        d, m = fresh(); m['sub_compositions'].append({'name': drafts[0][1]['name'], 'start_state': 'side', 'repeat': 1, 'elements': ['rock step'], 'notes': ''})
        sk, co, left, wrong = courses.build(course, d, m); assert not left and len(co['compositions']) == len(dances), f'{course}: {left}'
        # a figure of this course, taken over, with the name of one of the first course's building blocks: the user's dance has the figure (the Charleston's "side to side")
        for x, e in drafts:
            if e['start_state'] != 'side' or courses.key(e)[2] != 'L': continue
            d, m = fresh(); take(d, x, e, course, name='rock triple triple'); m['compositions'].append({'name': 'mine', 'course': course, 'start_state': 'side', 'repeat': 1, 'elements': ['rock triple triple'], 'notes': ''})
            sk, co, left, wrong = courses.build(course, d, m); mine = next(c for c in co['compositions'] if c['name'] == 'mine')
            assert not wrong and not co['sub_compositions'] and courses.danced(mine, sk, co['sub_compositions'])[0] == [('rock triple triple', *courses.key(e)[1:])], f'{x}: {wrong}'
            same_first(d, m, f'{course} with a rock triple triple that is an element'); break
        # a composition of the user's own with a building block of the first course
        d, m = fresh(); m['compositions'].append({'name': 'mine', 'course': course, 'start_state': 'side', 'repeat': 2, 'elements': ['rock triple triple x2'], 'notes': ''})
        sk, co, left, wrong = courses.build(course, d, m); assert not wrong and [c['name'] for c in co['sub_compositions']] == ['rock triple triple'] and courses.danced(co['compositions'][0], sk, co['sub_compositions'])[0], f'{course}: {wrong}'
        same_first(d, m, f'{course} with a composition of the user\'s')
        # a building block of this course with the name of one of the first course's: each keeps its own
        d, m = fresh(); m['sub_compositions'].append({'name': 'rock triple triple', 'course': course, 'start_state': 'side', 'repeat': 1, 'elements': ['rock step'], 'notes': ''}); same_first(d, m, f'{course} with a rock triple triple of its own')
        # an element of the first course moved to this one: the first course's dances still have it
        for i, e in enumerate(base['elements']):
            d, m = fresh(); d['elements'][i]['course'] = course; same_first(d, m, f"{courses.key(e)} moved to {course}")
            sk, co, left, wrong = courses.build(course, d, m); assert not left and not wrong, f'{courses.key(e)} moved to {course}: {left} {wrong}'

    # the Elements list of a course that names its building blocks: a figure that the user renames stays in it, a building block stays out
    for c in courses.load()['courses']:
        if 'blocks' not in c: assert courses.picks(c, []) == c.get('elements'), 'the user\'s own list as it is'; continue
        drafts, _ = courses.drafts_of(c['id']); name = lambda q: q if isinstance(q, str) else q['name']; d, m = fresh()
        was = courses.picks(c, courses.build(c['id'], d, m)[0]['elements'])
        for x, e in drafts: take(d, x, e, c['id'], name='my ' + e['name'])
        now = courses.picks(c, courses.build(c['id'], d, m)[0]['elements'])
        assert was and [name(q) for q in now] == ['my ' + name(q) for q in was] and [q.get('only') for q in now if isinstance(q, dict)] == [q.get('only') for q in was if isinstance(q, dict)], f'{c["id"]}: {now}'

    # as it is on disk now
    for course in courses.ids():
        sk, co, left, wrong = courses.build(course)
        for x in left: print(f'  {course}, left out: {x}')
        assert not wrong, f'{course}: {wrong}'
        for c in co['compositions']: assert courses.danced(c, sk, co['sub_compositions'])[0] or not c.get('draft'), c['name']
    print('the courses stay apart')


if __name__ == '__main__': main()
