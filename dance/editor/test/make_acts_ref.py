"""Writes acts_ref.json: made-up elements (no dance of the user's) with what the Charleston needs, touches and kicks, both dancers on
the same foot, landings and stands on both feet and beats on which nothing moves, and what the Python model and render.py make of them,
beat by beat. The editor's test (test_editor.js) and the app's (EngineTest.kt) compare themselves with it, so that the three move the
feet alike. Run it again only when the timing rules change: python dance/editor/test/make_acts_ref.py"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..'))
import model, render, check

SWING = 0.67

def element(name, rows, free='L', same=False, beats=None):
    """rows: count, his foot, x, y, kind; she does the same (both side by side) mirrored, on her other foot, or with same on the same
    foot. beats: more than the counts take, when it ends on a hold"""
    steps = []
    for c, f, x, y, kind in rows:
        for who, foot, px in (('L', f, x), ('F', f, 34 + x) if same else ('F', model.OTHER[f], 54 - x)):
            s = {'count': c, 'dancer': who, 'foot': foot, 'x': px, 'y': y, 'heading': 0}
            if kind: s['kind'] = kind
            steps.append(s)
    e = {'name': name, 'start_state': 'side', 'end_state': 'side', 'beats': 0, 'leader_free_start': free, 'hands': [], 'steps': steps, 'winding': True}
    if same: e['follower_free_start'] = free
    e['beats'] = beats or int(max(model.count_time(s['count'], 1.0) for s in steps) - model.element_base_count(e) + 1)
    return e

ELEMENTS = [
    # rock step, kick, step, then three kicks of the same foot (the second to the back, the third twice in one place), step
    element('test kicks', [('1', 'L', 0, -30, None), ('2', 'R', 20, 0, None), ('3', 'L', 4, 40, 'kick'), ('4', 'L', 0, 0, None),
                           ('5', 'R', 18, 42, 'kick'), ('6', 'R', 20, -25, 'kick'), ('7', 'R', 18, 42, 'kick'), ('7&', 'R', 18, 42, 'kick'), ('8', 'R', 20, 0, None)]),
    # step, touch in front, step, touch and step on the same spot, touch, and it ends on a touch: her next partner is another element
    element('test touches', [('1', 'L', 0, 15, None), ('2', 'R', 18, 45, 'touch'), ('3', 'R', 20, -5, None), ('4', 'L', 0, 5, 'touch'),
                             ('5', 'L', 0, 5, None), ('6', 'R', 16, -28, 'touch'), ('7', 'R', 20, 5, None), ('8', 'L', 5, -30, 'touch')]),
    # both on the right foot: step back, in place, kick, step; then the left one touches, kicks out of the touch and steps; nothing on 8
    element('test same foot', [('1', 'R', 20, -30, None), ('2', 'L', 0, 0, None), ('3', 'R', 14, 40, 'kick'), ('4', 'R', 20, 0, None),
                               ('5', 'L', 0, -30, 'touch'), ('6', 'L', -2, 38, 'kick'), ('7', 'L', 0, 5, None)], free='R', same=True, beats=8),
    # a jump, feet apart, and nothing for three beats; a kick out of the stand, step, a jump on the spot on the next "and"; and a jump back
    # into the start position at the end, after which either foot may go
    element('test jumps', [('1', 'L', -16, 10, None), ('1', 'R', 14, 10, None), ('5', 'L', -8, 45, 'kick'), ('6', 'L', -8, 8, None),
                           ('6&', 'L', -8, 8, None), ('6&', 'R', 14, 10, None), ('7', 'R', 14, 30, 'touch'), ('8', 'L', 0, 0, None), ('8', 'R', 20, 0, None)]),
    # a mess around: onto both feet, a hold, the other foot moves and the weight is on both again, a touch out of the stand, a step onto
    # both where it touched, and on
    element('test both feet', [('1', 'L', -8, 5, 'both'), ('4', 'R', 18, -8, 'both'), ('5', 'L', 0, -30, 'touch'), ('6', 'L', 0, -30, 'both'), ('7', 'R', 20, 0, None), ('8', 'L', -6, -28, 'touch')]),
    # a foot goes out and half of the weight with it, then it taps behind: the other one, which never moved, carries again
    element('test mess around', [('1', 'L', -4, 6, 'both'), ('7', 'L', 0, -28, 'touch')], beats=8),
    # he steps, she only taps (hers are made of his below)
    element('test only taps', [('1', 'L', -3, 6, None), ('2', 'R', 20, 0, None), ('3', 'L', 0, 0, None), ('4', 'R', 20, 0, None)]),
    # the same foot after a change: she takes one step more than he does
    element('test her change', [('1', 'L', 0, -20, None), ('2', 'R', 20, 0, None), ('3', 'L', 0, 0, None)]),
]
del ELEMENTS[-1]['steps'][-1]   # her last step: he ends with his right foot free, she with her right too
for s in ELEMENTS[-2]['steps']:   # her right foot in front, to the side, behind and in front, a kick among them; the left one stands
    if s['dancer'] == 'F': s.update(foot='R', kind='kick' if s['count'] == '3' else 'touch', x={'1': 48, '2': 74, '3': 54, '4': 48}[s['count']], y={'1': 28, '2': 4, '3': -32, '4': 28}[s['count']])

def main():
    states = model.load()['states']; data = {'states': states, 'elements': ELEMENTS}
    for e in ELEMENTS:
        errs, notes = check.check_element(e, states, [])
        assert not errs, (e['name'], errs)
        print(e['name'], notes)
    seqs = [['test kicks', 'test kicks'], ['test touches', 'test kicks', 'test touches', 'test touches'], ['test same foot', 'test same foot'],
            ['test her change', 'test same foot'], ['test jumps', 'test kicks', 'test jumps', 'test same foot', 'test jumps'],
            ['test both feet', 'test jumps', 'test both feet', 'test kicks', 'test both feet'],
            ['test mess around', 'test only taps', 'test mess around', 'test jumps', 'test only taps']]
    out = {'swing': SWING, 'states': states, 'elements': ELEMENTS, 'sequences': []}
    r = lambda v: round(v, 6) + 0.0
    r4 = lambda v: round(v, 4) + 0.0   # the moments: compared to 1/10000
    for seq in seqs:
        c = model.compose(data, seq, 'side', swing=SWING); assert not c['errors'], c['errors']
        T = render.build_tracks(c, SWING); frames = []
        for k in range(int((c['length'] + 1.5) * 8)):
            t = -1 + k / 8 + 0.01; f = {'b': r(t)}
            for d in 'LF':
                w = render.weights_at(T[d], t)
                for foot in 'LR':
                    tr = T[d]['tracks'][foot]; a = tr.act_at(t)
                    f[f'{d}.{foot}'] = [r4(v) for v in tr.placement_at(t)] + [r4(w[foot]), a['act'] or '', r4(a.get('lift') or 0), r4(a.get('touch') or 0), -1 if a.get('ring') is None else r4(a['ring']), r4(a.get('line') or 0)]
            frames.append(f)
        out['sequences'].append({'elements': seq, 'length': c['length'], **{k: c[k] for k in ('start_free', 'start_free_f', 'end_free', 'end_free_f', 'closes')}, 'steps': [[r(s['t']), s['count'], s['dancer'], s['foot'], r(s['x']), r(s['y']), r(s['heading']), s['kind'] or ''] for s in c['steps']],
                                 'composed': {k: c[k] for k in ('steps', 'elements', 'start', 'start_hands', 'end_state', 'length')}, 'frames': frames})
    with open(os.path.join(HERE, 'acts_ref.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False); f.write('\n')
    print('acts_ref.json:', [(' + '.join(s['elements']), len(s['steps']), 'steps', len(s['frames']), 'moments') for s in out['sequences']])

if __name__ == '__main__':
    main()
