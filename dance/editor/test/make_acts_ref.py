"""Writes acts_ref.json: two made-up elements with touches and kicks (no dance of the user's) and what the Python model and
render.py make of them, beat by beat. The editor's test (test_editor.js) and the app's (EngineTest.kt) compare themselves
with it, so that the three move the feet alike. Run it again only when the timing rules change: python dance/editor/test/make_acts_ref.py"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..'))
import model, render, check

SWING = 0.67

def element(name, rows):
    """rows: count, his foot, x, y, kind; she does the same mirrored, on her other foot (both side by side)"""
    steps = []
    for c, f, x, y, kind in rows:
        for who, foot, px in (('L', f, x), ('F', 'R' if f == 'L' else 'L', 54 - x)):
            s = {'count': c, 'dancer': who, 'foot': foot, 'x': px, 'y': y, 'heading': 0}
            if kind: s['kind'] = kind
            steps.append(s)
    e = {'name': name, 'start_state': 'side', 'end_state': 'side', 'beats': 0, 'leader_free_start': 'L', 'hands': [], 'steps': steps, 'winding': True}
    e['beats'] = int(max(model.count_time(s['count'], 1.0) for s in steps) - model.element_base_count(e) + 1)
    return e

ELEMENTS = [
    # rock step, kick, step, then three kicks of the same foot (the second to the back, the third twice in one place), step
    element('test kicks', [('1', 'L', 0, -30, None), ('2', 'R', 20, 0, None), ('3', 'L', 4, 40, 'kick'), ('4', 'L', 0, 0, None),
                           ('5', 'R', 18, 42, 'kick'), ('6', 'R', 20, -25, 'kick'), ('7', 'R', 18, 42, 'kick'), ('7&', 'R', 18, 42, 'kick'), ('8', 'R', 20, 0, None)]),
    # step, touch in front, step, touch and step on the same spot, touch, and it ends on a touch: her next partner is another element
    element('test touches', [('1', 'L', 0, 15, None), ('2', 'R', 18, 45, 'touch'), ('3', 'R', 20, -5, None), ('4', 'L', 0, 5, 'touch'),
                             ('5', 'L', 0, 5, None), ('6', 'R', 16, -28, 'touch'), ('7', 'R', 20, 5, None), ('8', 'L', 5, -30, 'touch')]),
]

def main():
    states = model.load()['states']; data = {'states': states, 'elements': ELEMENTS}
    for e in ELEMENTS:
        errs, _ = check.check_element(e, states, [])
        assert not errs, (e['name'], errs)
    seqs = [['test kicks', 'test kicks'], ['test touches', 'test kicks', 'test touches', 'test touches']]
    out = {'swing': SWING, 'states': states, 'elements': ELEMENTS, 'sequences': []}
    r = lambda v: round(v, 6) + 0.0
    for seq in seqs:
        c = model.compose(data, seq, 'side', swing=SWING); assert not c['errors'], c['errors']
        T = render.build_tracks(c, SWING); frames = []
        for k in range(int((c['length'] + 1.5) * 8)):
            t = -1 + k / 8 + 0.01; f = {'b': r(t)}
            for d in 'LF':
                w = render.weights_at(T[d], t)
                for foot in 'LR':
                    tr = T[d]['tracks'][foot]; a = tr.act_at(t)
                    f[f'{d}.{foot}'] = [r(v) for v in tr.placement_at(t)] + [r(w[foot]), a['act'] or '', r(a.get('lift') or 0), r(a.get('touch') or 0), -1 if a.get('ring') is None else r(a['ring'])]
            frames.append(f)
        out['sequences'].append({'elements': seq, 'length': c['length'], 'end_free': c['end_free'], 'steps': [[r(s['t']), s['count'], s['dancer'], s['foot'], r(s['x']), r(s['y']), r(s['heading']), s['kind'] or ''] for s in c['steps']],
                                 'composed': {k: c[k] for k in ('steps', 'elements', 'start', 'start_hands', 'end_state', 'length')}, 'frames': frames})
    with open(os.path.join(HERE, 'acts_ref.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False); f.write('\n')
    print('acts_ref.json:', [(' + '.join(s['elements']), len(s['steps']), 'steps', len(s['frames']), 'moments') for s in out['sequences']])

if __name__ == '__main__':
    main()
