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
def turning(name, start, end, rows):
    """rows: count, his foot, x, y, heading, kind; she does the same mirrored between the two"""
    m = 54 if start == 'side' else -14; steps = []
    for c, f, x, y, h, kind in rows:
        for who, foot, px, ph in (('L', f, x, h), ('F', model.OTHER[f], m - x, -h)):
            steps.append({'count': c, 'dancer': who, 'foot': foot, 'x': px, 'y': y, 'heading': ph, **({'kind': kind} if kind else {})})
    return {'name': name, 'start_state': start, 'end_state': end, 'beats': 4, 'leader_free_start': 'L', 'hands': [], 'steps': steps, 'winding': True}
# half a turn on the spot, heel to heel, away from each other and back: the free foot is left behind, pointing the other way
TURNS = [turning('test turn out', 'side', 'reversed_side', [('1', 'L', 0, 40, 0, 'kick'), ('2', 'L', 0, 22, 0, None), ('3', 'R', 0, 57, -25, 'kick'), ('4', 'R', 0, -4, 180, None)]),
         turning('test turn in', 'reversed_side', 'side', [('1', 'L', 20, 35, 25, 'kick'), ('2', 'L', 20, -26, -180, None), ('3', 'R', 0, -66, -180, 'kick'), ('4', 'R', 0, -26, -180, None)])]
del ELEMENTS[-1]['steps'][-1]   # her last step: he ends with his right foot free, she with her right too
for s in ELEMENTS[-2]['steps']:   # her right foot in front, to the side, behind and in front, a kick among them; the left one stands
    if s['dancer'] == 'F': s.update(foot='R', kind='kick' if s['count'] == '3' else 'touch', x={'1': 48, '2': 74, '3': 54, '4': 48}[s['count']], y={'1': 28, '2': 4, '3': -32, '4': 28}[s['count']])

# right side to right side, facing opposite ways, both on the same foot, the one with the weight turned 30 degrees towards the partner: three kicks,
# half a turn on the spot, three kicks, and back, the free leg already swinging again
HAND = {'desc': 'made up', 'feet': {'L.L': [0, 0, 30], 'L.R': [20, 0, 0], 'F.L': [54, -26, 210], 'F.R': [34, -26, 180]}, 'leader_free': 'R', 'hands': []}
HANDS = [('1', 'R', 20, -32, 0, 'kick'), ('2', 'R', 20, 40, 0, 'kick'), ('3', 'R', 20, -32, 0, 'kick'), ('4', 'R', 0, -26, 150, None),
         ('5', 'L', 20, 6, 180, 'kick'), ('6', 'L', 20, -66, 180, 'kick'), ('7', 'L', 20, 6, 180, 'kick'), ('8', 'L', 0, 0, 30, None), ('8&', 'R', 20, -32, 0, 'kick')]
TURNS += [{'name': 'test hand to hand', 'start_state': 'test_hand_to_hand', 'end_state': 'test_hand_to_hand', 'beats': 8, 'leader_free_start': 'R', 'follower_free_start': 'R', 'hands': [], 'winding': True,
           'steps': [{'count': c, 'dancer': who, 'foot': f, 'x': px, 'y': py, 'heading': ph, **({'kind': kind} if kind else {})} for c, f, x, y, h, kind in HANDS for who, px, py, ph in (('L', x, y, h), ('F', 54 - x, -26 - y, h + 180))]}]
# the same without a swing before or after the kick: the foot turns on its way, early into the kick and late out of it (render.turned)
WAYS = [('1', 'R', 20, 40, 0, 'kick', [[17, -8]]), ('2', 'R', 0, -26, 150, None, [[18, -2], [10, -22]]), ('3', 'L', 20, -66, 180, 'kick', [[22, -9], [21, -38]]), ('4', 'L', 0, 0, 30, None, None)]
TURNS += [{'name': 'test hand kick and turn', 'start_state': 'test_hand_to_hand', 'end_state': 'test_hand_to_hand', 'beats': 4, 'leader_free_start': 'R', 'follower_free_start': 'R', 'hands': [], 'winding': True,
           'steps': [{'count': c, 'dancer': who, 'foot': f, 'x': cx + m * x, 'y': cy + m * y, 'heading': ph + h, **({'kind': kind} if kind else {}), **({'via': [[cx + m * a, cy + m * b] for a, b in via]} if via else {})}
                     for c, f, x, y, h, kind, via in WAYS for who, m, cx, cy, ph in (('L', 1, 0, 0, 0), ('F', -1, 54, -26, 180))]}]
