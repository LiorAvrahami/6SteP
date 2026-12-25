"""How long is a beat in this dance, and do the counts fit it? Run it before anything is drawn, and again on what was drawn.

    python dance/from_videos/beat.py EVENT            EVENT/watched.json (or watch/watched.json): the counts that a watcher gave
    python dance/from_videos/beat.py DRAFTS/<dance>   its routine.json: what was drawn (check_drafts.py runs this for every dance)

The user's rule (2026-12-25): the numbers are beats, and on a beat the dancers do one thing: a step, a touch or a kick. Something half way
between two beats gets an "&" (3 3& 4); in the Charleston that is mostly only a leg that swings back on its way to the next kick, and the quick
second half of a rock step (1 1& 2). The beats that a program finds in fast music run twice as fast as that. All four dances of the twenties and
the hand to hand Charleston were first counted that way: a touch on 1, a step on 3, a kick on 5, and a figure of 6 beats was called 12 and cut in two.

FAULT: something happens on every second count only, so the counts are half beats (or: most steps fall on an "&", so they are double).
ASK: faster or slower than any dance the user has counted (0.40 to 0.75 s a beat). Ask them; their answer goes into the dance's file, "beat": "the user: ...". No other
reason counts: week 5 of the Charleston stood here for a day with a good reason of the agent's own (0.33 s, "the music is as fast as in weeks 1 to 4"), and was wrong. All dances of a
course have about the same beat (check_drafts.py: a FAULT when one is a third faster or slower than the others)."""
import json, math, os, statistics, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import model

FAST, SLOW = 0.40, 0.75      # seconds a beat in the classes that the user has counted: 0.41 to 0.73
half = lambda c: str(c).endswith('&')
whole = lambda c: int(str(c).rstrip('&'))


def swings(P):
    """for every row of a passage: is it a leg that only swings back, behind the foot that carries (a kick that is no thing of its own)"""
    feet = {k: tuple(v) for k, v in P.comp['start'].items()}; out = []
    for s in P.comp['steps']:
        x, y, h = feet[f"{s['dancer']}.{model.OTHER[s['foot']]}"][:3]; a = math.radians(h)
        out.append(s['kind'] == 'kick' and (s['x'] - x) * math.sin(a) + (s['y'] - y) * math.cos(a) < 0); feet[f"{s['dancer']}.{s['foot']}"] = (s['x'], s['y'], s['heading'])
    return out


def measure(things, pairs):
    """things: [(figure, dancer, count, does)] of what the feet do (does: 'step', 'touch', 'kick'); pairs: [(figure, whole count, second)].
    What is wrong with the counts, and the seconds that one lasts"""
    bad, by = [], {}
    for f, t in {(f, None): 0 for f, *_ in things}: by[f] = sorted((c, s) for g, c, s in pairs if g == f)
    per = [(b[1] - a[1]) / (b[0] - a[0]) for rows in by.values() for a, b in zip(rows, rows[1:]) if 0 < b[0] - a[0] <= 4]
    gaps, on, steps = [], 0, 0
    for who in {(f, d) for f, d, *_ in things}:
        cs = sorted({whole(c) for f, d, c, _ in things if (f, d) == who and not half(c)}); gaps += [b - a for a, b in zip(cs, cs[1:])]
        mine = [c for f, d, c, does in things if (f, d) == who and does == 'step']; steps += len(mine); on += sum(half(c) for c in mine)
    if gaps and sum(g == 2 for g in gaps) > 0.6 * len(gaps):
        bad.append(f"FAULT something happens on every second count only ({sum(g == 2 for g in gaps)} times of {len(gaps)}): these counts are half beats. Count 1 3 5 7 as 1 2 3 4, and what lies between as an &")
    if steps and on > 0.45 * steps: bad.append(f'FAULT {on} of {steps} steps fall on an "&": these counts are two beats each')
    return bad, statistics.median(per) if per else None


def of_watched(w):
    """a watcher's result: the counts of every dance, with what is no step"""
    things, pairs = [], []
    for d in w['dances']:
        back = {(n['count'], who) for n in d.get('not_steps', []) for who in ('leader', 'follower') if n['who'] in (who, 'both')
                and any(q in f"{n['kind']} {n.get('where', '')}".lower() for q in ('hold', 'swing back', 'swings back', 'up behind', 'swing behind', 'lift behind', 'low lift', 'lift'))}
        for c, t in d['count_times'].items():
            if c == 'start': continue
            if not half(c): pairs.append((d['id'], whole(c), t))
            for who in ('leader', 'follower'):
                if (c, who) not in back: things.append((d['id'], who, c, 'step'))
    return measure(things, pairs)


def of_passages(ps):
    """drawn dances: beside.Passage objects"""
    things, pairs = [], []
    for k, P in enumerate(ps):
        for s, swing in zip(P.comp['steps'], swings(P)):
            if not swing: things.append(((k, s['element']), s['dancer'], s['count'], s['kind'] if s['kind'] in ('touch', 'kick') else 'step'))
        for i, f in enumerate(P.figures): pairs += [((k, i), whole(c), t) for c, t in f['times'].items() if c != 'start' and not half(c)]
    return measure(things, pairs)


def words(bad, per, why):
    """the lines to print: faults, and the question that a very fast or slow beat raises when nobody has answered it"""
    out = list(bad)
    if per and not FAST <= per <= SLOW and not str(why or '').lower().startswith('the user'):
        out.append(f'ASK a beat of {per:.2f} s ({60 / per:.0f} a minute) is {"faster" if per < FAST else "slower"} than any dance the user has counted so far ({FAST} to {SLOW} s): most likely {"half" if per < FAST else "double"} beats. Only the user can say that it is right')
    return out


def main():
    if len(sys.argv) != 2: sys.exit(__doc__)
    d = sys.argv[1]; r = os.path.join(d, 'routine.json')
    if os.path.exists(r):
        import beside
        doc = json.load(open(r, encoding='utf-8')); data = beside.load_data(os.path.abspath(d)); bad, per = of_passages([beside.Passage(data, p) for p in doc['passages']]); why = doc.get('beat')
    else:
        f = next((p for p in (d, os.path.join(d, 'watch', 'watched.json'), os.path.join(d, 'watched.json')) if os.path.isfile(p)), None) or sys.exit(f'{d}: no watched.json')
        doc = json.load(open(f, encoding='utf-8')); bad, per = of_watched(doc); why = (doc.get('beat') or {}).get('why')
    if per: print(f'a beat lasts {per:.2f} s, {60 / per:.0f} a minute' + (f' ({why})' if why else ''))
    lines = words(bad, per, why)
    for x in lines: print('  ' + x)
    if not lines: print('  the counts fit: one thing on each beat')
    sys.exit(1 if bad else 0)


if __name__ == '__main__': main()
