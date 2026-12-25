"""The courses stay apart, whatever the user takes over: python dance/test_courses.py (nothing is written)"""
import copy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import courses, model


def main():
    data, doc = model.load(), courses._read(model.COMPOSITIONS); first = courses.load()['default']
    names = lambda sk, **w: sorted((e['name'], e['start_state'], e['end_state']) for e in sk['elements'] if all(bool(e.get(k)) == v for k, v in w.items()))
    mine = sorted((e['name'], e['start_state'], e['end_state']) for e in data['elements'] if courses.of(e) == first)
    sk, co, left = courses.build(first)
    assert names(sk) == mine and not left, 'the first course is the elements the user made for it, and nothing else'
    assert not any(e.get('draft') or e.get('borrowed') for e in sk['elements']) and not any(c.get('draft') for c in co['compositions'])

    for course in courses.ids():
        drafts, comps = courses.drafts_of(course)
        if not drafts: continue
        # everything taken over, as the editor writes it, the first figure under another name: every draft gives way to it
        d, m = copy.deepcopy(data), copy.deepcopy(doc)
        for x, e in drafts: d['elements'].append({**{k: v for k, v in e.items() if k not in ('source', 'notes')}, 'course': course, 'taken_from': x})
        new = next(e for e in d['elements'] if e.get('taken_from') == drafts[0][0]); old = new['name']; new['name'] = 'a name of my own'
        d['states'].update({k: v for k, v in courses._read(courses.HERE, 'from_videos', 'positions.json')['states'].items() if k not in d['states']})
        m['compositions'] += [{**c, 'course': course, 'taken_from': c['name']} for c in comps]
        sk, co, left = courses.build(course, d, m)
        assert names(sk, draft=True) == [] and len(names(sk, borrowed=False)) == len(drafts), f'{course}: no draft beside the figure it became'
        assert [e['name'] for e in sk['elements']][0] == 'a name of my own', f'{course}: in the place of its draft'
        sk1, co1, _ = courses.build(first, d, m)
        assert names(sk1) == mine and [c['name'] for c in co1['compositions']] == [c['name'] for c in doc['compositions'] if courses.of(c) == first], f'{course}: the first course is what it was'
        # only that figure taken over, under its new name: the draft dances that name it stay out, the other drafts stay
        d1 = copy.deepcopy(data); d1['elements'].append(copy.deepcopy(new)); d1['states'] = d['states']
        sk, co, left = courses.build(course, d1, doc)
        assert len(names(sk, draft=True)) == len(drafts) - 1 and len(names(sk, draft=False, borrowed=False)) == 1, course
        assert left and all(old in x for x in left) and len(co['compositions']) == len(comps) - len(left), f'{course}: {left}'
        # every dance of the course can be danced with what is in it
        sk, co, left = courses.build(course)
        for c in co['compositions']:
            r = model.compose(sk, model.composition_sequence(c, co['sub_compositions']), c['start_state'], courses.SWING, ends=model.composition_ends(c, co['sub_compositions'])); assert not r['errors'], (c['name'], r['errors'])
        used = {e['name'] for c in co['compositions'] for e in model.compose(sk, model.composition_sequence(c, co['sub_compositions']), c['start_state'], courses.SWING, ends=model.composition_ends(c, co['sub_compositions']))['elements']}
        assert {e['name'] for e in sk['elements'] if e.get('borrowed')} <= used, f'{course} borrows only what it dances'
    print('the courses stay apart')


if __name__ == '__main__': main()
