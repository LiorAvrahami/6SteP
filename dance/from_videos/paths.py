"""A free foot goes round the standing one, not through it.

    python dance/from_videos/paths.py DRAFTS            where a dancer's moving shoe would glide through the other one (DRAFTS: the drafts' folder, or one dance in it)
    python dance/from_videos/paths.py DRAFTS --mend     the same, and gives such a row one or two points to pass through ("via"): beside the standing foot on the
                                                        free foot's own side, or round its toe or its heel, whichever is the better way

From one place to the next a foot is drawn straight, or along the curve through its "via" points. A leg that swings from behind to a kick across the
other one passes beside the standing foot; drawn straight, it runs over it. The places where the feet land are never changed. (In the user's own
elements two of all the steps come nearer than NEAR, 5 and 6 cm.)
"""
import glob, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import beside, model, shoe

NEAR = 6.0             # cm between the middles of the two shoes
BESIDE = (20, 17, 14)  # how far beside the standing foot it goes by: as far as the feet stand apart, or a little less where the partner stands
BEYOND = 20            # how far in front of or behind its middle, when it goes round the toe or the heel
FREE = 12.0            # cm that the way round keeps from the partner's shoes, middle to middle


def passes(points, foot, n=40):
    """how near the way through these points comes to a foot between its two ends, or None when it does not pass it (an end is the nearest)"""
    d = [math.dist(model.curve_at(points, k / n), foot[:2]) for k in range(n + 1)]
    return min(d) if min(d) < min(d[0], d[-1]) - 3 else None


def cost(way, start, end, foot, other, partner):
    """what is wrong with a way: the centimetres on which the two shoes overlap, a detour, and coming near the partner's shoes"""
    n = 20; spots = [(*model.curve_at(way, k / n), start[2] + (end[2] - start[2]) * k / n) for k in range(n + 1)]
    length = sum(math.dist(p[:2], q[:2]) for p, q in zip(spots, spots[1:]))
    over = sum(math.dist(p[:2], other[:2]) < shoe.LENGTH and shoe.gap(p, foot, other, model.OTHER[foot], 2) <= 0 for p in spots) / n * length
    return over + 0.4 * (length - math.dist(way[0], way[-1])) + 2 * sum(max(0.0, FREE - (passes(way, f) or FREE)) for f in partner)


def through(e, states):
    """the rows of an element whose foot runs over the dancer's other one: (row, how near, the way round or None when the drawn way is the best)"""
    feet = {tuple(k.split('.')): tuple(v[:3]) for k, v in states[e['start_state']]['feet'].items()}; out = []
    for count in sorted({s['count'] for s in e['steps']}, key=model.count_time):
        rows = [s for s in e['steps'] if s['count'] == count]
        for s in rows:
            if sum(r['dancer'] == s['dancer'] for r in rows) > 1: continue      # a jump: both feet are on their way
            start, end, other = feet[s['dancer'], s['foot']], (s['x'], s['y'], s['heading']), feet[s['dancer'], model.OTHER[s['foot']]]
            drawn = [start[:2]] + [tuple(v) for v in s.get('via') or []] + [end[:2]]
            near = passes(drawn, other) if math.dist(start[:2], end[:2]) >= 5 else None
            if near is None or near >= NEAR: continue
            h = math.radians(other[2]); side = -1 if s['foot'] == 'L' else 1; partner = [f for k, f in feet.items() if k[0] != s['dancer']]
            by = lambda right, ahead: (round(other[0] + right * math.cos(h) + ahead * math.sin(h)), round(other[1] - right * math.sin(h) + ahead * math.cos(h)))
            beside_it = [by(side * far, 0) for far in BESIDE]; beyond = [by(side * u, v) for u in (0, 8) for v in (BEYOND, -BEYOND)]
            ways = [[p] for p in beside_it + beyond] + [w for p in beside_it for q in beyond for w in ([p, q], [q, p])]
            price = lambda via: cost([start[:2], *via, end[:2]], start, end, s['foot'], other, partner)
            best = min(ways, key=price); out.append((s, near, [list(v) for v in best] if price(best) < price(drawn[1:-1]) - 1 else None))
        for s in rows: feet[s['dancer'], s['foot']] = (s['x'], s['y'], s['heading'])
    return out


def main():
    top = os.path.abspath([a for a in sys.argv[1:] if a != '--mend'][0]); mend = '--mend' in sys.argv; n = 0
    files = sorted(glob.glob(os.path.join(top, '*', '*__*.json')) or glob.glob(os.path.join(top, '*__*.json')))
    if not files: sys.exit(f'no drafts in {top}')
    states = beside.load_data(os.path.dirname(files[0]))['states']
    for f in files:
        e = json.load(open(f, encoding='utf-8')); found = through(e, states); n += sum(via is not None for _s, _near, via in found)
        for s, near, via in found:
            who = 'his' if s['dancer'] == 'L' else 'her'; foot = {'L': 'left', 'R': 'right'}[s['foot']]
            print(f"{os.path.basename(f)[:-5]}: {who} {foot} foot runs over the other one on its way to {s['count']} ({near:.0f} cm)" + (f"; round it: {via}" if via else '; there is no better way'))
            if mend and via: s['via'] = via
        if mend and any(via for _s, _near, via in found): json.dump(e, open(f, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(f"{len(files)} drafts, {n} such ways" + (', mended' if mend and n else ''))


if __name__ == '__main__': main()