# he rests with a foot ahead, she with one across the other: loose feet, so the next figure begins as if both stood beside. And both say how the free
# foot gets out of there ("leave"): only the next figure's first move goes that way, not this one's own first move from the start position
ELEMENTS += [element('test loose', [('1', 'L', 0, -20, 'touch'), ('2', 'L', 0, 14, None), ('3', 'R', 20, 0, None)])]
for s in ELEMENTS[-1]['steps']:
    if s['count'] == '2': s['note'] = 'loose'
    if s['count'] == '2' and s['dancer'] == 'F': s.update(x=26, y=27, heading=90)
ELEMENTS[-1]['leave'] = {'L': [[-6, 4]], 'F': [[50, 24], [58, 6]]}
ELEMENTS += TURNS

def main():
    states = {**model.load()['states'], 'test_hand_to_hand': HAND}; data = {'states': states, 'elements': ELEMENTS}
    for e in ELEMENTS:
        errs, notes = check.check_element(e, states, [])
        assert not errs, (e['name'], errs)
        print(e['name'], notes)
    seqs = [['test kicks', 'test kicks'], ['test touches', 'test kicks', 'test touches', 'test touches'], ['test same foot', 'test same foot'],
            ['test her change', 'test same foot'], ['test jumps', 'test kicks', 'test jumps', 'test same foot', 'test jumps'],
            ['test both feet', 'test jumps', 'test both feet', 'test kicks', 'test both feet'],
            ['test mess around', 'test only taps', 'test mess around', 'test jumps', 'test only taps'],
            ['test turn out', 'test turn in', 'test turn out', 'test turn in', 'test kicks'], ['test hand to hand'] * 3, ['test hand kick and turn', 'test hand to hand', 'test hand kick and turn', 'test hand kick and turn'],
            ['test loose', 'test loose', 'test kicks', 'test loose', 'test touches']]
    out = {'swing': SWING, 'states': states, 'elements': ELEMENTS, 'sequences': []}
    r = lambda v: round(v, 6) + 0.0
    r4 = lambda v: round(v, 4) + 0.0   # the moments: compared to 1/10000
    for seq in seqs:
        begin = 'test_hand_to_hand' if 'hand' in seq[0] else 'side'
        c = model.compose(data, seq, begin, swing=SWING); assert not c['errors'], c['errors']
        if 'turn' in seq[0] or 'hand' in seq[0]:   # half turns on the spot leave the couple where it is, and no foot goes round the wrong way
            last = {}
            for s in c['steps']:
                k = s['dancer'] + s['foot']
                if not s['kind'] or 'kicks' in c['elements'][s['element']]['name']: assert min(abs(model.norm_angle(s['heading'] - q)) for q in ((30, 150, 210, 330) if 'hand' in seq[0] and not s['kind'] else (0, 180))) < 1e-6, s
                assert abs(s['heading'] - last.get(k, s['heading'])) <= 205, (s, last.get(k)); last[k] = s['heading']
        T = render.build_tracks(c, SWING); frames = []
        for k in range(int((c['length'] + 1.5) * 8)):
            t = -1 + k / 8 + 0.01; f = {'b': r(t)}
            for d in 'LF':
                w = render.weights_at(T[d], t)
                for foot in 'LR':
                    tr = T[d]['tracks'][foot]; a = tr.act_at(t)
                    f[f'{d}.{foot}'] = [r4(v) for v in tr.placement_at(t)] + [r4(w[foot]), a['act'] or '', r4(a.get('lift') or 0), r4(a.get('touch') or 0), -1 if a.get('ring') is None else r4(a['ring']), r4(a.get('line') or 0)]
            frames.append(f)
        out['sequences'].append({'elements': seq, 'start_state': begin, 'length': c['length'], **{k: c[k] for k in ('start_free', 'start_free_f', 'end_free', 'end_free_f', 'closes')}, 'steps': [[r(s['t']), s['count'], s['dancer'], s['foot'], r(s['x']), r(s['y']), r(s['heading']), s['kind'] or ''] for s in c['steps']],
                                 'composed': {k: c[k] for k in ('steps', 'elements', 'start', 'start_hands', 'end_state', 'length')}, 'frames': frames})
    with open(os.path.join(HERE, 'acts_ref.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False); f.write('\n')
    print('acts_ref.json:', [(' + '.join(s['elements']), len(s['steps']), 'steps', len(s['frames']), 'moments') for s in out['sequences']])

if __name__ == '__main__':
    main()
