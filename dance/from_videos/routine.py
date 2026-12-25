"""The running order of a dance: which figure is danced when. From a short list written by hand to the routine.json that beside.py,
figures.py and the editor's "from videos" page read.

    python dance/from_videos/routine.py EVENT ORDER.json --out DRAFTS/<dance>/routine.json

EVENT/watched.json holds the seconds of every count of every dance ("dances": [{"id": "d1", "beats": 6, "count_times": {"start": 13.6, "1": 14.0, ...}}, ...]).
ORDER.json names the figures, in the order in which they are danced; a new passage begins where they stopped or started again from another position:

    {"title": "Week 6 Lindy: ...", "course": "lindy2", "view": "A", "passages": [{"start_state": "side", "free": "L", "figures": [
        {"from": "d1", "name": "send out", "end": "facing", "faces": 90},
        {"from": "d2", "name": "triple step", "times": 6, "end": "facing", "faces": 90},          twelve counts: six triple steps
        {"from": "d6:1-10 d7:1-4", "name": "squat and jump", "end": "facing", "faces": 180},      fourteen counts out of two dances
        {"from": "d7:5-16", "name": "back to back, from a stand", "end": "facing", "faces": 180}]}]}

free: which feet are free at the start: "L" (his left, her right), "R", or both the same: "LL", "RR". end: the position the figure ends in.
faces: where he looks in the picture when it starts: 0 away from the camera, 90 to the right, 180 to the camera, 270 to the left.
beats: only when the figure lasts longer than the counts that were seen (a hold at its end).

It says what does not fit together (a figure that does not exist, a wrong foot, another length), and writes the whole dance as a
composition too, the endings pinned only where the composer would choose another one."""
import argparse, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import model, beside
NOTE = 'The dance the teachers show at the end of the class, as it was read from the video.'


beat = lambda count: int(count.rstrip('&'))   # '11&' -> 11

def seconds(watched, said):
    """the counts of 'd1' or 'd6:1-10 d7:1-4', numbered through from 1: ({count: second}, how many counts, the dances' names)"""
    out, n, ids = {}, 0, []
    for part in said.split():
        i, _, span = part.partition(':'); w = next((d for d in watched['dances'] if d['id'] == i), None)
        if w is None: sys.exit(f'{part}: no dance {i} in watched.json')
        a, b = (int(x) for x in span.split('-')) if span else (1, int(w['beats'])); ids.append(i)
        for c, t in w['count_times'].items():
            m = re.fullmatch(r'(\d+)(&?)', c)
            if m and a <= int(m[1]) <= b: out[f'{int(m[1]) - a + 1 + n}{m[2]}'] = t
        n += b - a + 1
    return out, n, ids


def compose(data, p, ends=None):
    fs = p['figures']; ends = ends or [f['end'] for f in fs]
    return model.compose(data, [f['name'] for f in fs], p['start_state'], beside.SWING, leader_free=p['free'][0], follower_free=p['free'][1:] or None, ends=ends)


def composition(data, p, name):
    """the passage as an entry list for compositions.json; an ending is pinned only where the composer would choose another one"""
    look = lambda c: [(e['start_state'], e['end_state'], e['beats'], e['free']) for e in c['elements']]
    want = look(compose(data, p)); pins = [f['end'] for f in p['figures']]
    for k in range(len(pins)):
        t = list(pins); t[k] = None; c = compose(data, p, t)
        if not c['errors'] and look(c) == want: pins = t
    rows = []
    for f, e in zip(p['figures'], pins):
        if rows and rows[-1][0] == (f['name'], e): rows[-1][1] += 1
        else: rows.append([(f['name'], e), 1])
    return {'name': name, 'start_state': p['start_state'], 'repeat': 1, 'elements': [model.make_entry(n, t, e) for (n, e), t in rows], 'notes': NOTE}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('event'); ap.add_argument('order'); ap.add_argument('--out', required=True); o = ap.parse_args()
    watched = json.load(open(os.path.join(o.event, 'watched.json'), encoding='utf-8')); order = json.load(open(o.order, encoding='utf-8')); passages = []
    for p in order['passages']:
        figures = []
        for f in p['figures']:
            t, n, ids = seconds(watched, f['from']); times = f.get('times', 1)
            if n % times: sys.exit(f"{f['from']}: {n} counts cannot be {times} x {f['name']}")
            for k in range(times):
                a = n // times; mine = {f"{beat(c) - k * a}{'&' * c.endswith('&')}": s for c, s in t.items() if k * a < beat(c) <= (k + 1) * a}
                figures.append({'name': f['name'], 'end': f['end'], 'beats': f.get('beats', a), 'faces': f.get('faces'), 'from': '+'.join(ids), 'times': mine})
        passages.append({'start_state': p['start_state'], 'free': p['free'], 'figures': figures})
    os.makedirs(os.path.dirname(os.path.abspath(o.out)), exist_ok=True)
    if not os.path.exists(o.out): json.dump({'course': order.get('course')}, open(o.out, 'w'))       # the drafts beside it count as this dance's, and it finds its own course's figures
    data = beside.load_data(os.path.dirname(os.path.abspath(o.out))); comps, bad = [], 0
    for n, p in enumerate(passages, 1):
        c = compose(data, p)
        for x in c['errors']: print(f'passage {n}: {x}'); bad += 1
        if c['errors']: continue
        for f, e in zip(p['figures'], c['elements']):
            if f['beats'] != e['beats']: print(f"passage {n}: {f['name']} ({f['from']}) is danced in {f['beats']} beats and drawn in {e['beats']}"); bad += 1
        q = composition(data, p, order['title'] + (f' ({len(comps) + 1})' if comps else ''))
        if len(p['figures']) > 1 and not any(x['elements'] == q['elements'] and x['start_state'] == q['start_state'] for x in comps): comps.append(q)
    json.dump({'title': order['title'], **({'course': order['course']} if order.get('course') else {}), 'view': order.get('view', 'A'), 'passages': passages, 'compositions': comps}, open(o.out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(o.out, f"{sum(len(p['figures']) for p in passages)} figures in {len(passages)} passage(s),", 'everything fits together' if not bad else f'{bad} faults'); sys.exit(1 if bad else 0)


if __name__ == '__main__': main()
