"""What was seen of the feet, and what follows from it: the watcher writes down only which foot leaves the floor and when it is down again;
this says which of it were steps, which touches and kicks, and on which beat.

    python dance/from_videos/feet.py EVENT/watch/feet.json [--beat 13.42,0.627] [--counts]

    {"beat": [13.42, 0.627],                    the second of a beat 1, seconds a beat (or --beat; without either it is found from the landings)
     "leader":   [[13.10, "L", "up"], [13.36, "L", "down", "back"], [13.65, "L", "up"], [14.02, "L", "down", "forward"], [14.20, "R", "up"],
                  [14.66, "R", "out", "forward"], [15.27, "R", "down", "half turn right"], ...],
     "follower": [...]}

up: the foot leaves the floor (or starts to slide). down: it is on the floor again. out: the far point of a kick. Both feet at once, a jump: "B".
weight: the body goes over onto a foot that stays where it is: the other one gets light, its leg stretches ([49.17, "L", "weight"]).

Why (2026-12-25): the readers had written "step back, and quickly in place, step" at the start of nearly every figure of two Charleston weeks, because feet
take turns and the left one moved twice. The right one had never left the floor: the first was a touch. So nobody calls anything a step any more. A foot that
is put down is a STEP when the other foot moves next, and a TOUCH when it moves again itself: that is where the weight was. What has no "up" did not happen.

FAULT: impossible as written (a foot goes up twice, or while the other one is in the air). LOOK: possible, but look again at 12 stills a second
(look.py --strip): a step half way between two beats, two steps in quick succession, a landing beside the beat, a beat on which one of the two does nothing."""
import cmath, json, math, os, sys

OTHER = {'L': 'R', 'R': 'L'}
WHO = {'leader': 'he', 'follower': 'she'}


def things(rows):
    """[(second, foot, step | touch | kick | jump | weight, where)] of one dancer, and what is wrong with the rows"""
    rows = sorted(([*r, ''][:4] if len(r) < 4 else r[:4] for r in rows), key=lambda r: r[0]); out, bad, air = [], [], set()
    for i, (t, foot, does, where) in enumerate(rows):
        feet = {'L', 'R'} if foot == 'B' else {foot}
        if does == 'up':
            if feet & air: bad.append(f'{t:.2f}: {foot} goes up, but it is in the air already')
            elif foot != 'B' and OTHER[foot] in air: bad.append(f'{t:.2f}: {foot} goes up while {OTHER[foot]} is in the air (a jump of both feet is "B")')
            air |= feet; continue
        if does == 'out':
            if not feet <= air: bad.append(f'{t:.2f}: {foot} kicks, but nobody saw it leave the floor')
            out.append((t, foot, 'kick', where)); continue
        if does == 'weight':
            if feet & air: bad.append(f'{t:.2f}: the weight goes onto {foot}, which is in the air')
            out.append((t, foot, 'weight', where)); continue
        if not feet <= air: bad.append(f'{t:.2f}: {foot} comes down, but nobody saw it leave the floor: did it move at all?')
        air -= feet
        if foot == 'B': out.append((t, 'B', 'jump', where)); continue
        nx = next(((f, d) for _, f, d, _ in rows[i + 1:] if d in ('up', 'weight')), None)      # who moves next says where the weight was
        out.append((t, foot, 'step' if nx is None or nx == (foot, 'weight') or (nx[1] == 'up' and nx[0] != foot) else 'touch', where))
    return out, bad


