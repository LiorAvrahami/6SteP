"""Where shoes run into each other on the way, also where two figures join: every figure of a course after every figure that can come before it.

    python dance/from_videos/joins.py charleston [part of a file name ...]      only the pairs whose second figure has one of these in its name

check_drafts.py looks at the counts, paths.py at one figure alone; but a foot starts from where the figure before left it, behind the other foot after half a
turn, or across it. Sixteen looks a beat. It says how deep a dancer's own shoes lie over each other (more than 1 cm) and where the partners' shoes come
nearer than 1.5 cm. A "via" on the step is the cure (READER.md has the ways round the standing foot). About 15 seconds for the Charleston."""
import glob, json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import courses, model, positions, render, shoe

LOOKS, OWN, OTHERS, SWING = 16, -1.0, 1.5, 0.67
FEET = [('L.L', 'L.R'), ('F.L', 'F.R'), ('L.L', 'F.L'), ('L.L', 'F.R'), ('L.R', 'F.L'), ('L.R', 'F.R')]


def deep(p, a, q, b):
    """how far one shoe lies over the other, in cm"""
    A, B = shoe.world(p, a, 5), shoe.world(q, b, 5); d = 0.0
    for P, Q in ((A, B), (B, A)):
        for piece in P:
            for pt in piece:
                for other in Q:
                    if shoe._inside(pt, other): d = max(d, min(shoe._seg(pt, other[i - 1], other[i]) for i in range(len(other))))
    return d


def fits(a, b):
    ends, begins = model.element_free_feet_end(a), model.free_start(b); return a['end_state'] == b['start_state'] and all(begins[d] in ends[d] for d in 'LF')


def clashes(job):
    """{two feet: (how near, or how deep as a minus, on which beat of b)} while b is danced after a (or alone: a None)"""
    states, na, nb, a, b = job; es = [a, b] if a else [b]; free = model.free_start(es[0]); worst = {}
    c = model.compose({'states': states, 'elements': es}, [e['name'] for e in es], es[0]['start_state'], SWING, leader_free=free['L'], follower_free=free['F'], ends=[e['end_state'] for e in es])
    if c['errors']: return na, nb, {('', ''): (-99, str(c['errors']))}
    T = render.build_tracks(c, SWING); t0 = c['elements'][-1]['start']
    for i in range(-LOOKS, int(b['beats'] * LOOKS)):      # from the beat before: the first foot is on its way already
        t = t0 + i / LOOKS; P = {f'{d}.{f}': T[d]['tracks'][f].placement_at(t) for d in 'LF' for f in 'LR'}
        for x, y in FEET:
            if abs(P[x][0] - P[y][0]) > 32 or abs(P[x][1] - P[y][1]) > 32: continue
            g = shoe.gap(P[x], x[2], P[y], y[2], 4)
            if g <= 0: g = -deep(P[x], x[2], P[y], y[2])
            if (x, y) not in worst or g < worst[x, y][0]: worst[x, y] = (g, t - t0 + 1)
    return na, nb, {k: v for k, v in worst.items() if v[0] < (OWN if k[0][0] == k[1][0] else OTHERS)}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in courses.ids(): sys.exit(__doc__)
    figures = {x[:-5]: e for x, e in courses.draft_files(course=sys.argv[1]).items()}; states = positions.states(); want = sys.argv[2:]; found = {}
    main_ = courses.load()['default']; figures.update({model.element_file(e)[:-5]: e for e in model.load()['elements'] if courses.of(e, main_) == sys.argv[1] and not model.element_problem(e)})
    jobs = [(states, na, nb, a, b) for nb, b in figures.items() if not want or any(w in nb for w in want) for na, a in [('nothing', None), *figures.items()] if a is None or fits(a, b)]
    with Pool() as pool: results = pool.map(clashes, jobs, chunksize=4)
    for na, nb, bad in results:
        for feet, (g, at) in bad.items(): found.setdefault((nb, feet), []).append((round(g, 1), na, at))
    who = lambda k: ('his ' if k[0] == 'L' else 'her ') + ('left' if k[2] == 'L' else 'right') if k else ''
    for (nb, (x, y)), v in sorted(found.items()):
        g, na, at = min(v); say = f'{-g:.1f} cm over each other' if g < 0 else f'{g:.1f} cm apart'
        print(f'{nb}: {who(x)} and {who(y)} foot {say} on beat {at if isinstance(at, str) else round(at, 1)}, after {na}' + (f' (and {len(v) - 1} more)' if len(v) > 1 else ''))
    print(f'{len(jobs)} pairs, {len({nb for nb, _ in found})} figures with a clash')


if __name__ == '__main__': main()
