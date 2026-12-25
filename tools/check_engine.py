"""Check the shared Kotlin dance engine against the Python model (dance/model.py), on the data the app ships.

It writes what the Python model makes of every composition, building block and element of every course (the steps, their times and
places) to shared/build/engine_fixture.json, then runs the engine's own tests (gradle :shared:jvmTest) with that file:
EngineTest compares, step by step. Without the file the same tests still check that everything shipped can be danced.

Run: python tools/check_engine.py            (needs Gradle and a JDK; no Android SDK)
     python tools/check_engine.py --fixture  (only write the file)
"""
import json
import os
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'dance'))
import courses  # noqa: E402
import model  # noqa: E402

SWING = 0.67


def composed(r):
    return {
        'errors': r['errors'], 'length': r['length'], 'end_state': r['end_state'], 'closes': r['closes'],
        **{k: r[k] for k in ('start_free', 'start_free_f', 'end_free', 'end_free_f')},
        'elements': [{'name': e['name'], 'start': e['start'], 'beats': e['beats'], 'start_state': e['start_state'], 'end_state': e['end_state']} for e in r['elements']],
        'steps': [{'t': s['t'], 'count': s['count'], 'dancer': s['dancer'], 'foot': s['foot'], 'x': s['x'], 'y': s['y'], 'heading': s['heading'],
                   'element': s['element'], 'via': s.get('via') or [], 'kind': s.get('kind') or ''} for s in r['steps']],
    }


def of_course(course):
    data, doc, _left, _wrong = courses.build(course)
    comps, subs = doc['compositions'], doc['sub_compositions']
    out = {'id': course, 'compositions': [], 'blocks': [], 'elements': []}
    for c in comps:
        r = model.compose(data, model.composition_sequence(c, subs), c['start_state'], swing=SWING, ends=model.composition_ends(c, subs))
        out['compositions'].append({'name': c['name'], 'composed': composed(r)})
    for c in subs:
        r = model.compose(data, model.composition_sequence(c, subs), c['start_state'], swing=SWING, ends=model.composition_ends(c, subs))
        out['blocks'].append({'name': c['name'], 'composed': composed(r)})
    for e in data['elements']:
        if model.element_problem(e):
            continue
        free = model.free_start(e)
        r = model.compose(data, [e['name']], e['start_state'], swing=SWING, leader_free=free['L'], follower_free=free['F'], ends=[e['end_state']])
        out['elements'].append({'name': e['name'], 'start_state': e['start_state'], 'free': model.feet_key(free), 'end_state': e['end_state'], 'composed': composed(r)})
    return out


def main():
    out = {'swing': SWING, 'courses': [of_course(c) for c in courses.ids()]}
    path = os.path.join(ROOT, 'shared', 'build', 'engine_fixture.json')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(out, f)
    for c in out['courses']:
        print('the Python model, %s: %d compositions, %d building blocks, %d elements' % (c['id'], len(c['compositions']), len(c['blocks']), len(c['elements'])))
    print('->', os.path.relpath(path, ROOT))
    if '--fixture' in sys.argv:
        return
    env = dict(os.environ, SIXSTEP_SKIP_ANDROID='1', SIXSTEP_FIXTURE=path)
    sys.exit(subprocess.call(['gradle', '--no-daemon', '-q', ':shared:jvmTest', '--rerun-tasks'], cwd=ROOT, env=env))


if __name__ == '__main__':
    main()