def fit(seconds):
    """the second of a beat and how long one lasts, from the landings: of all beats between 0.36 and 0.90 s the one on which they fall together best
    over the whole stretch. (The usual gap between two landings is not enough: it was 0.61 s in a dance of 0.66, where they land a little early and late.)"""
    if len(seconds) < 6: sys.exit('too few landings to find the beat: give it with --beat')
    def together(spb):
        q = sum(cmath.exp(2j * math.pi * t / spb) for t in seconds) / len(seconds); return abs(q), (cmath.phase(q) / (2 * math.pi)) % 1 * spb
    tries = [0.36 * 1.0007 ** k for k in range(int(math.log(0.90 / 0.36) / math.log(1.0007)))]; spb = max(tries, key=lambda x: together(x)[0]); sure, at = together(spb)
    if sure < 0.4: print(f'  LOOK  the landings fit no beat well ({sure:.2f} of 1): give it with --beat, or look at them again')
    t0 = at + round((seconds[0] - at) / spb) * spb
    return t0, spb


def on_beats(seen, t0, spb):
    """{dancer: [(beat, half?, how far beside it in beats, second, foot, does, where)]}: beats are counted from 1 at t0"""
    out = {}
    for who, rows in seen.items():
        out[who] = []
        for t, foot, does, where in rows:
            at = (t - t0) / spb; k = round(at * 2) / 2; whole = int(k // 1); out[who].append((whole + 1, k != whole, at - k, t, foot, does, where))
    return out


def looks(table, spb):
    """what to look at again"""
    out = []
    for who, rows in table.items():
        he = WHO[who]
        for (b, h, off, t, foot, does, _), nx in zip(rows, rows[1:] + [None]):
            if does == 'step' and h: out.append(f'{t:.2f} {he}: a step with {foot} on {b}&. Look again: is that foot off the floor before it, and the other one after it?')
            elif does != 'kick' and abs(off) > 0.2: out.append(f'{t:.2f} {he}: {foot} lands {abs(off) * spb:.2f} s {"after" if off > 0 else "before"} the beat')
            if nx and does == nx[5] == 'step' and nx[3] - t < 0.7 * spb: out.append(f'{t:.2f} {he}: two steps within {nx[3] - t:.2f} s')
        beats = {b for b, h, *_ in rows if not h}
        gone = [b for b in range(min(beats), max(beats) + 1) if b not in beats] if beats else []
        if gone: out.append(f'{he}: nothing on beat {", ".join(map(str, gone))}: a hold, or not seen?')
    return out


def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]; opt = dict(zip(sys.argv, sys.argv[1:]))
    if '--beat' in opt: a = [x for x in a if x != opt['--beat']]
    if len(a) != 1: sys.exit(__doc__)
    f = os.path.join(a[0], 'feet.json') if os.path.isdir(a[0]) else a[0]; log = json.load(open(f, encoding='utf-8')); seen, bad = {}, []
    for who in WHO:
        seen[who], wrong = things(log.get(who, [])); bad += [f'{WHO[who]}: {x}' for x in wrong]
    beat = [float(x) for x in opt['--beat'].split(',')] if '--beat' in opt else log.get('beat')
    t0, spb = beat or fit(sorted({t for rows in seen.values() for t, _, does, _ in rows if does != 'kick'}))
    print(f'beat 1 at {t0:.2f}, a beat lasts {spb:.3f} s ({60 / spb:.0f} a minute)'); table = on_beats(seen, t0, spb)
    keys = sorted({(b, h) for rows in table.values() for b, h, *_ in rows})
    said = lambda who, k: ' + '.join(f'{foot} {does}{" " + where if where else ""}' for b, h, _o, _t, foot, does, where in table[who] if (b, h) == k)
    for k in keys: print(f"  {str(k[0]) + ('&' if k[1] else ''):5s}{t0 + (k[0] - 1 + 0.5 * k[1]) * spb:7.2f}   he: {said('leader', k):34s} she: {said('follower', k)}")
    if '--counts' in sys.argv: print(json.dumps({f"{b}{'&' if h else ''}": round(t0 + (b - 1 + 0.5 * h) * spb, 2) for b, h in keys}))
    for x in bad: print('  FAULT', x)
    for x in looks(table, spb): print('  LOOK ', x)
    sys.exit(1 if bad else 0)


if __name__ == '__main__': main()
