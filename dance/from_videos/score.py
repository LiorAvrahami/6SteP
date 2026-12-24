"""How far a draft is from footwork the user made by hand. For whoever runs the method, never for the agents that read the video.

    python score.py DRAFT.json --truth "follower underarm pass" --start side --end facing     # step by step against one element
    python score.py DRAFT.json --rank                                                          # which of the user's elements it is closest to

The steps that travel (more than 10 cm or 20 degrees from where the foot stood at the start) are scored apart, beside a guess in
which nobody moves: most steps of a pass are on the spot, and an average over all of them flatters a wrong reading.
Both are in the frame of the element's start (the leader's left foot at (0, 0)), so nothing is aligned or fitted.
"""
import argparse, json, math, os, statistics as st, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import model, positions


STATES = positions.states()


def nobody_moves(truth):
    """the guess a reading has to beat: the truth's counts and feet, every foot stepping where it stood at the start"""
    home = model.state_feet({'states': STATES}, truth['start_state'])
    return {'steps': [dict(s, **dict(zip(('x', 'y', 'heading'), home[f"{s['dancer']}.{s['foot']}"]))) for s in truth['steps']]}


def by_dancer(e):
    return {d: sorted((s for s in e['steps'] if s['dancer'] == d), key=lambda s: model.count_time(s['count'])) for d in 'LF'}


def base(e):
    return min(model.count_time(s['count'], 0.0) for s in e['steps'])


def compare(draft, truth):
    """per dancer: the steps in order against the truth's; a missing or extra step counts as missed"""
    A, B = by_dancer(draft), by_dancer(truth); ba, bb = base(draft), base(truth); rows, missed = [], 0
    for d in 'LF':
        key = lambda e, s, b: round(model.count_time(s['count'], 0.67) - b, 2)
        have = {key(draft, s, ba): s for s in A[d]}; want = {key(truth, s, bb): s for s in B[d]}
        missed += len(set(have) ^ set(want))
        for k in sorted(set(have) & set(want)):
            s, t = have[k], want[k]
            home = model.state_feet({'states': STATES}, truth['start_state'])[f"{d}.{t['foot']}"]
            travels = math.hypot(t['x'] - home[0], t['y'] - home[1]) > 10 or abs(model.norm_angle(t['heading'] - home[2])) > 20
            rows.append({'travels': travels, 'dancer': d, 'count': t['count'], 'foot_ok': s['foot'] == t['foot'], 'cm': math.hypot(s['x'] - t['x'], s['y'] - t['y']),
                         'deg': abs(model.norm_angle(s['heading'] - t['heading'])), 'draft': (s['x'], s['y'], s['heading']), 'truth': (t['x'], t['y'], t['heading'])})
    return rows, missed


def summary(rows, missed):
    if not rows: return {'steps': 0, 'missed_or_extra': missed}
    cm, deg = [r['cm'] for r in rows], [r['deg'] for r in rows]
    return {'steps': len(rows), 'missed_or_extra': missed, 'right_foot': sum(r['foot_ok'] for r in rows), 'median_cm': round(st.median(cm), 1), 'worst_cm': round(max(cm), 1),
            'within_15cm': sum(c <= 15 for c in cm), 'median_deg': round(st.median(deg), 1), 'within_30deg': sum(x <= 30 for x in deg)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('draft'); ap.add_argument('--truth'); ap.add_argument('--start'); ap.add_argument('--end')
    ap.add_argument('--rank', action='store_true'); ap.add_argument('--steps', action='store_true'); o = ap.parse_args()
    draft = json.load(open(o.draft, encoding='utf-8')); els = model.load()['elements']
    if o.rank:
        res = []
        for e in els:
            r, m = compare(draft, e)
            if r: res.append(((sum(min(x['cm'], 80) + 0.3 * x['deg'] for x in r) + 80 * m) / (len(r) + m), e, summary(r, m)))
        for c, e, s in sorted(res, key=lambda x: x[0])[:6]: print(f"{c:6.1f}  {e['name']} [{e['start_state']} -> {e['end_state']}]  {s}")
        return
    t = [e for e in els if e['name'].lower() == o.truth.lower() and (not o.start or e['start_state'] == o.start) and (not o.end or e['end_state'] == o.end)]
    if not t: sys.exit('no such element')
    r, m = compare(draft, t[0]); go = lambda rr: [x for x in rr if x['travels']]
    print('all steps       ', json.dumps(summary(r, m))); print('steps that travel', json.dumps(summary(go(r), m)))
    b, bm = compare(nobody_moves(t[0]), t[0]); print('  "nobody moves"  ', json.dumps(summary(go(b), bm)))
    if o.steps:
        for x in r: print(f"{x['dancer']} {x['count']:>3} foot {'ok ' if x['foot_ok'] else 'NO '} {x['cm']:5.1f} cm {x['deg']:5.0f} deg   draft {x['draft']}  user's {x['truth']}")


if __name__ == '__main__':
    main()
