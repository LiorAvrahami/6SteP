"""Shared model for the Swing5 footwork skeletons.

Coordinates: centimetres, top view. x to the leader's starting right, y to the
leader's starting front. Heading in degrees, 0 = facing +y, positive =
clockwise seen from above (lurklurk's "R" rotation is positive).

A placement is (x, y, heading) of one foot's centre. A step moves one foot to a
placement and transfers the weight to it on its count. A touch and a kick (the
Charleston's, user 2026-12-24) move a foot too, but the weight stays where it was:
see KINDS. Two steps of one dancer on the same count are a landing on both feet
(a jump): each carries half of the weight, and either may move next.
"""
import functools, json, math, copy, os, re, threading

HERE = os.path.dirname(os.path.abspath(__file__))
# The skeletons since 2026-10-25: a folder, one file per element, so that several people can edit different elements at once
# (and git merges them): skeletons/_states.json (the states and the rest of the document) and skeletons/elements/<name>__<start
# state>__<leader's free foot>__<end state>.json. load() assembles the usual document {states, ..., elements}; save() writes back only the
# elements that changed and removes the files of elements that are gone. A plain .json path still works (old files, fixtures).
SKELETONS = os.path.join(HERE, 'skeletons')
LEGACY_SKELETONS = os.path.join(HERE, 'skeletons.json')
STATES_FILE = '_states.json'
OTHER = {'L': 'R', 'R': 'L'}
OTHER_DANCER = {'L': 'F', 'F': 'L'}

def free_start(e):
    """The foot each dancer moves first in an element, {'L': his, 'F': hers}. They mirror each other (his left, her right) unless
    the element says otherwise in 'follower_free_start': the Charleston is often danced on the same foot (user's second course)."""
    his = e.get('leader_free_start') or 'L'
    return {'L': his, 'F': e.get('follower_free_start') or OTHER[his]}

def may_begin(e):
    """The feet that may be free when an element begins, for each dancer: as free_start says, or either ('LR') for one who begins it
    with a landing on both feet: a jump takes off from any foot."""
    out = {}
    for d, f in free_start(e).items():
        mine = [s for s in e['steps'] if s['dancer'] == d]
        first = {s['foot'] for s in mine if str(s['count']) == str(mine[0]['count']) and takes_weight(s)}
        out[d] = 'LR' if len(first) == 2 else f
    return out

def feet_key(free):
    """One word for which feet are free: 'L' or 'R', his, when hers is the mirror of it (as it always was); 'LL', 'RR' when it is the same."""
    return free['L'] if free['F'] == OTHER.get(free['L']) else free['L'] + free['F']

def element_file(e, course=True):
    """The file name of an element: its name (letters and digits, the rest as _), start state, free feet (feet_key), end state and, when it is
    not of the first course, its course: the Charleston has a "send out" that is no Lindy Hop send out (the user's names, 2026-12-25).
    course=False: without that, as the drafts are called."""
    nm = re.sub(r'[^A-Za-z0-9]+', '_', e['name']).strip('_') or 'element'
    return f"{nm}__{e['start_state']}__{feet_key(free_start(e))}__{e['end_state']}" + (f"__{e['course']}" if course and e.get('course') else '') + '.json'

def of_course(data, course):
    """The elements as a dance of this course finds them (course: as an element says it, nothing for the first one): of two with the same name, start,
    free feet and ending its own, not the other course's. The order stays: the composer goes by it."""
    mine = lambda e: (e.get('course') or None) == (course or None); have = {element_file(e, False) for e in data['elements'] if mine(e)}
    return {**data, 'elements': [e for e in data['elements'] if mine(e) or element_file(e, False) not in have]}

FILES = threading.RLock()

def alone(f):
    """The editor's server answers several requests at once: none reads the files while another one is writing them."""
    @functools.wraps(f)
    def g(*args, **kw):
        with FILES: return f(*args, **kw)
    return g

@alone
def skeletons_version(path=SKELETONS):
    """Changes whenever any of the files changes (the editor uses it to see that someone else wrote meanwhile)."""
    if not os.path.isdir(path):
        return str(os.stat(path).st_mtime_ns) if os.path.exists(path) else ''
    parts = []
    for root in (path, os.path.join(path, 'elements')):
        if os.path.isdir(root):
            for f in sorted(os.listdir(root)):
                if f.endswith('.json'):
                    st = os.stat(os.path.join(root, f)); parts.append(f'{f}:{st.st_mtime_ns}:{st.st_size}')
    import hashlib
    return hashlib.sha1('|'.join(parts).encode()).hexdigest()[:16]

def _dump(obj):
    return json.dumps(obj, indent=1, ensure_ascii=False) + '\n'
COMPOSITIONS = os.path.join(HERE, 'compositions.json')

STANCE = 20.0        # natural distance between a dancer's feet (user rule)
MAX_SPREAD = 70.0    # a dancer's two feet are never further apart (user rule)
FOOT_DIAM = 20.0     # collision circle on every foot (user rule until 2026-10-19; replaced by MIN_GAP)
MIN_GAP = 4.0        # cm: the shoe outlines of the two dancers stay at least this far apart (user 2026-10-19)
BODY_DIAM = 20.0     # collision circle at each dancer's midpoint (user rule)
SHOULDER_HALF = 18.0 # shoulder offset from the body centre, each side (agent guess)
ARM_MAX = 65.0       # shoulder to hand, upper 32.5 + forearm 32.5 (agent guess)
DEFAULT_SWING = 0.67 # where the "&" lands inside its beat (music/README.md), unless the element says otherwise: "and": 0.5

# What a row of an element's "steps" does (user 2026-12-24: in the Charleston "sometimes on a beat you move the leg, but you
# don't transfer your weight to it"). Without a "kind" it is a step: the foot lands and takes the weight. With one, the other
# foot keeps the weight and the SAME foot moves again in the dancer's next row:
#   "touch"  the foot only touches the floor at its placement (a tap)
#   "kick"   the leg swings through the air; the placement is the place above the floor that the foot reaches on the count
# And with this one the weight is on both feet afterwards, so that either may move next:
#   "both"   the foot lands (or stays where it is) and takes half of the weight; the other foot stays and keeps the other half
#            (a mess around, a squat). When both feet LAND on one count, a jump, the dancer has two steps on it instead.
KINDS = ('touch', 'kick', 'both')

def takes_weight(step):
    """Whether a row of an element's steps puts weight on the foot (a step, or "both"), not a touch or a kick."""
    return (step.get('kind') or 'both') == 'both'

def carries(rows):
    """The feet that carry a dancer after the rows of one count (that dancer's alone): 'L', 'R', 'LR', or '' when none of the rows
    takes the weight, and it stays where it was."""
    on = {s['foot'] for s in rows if takes_weight(s)}
    return 'LR' if len(on) == 2 or any(s.get('kind') == 'both' for s in rows) else ''.join(on)

def fwd(h):
    r = math.radians(h); return (math.sin(r), math.cos(r))
def right(h):
    r = math.radians(h); return (math.cos(r), -math.sin(r))
def add(p, v, k=1.0):
    return (p[0] + k * v[0], p[1] + k * v[1])
def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])
CURVE_SEG = 16   # samples per span of a foot's curved path

def curve_samples(pts):
    """The path of a foot through its anchors: a Catmull-Rom spline through pts (start, anchors, landing), sampled; the ends
    are duplicated so the curve starts and ends along the chord to the first/last anchor. Two points: the straight line."""
    n = len(pts)
    if n < 2:
        return [tuple(p[:2]) for p in pts]
    if n == 2:
        return [tuple(pts[0][:2]), tuple(pts[1][:2])]
    out = []
    for i in range(n - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
        for k in range(0 if i == 0 else 1, CURVE_SEG + 1):
            t = k / CURVE_SEG
            out.append(tuple(0.5 * (2 * p1[c] + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t * t
                                    + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t * t * t) for c in (0, 1)))
    return out

def curve_at(pts, f):
    """The point at fraction f (0..1) of the path's length, so the foot moves evenly along the curve."""
    if len(pts) == 2:
        return (pts[0][0] + (pts[1][0] - pts[0][0]) * f, pts[0][1] + (pts[1][1] - pts[0][1]) * f)
    s = curve_samples(pts)
    seg = [math.hypot(s[k + 1][0] - s[k][0], s[k + 1][1] - s[k][1]) for k in range(len(s) - 1)]
    total = sum(seg)
    if total <= 1e-9:
        return s[-1]
    want = max(0.0, min(1.0, f)) * total; run = 0.0
    for k, L in enumerate(seg):
        if run + L >= want:
            u = (want - run) / L if L > 1e-12 else 0.0
            return (s[k][0] + (s[k + 1][0] - s[k][0]) * u, s[k][1] + (s[k + 1][1] - s[k][1]) * u)
        run += L
    return s[-1]

def norm_angle(a):
    return (a + 180.0) % 360.0 - 180.0

def count_time(count, swing=DEFAULT_SWING):
    """Beat offset inside an element for a count label: '1'..'8' or '3&' (the & after count 3)."""
    c = str(count)
    if c.endswith('&'):
        return int(c[:-1]) - 1 + swing
    return int(c) - 1

class Frame:
    """A rigid transform: local coordinates of a skeleton -> world. Defined by
    where the leader's left foot would stand in natural stance, and its heading."""
    def __init__(self, x=0.0, y=0.0, h=0.0):
        self.x, self.y, self.h = x, y, h
    def apply(self, p):
        x, y, h = p
        r = math.radians(self.h)
        c, s = math.cos(r), math.sin(r)
        # local +y is forward (heading self.h); local +x is the leader's right
        f = fwd(self.h); rt = right(self.h)
        wx = self.x + x * rt[0] + y * f[0]
        wy = self.y + x * rt[1] + y * f[1]
        return (wx, wy, h + self.h)

@alone
def load(path=SKELETONS):
    if not os.path.isdir(path):
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    with open(os.path.join(path, STATES_FILE), encoding='utf-8') as f:
        doc = json.load(f)
    elements = []
    edir = os.path.join(path, 'elements')
    for fn in sorted(os.listdir(edir)) if os.path.isdir(edir) else []:
        if fn.endswith('.json'):
            with open(os.path.join(edir, fn), encoding='utf-8') as f:
                elements.append(json.load(f))
    # the order of the list: each element keeps its 'order' number (given once, when it is first saved)
    at = {st: i for i, st in enumerate(doc['states'])}
    elements.sort(key=lambda e: (e.get('order', 1e9), e['name'].lower(), at.get(e['start_state'], len(at)), feet_key(free_start(e))))
    doc['elements'] = elements
    return doc

@alone
def save(data, path=SKELETONS):
    if not os.path.isdir(path) and path != SKELETONS:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(_dump(data))
        return
    edir = os.path.join(path, 'elements'); os.makedirs(edir, exist_ok=True)
    names = [element_file(e) for e in data['elements']]
    dup = {n for n in names if names.count(n) > 1}
    if dup:
        raise ValueError(f'two elements would share the file {sorted(dup)[0]}: rename one')
    head = {k: v for k, v in data.items() if k != 'elements'}
    def write(p, text):
        old = open(p, encoding='utf-8').read() if os.path.exists(p) else None
        if old != text:
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text)
    write(os.path.join(path, STATES_FILE), _dump(head))
    top = max([e['order'] for e in data['elements'] if isinstance(e.get('order'), (int, float))] + [0])
    for e, fn in zip(data['elements'], names):
        if not isinstance(e.get('order'), (int, float)):
            top += 1; e['order'] = top
        write(os.path.join(edir, fn), _dump(e))
    for fn in os.listdir(edir):
        if fn.endswith('.json') and fn not in names:
            os.remove(os.path.join(edir, fn))

def import_legacy():
    """An old single skeletons.json next to the folder (written by an editor that was still running old code): its elements
    that differ from the folder's are taken (they are the newer edits), none is deleted; the file is then moved to
    out/backups. Returns the elements taken."""
    if not os.path.exists(LEGACY_SKELETONS):
        return []
    with open(LEGACY_SKELETONS, encoding='utf-8') as f:
        old = json.load(f)
    taken = []
    if os.path.isdir(SKELETONS):
        doc = load()
        at = {element_file(e): i for i, e in enumerate(doc['elements'])}
        for e in old['elements']:
            fn = element_file(e); e = dict(e)
            if fn in at:
                e.setdefault('order', doc['elements'][at[fn]].get('order'))
                if json.dumps(e, sort_keys=True) != json.dumps(doc['elements'][at[fn]], sort_keys=True):
                    doc['elements'][at[fn]] = e; taken.append(fn)
            else:
                doc['elements'].append(e); taken.append(fn)
    else:
        doc = old; taken = [element_file(e) for e in old['elements']]
    save(doc)
    bdir = os.path.join(HERE, 'out', 'backups'); os.makedirs(bdir, exist_ok=True)
    import time as _t
    os.replace(LEGACY_SKELETONS, os.path.join(bdir, 'legacy_skeletons_' + _t.strftime('%Y-%m-%d_%H-%M-%S') + '.json'))
    return taken

def state_feet(data, state):
    """Nominal placements of the four feet in a facing state, local frame: dict 'L.L','L.R','F.L','F.R' -> (x,y,h)."""
    return {k: tuple(v) for k, v in data['states'][state]['feet'].items()}

def find_element(data, name, start_state, leader_free='L', follower_free=None):
    return next(iter(candidates(data, name, start_state, leader_free, follower_free)), None)

COUNT_RE = re.compile(r'^\d+&?$')

def element_problem(elem):
    """Why an element cannot be danced or checked yet (an element being built in the editor), or None.
    Every tool calls this before it reads an element's steps."""
    steps = elem.get('steps') or []
    bad = [s.get('count') for s in steps if not COUNT_RE.match(str(s.get('count', '')))]
    if bad:
        return f"count {bad[0]!r} is not a count label (1, 2, 3&, ...)"
    odd = [s for s in steps if s.get('kind') and s['kind'] not in KINDS]
    if odd:
        return f"count {odd[0]['count']}: {odd[0]['kind']!r} is not a kind of step ({', '.join(KINDS)}, or none for a step that takes the weight)"
    for d, who in (('L', 'leader'), ('F', 'follower')):
        if not any(s.get('dancer') == d for s in steps):
            return f"no steps for the {who} yet"
    return None

def element_base_count(elem):
    """Beat offset of the element's first count (counts are the musical labels, e.g. a triple on 5&6 starts at count 5)."""
    return min(count_time(s['count'], 0.0) for s in elem['steps'])

def frame_on(stand, placement, h):
    """The frame of a position that is turned by h, with the foot that a dancer stands on in its place: stand: where the position has that
    foot, placement: where it really is. A foot may point elsewhere than its dancer faces (hand to hand, below), so h is given."""
    rt, fd = right(h), fwd(h)
    return Frame(placement[0] - stand[0] * rt[0] - stand[1] * fd[0], placement[1] - stand[0] * rt[1] - stand[1] * fd[1], h)

def faces(feet, acts, d, on, position, behind=False):
    """How far dancer d is turned against the position they are in (its four feet), standing on the foot `on`. In hand to hand the leg with the
    weight is turned 30 degrees towards the partner while the kicks go straight on (the user, 2026-12-25), and one who stays there while only the
    other one turns keeps the foot as it is, because a foot with weight never turns. So the leg that is out in a touch or a kick shows the
    direction, and without one the foot they stand on; each less what the position gives it."""
    out = f'{d}.{OTHER[on]}'; k = out if acts.get(out) and not behind else f'{d}.{on}'
    return feet[k][2] - position[k][2]

def stands_at_end(elem, d, start_feet):
    """The foot dancer d stands on at the end of an element and its place, (foot, (x, y, heading)): the last one that landed when both
    carry; its place in the start position (start_feet) when that foot never moved (the other one taps, or stood out and came back)."""
    mine = [s for s in elem['steps'] if s['dancer'] == d]; free = element_free_feet_end(elem)[d]
    foot = OTHER[free] if len(free) == 1 else [s for s in mine if takes_weight(s)][-1]['foot']
    rows = [s for s in mine if s['foot'] == foot]
    return foot, (rows[-1]['x'], rows[-1]['y'], rows[-1]['heading']) if rows else tuple(start_feet[f'{d}.{foot}'][:3])

PLAIN = {'L.L': (0, 0, 0), 'L.R': (STANCE, 0, 0)}   # where every position but hand to hand has the leader's feet

def element_end_frame(elem, start_feet, end_feet=None):
    """Frame at the end of an element (local coords of that element), from the foot the leader stands on then. end_feet: the four feet of the
    position it ends in."""
    foot, at = stands_at_end(elem, 'L', start_feet); end = end_feet or PLAIN; mine = [s for s in elem['steps'] if s['dancer'] == 'L']
    out = mine[-1] if not takes_weight(mine[-1]) and mine[-1]['foot'] != foot else None
    feet = {f'L.{foot}': at, f'L.{OTHER[foot]}': (out['x'], out['y'], out['heading']) if out else (0, 0, 0)}
    return frame_on(end[f'L.{foot}'], at, faces(feet, {f'L.{OTHER[foot]}': out and out['kind']}, 'L', foot, end))

def element_free_feet_end(elem):
    """Which foot is free for each dancer at the end of an element: 'L' or 'R', or 'LR' when the dancer stands on both feet (either
    may move next). A touch or a kick keeps the weight where it was."""
    out = {}
    for d in 'LF':
        mine = [s for s in elem['steps'] if s['dancer'] == d]
        k = max((i for i, s in enumerate(mine) if takes_weight(s)), default=None)
        if k is None:
            out[d] = mine[-1]['foot']; continue   # nothing but touches and kicks: the foot that makes them stays free
        count = str(mine[k]['count'])
        on = carries([s for s in mine if str(s['count']) == count])
        after = mine[k + 1:]   # a touch or a kick out of a stand on both feet: that foot is free then, the other one carries
        out[d] = OTHER[on] if len(on) == 1 else after[-1]['foot'] if after else 'LR'
    return out

LEFT_BEHIND = 135.0   # degrees; nobody stands like that (the user's own figures end with the two shoes up to 100 apart)

LOOSE = 'loose'    # "note" of a step: once this foot is free, where it lies says nothing about how the couple stands
def left_behind(feet, free, d, position=None, acts=None):
    """Whether dancer d's free foot was left behind by a turn on the other one: after half a turn on the spot, heel to heel (the
    Charleston), it still points the other way. It has no place of its own any more: it goes on with the dancer's next move.
    So does a foot whose step says so (LOOSE): in the Charleston's bring back the follower's right foot, which lies across the left one ("after
    this the follower's right leg aligns", the user, 2026-12-25), and the leader's left one, which rests ahead while hers does not: without it
    every bring back would turn the couple by 12 degrees. acts: as in `stood`.
    position: the four feet of the position they are in, for the one that turns a foot (hand to hand)."""
    f = free[d]
    if len(f) != 1: return False
    if acts and acts.get(f'{d}.{f}') == LOOSE: return True
    a, b = f'{d}.{f}', f'{d}.{OTHER[f]}'; own = position[a][2] - position[b][2] if position else 0
    return abs(norm_angle(feet[a][2] - feet[b][2] - own)) > LEFT_BEHIND

def stood(feet, acts, free=None, position=None):
    """The four feet as the dancers stand on them: a foot that is out in a touch or a kick (acts: its key -> the kind) counts
    where it would stand beside the foot that carries the weight. The body is over the standing foot, not half way to a leg that is
    swung out, so this is what the bodies' distance (check.py) and the join of two elements (couple_frame) go by. With free (each
    dancer's free foot) also a foot that was left behind by a turn (left_behind) counts beside the standing one: without it every half
    turn on the spot would turn the next figure by 16 to 37 degrees.
    position: the four feet of the position they are in: the foot counts where it has it, for a dancer who faces as `faces` says. Without it
    (the bodies in the middle of a figure) 20 cm beside the standing foot, the dancer facing the mean of the two shoes (as draw.body)."""
    out = dict(feet)
    for k in feet:
        d, f = k.split('.'); on = f'{d}.{OTHER[f]}'; x, y, h = feet[on][:3]; behind = bool(free) and free[d] == f and left_behind(feet, free, d, position, acts)
        if (acts.get(k) or behind) and position:
            turn = faces(feet, acts, d, OTHER[f], position, behind); out[k] = frame_on(position[on], (x, y), turn).apply(position[k])
        elif acts.get(k) or behind:
            nx, ny = add((x, y), right(h if behind else h + norm_angle(feet[k][2] - h) / 2), STANCE if f == 'R' else -STANCE)
            out[k] = (nx, ny, h)
    return out

def unwrap_element(data, e):
    """Headings keep their winding since 2026-10-25 (a foot turns from one heading to the next by the raw difference, so the
    user chooses clockwise or anticlockwise, and 370 is not 10). An element made before that is converted once: each step's
    heading becomes the shortest turn from that foot's previous heading, which is how it was danced until then; then it is
    marked 'winding'. Returns True when it was converted."""
    if e.get('winding'):
        return False
    feet = {k: v[2] for k, v in state_feet(data, e['start_state']).items()}
    for s in e['steps']:
        k = f"{s['dancer']}.{s['foot']}"
        h = feet[k] + norm_angle(s['heading'] - feet[k])
        h = round(h, 6)
        s['heading'] = int(h) if h == int(h) else h
        feet[k] = s['heading']
    e['winding'] = True
    return True

def unwrap_all(data):
    """Converts every element that is not marked 'winding' yet (see unwrap_element); the names of those converted."""
    return [f"{e['name']} [{e['start_state']}, {feet_key(free_start(e))}]" for e in data['elements'] if unwrap_element(data, e)]

def candidates(data, name, start_state, leader_free, follower_free=None):
    """Every version of an element that can be danced in this condition, in list order (since 2026-10-25 several may, ending
    apart). The free feet: 'L', 'R' or 'LR' (either, for one who stands on both); hers is the mirror of his when not given."""
    free = {'L': leader_free, 'F': follower_free or OTHER[leader_free]}
    def can(e):
        if element_problem(e):   # still being built: its first foot is what it says
            return all(f in free[d] for d, f in free_start(e).items())
        return all(set(fs) & set(free[d]) for d, fs in may_begin(e).items())
    return [e for e in data['elements'] if e['name'] == name and e['start_state'] == start_state and can(e)]

def feet_words(free):
    """'his left and her right foot' (free: as candidates takes them)"""
    w = {'L': 'left', 'R': 'right', 'LR': 'left or right'}
    return f"his {w[free['L']]} and her {w[free['F']]} foot"

def couple_frame(start_feet, real_feet, fallback, weighted=None):
    """How an element joins the dance (the user's rule, 2026-10-26): its start position is turned and moved so that it has
    the same anchor point and the same direction from the leader to the follower (from the middle of his two feet to the
    middle of hers) as where the dancers really are. The anchor point: the middle between the two weight-bearing feet, his
    and hers (weighted: their two keys; the user's correction, the same day), or without them the middle of all four feet. start_feet: the element's start state (local);
    real_feet: the four feet in the world. Weighted feet do not move at the join: this only decides where the next steps land.
    When the two dancers stand on one spot (no direction), the fallback frame is used."""
    mid = lambda P, d: ((P[d + '.L'][0] + P[d + '.R'][0]) / 2, (P[d + '.L'][1] + P[d + '.R'][1]) / 2)
    keys = list(weighted) if weighted else list(start_feet)
    c0 = (sum(start_feet[k][0] for k in keys) / len(keys), sum(start_feet[k][1] for k in keys) / len(keys))
    c1 = (sum(real_feet[k][0] for k in keys) / len(keys), sum(real_feet[k][1] for k in keys) / len(keys))
    l0, f0, l1, f1 = mid(start_feet, 'L'), mid(start_feet, 'F'), mid(real_feet, 'L'), mid(real_feet, 'F')
    if math.hypot(f0[0] - l0[0], f0[1] - l0[1]) <= 1 or math.hypot(f1[0] - l1[0], f1[1] - l1[1]) <= 1:
        return fallback
    h = math.degrees(math.atan2(f1[0] - l1[0], f1[1] - l1[1])) - math.degrees(math.atan2(f0[0] - l0[0], f0[1] - l0[1]))
    rc = Frame(0, 0, h).apply((c0[0], c0[1], 0.0))
    return Frame(c1[0] - rc[0], c1[1] - rc[1], h)

def compose(data, sequence, start_state='side', swing=DEFAULT_SWING, leader_free=None, pad_to_loop=False, filler='triple step', groups=None, ends=None, follower_free=None):
    """Turn a list of element names into a world timeline.

    leader_free, follower_free: which foot of each is free at the start; hers is the mirror of his when only his is given.
    Without them: the state's (his left, her right), or, when the sequence cannot be danced from there but can with other feet
    free (it opens with a Charleston figure danced on the same foot), those.
    pad_to_loop: append filler elements (triple steps, picked by the composer from the end condition) until the leader's
    free foot is back where it started, so the sequence can be danced again straight after itself; filler elements are
    flagged 'filler'. A six-count, or a rock step alone, already closes on its own and gets none (user 2026-10-19: a rock
    step played alone must not turn into rock, triple, triple; the earlier rule also padded to at least a bar).
    Each element joins the previous one by the couple: see couple_frame (the only rule since 2026-10-26).

    Returns dict with 'steps' (t beats, dancer, foot, x, y, heading, kind, element index, count, exempt, hands),
    'elements' (name, start beat, beats, states, free feet, filler flag), 'start' (feet at t=0), 'start_hands', 'end_state',
    'start_free' and 'end_free' (his), 'start_free_f' and 'end_free_f' (hers), 'closes' (it can be danced again straight after
    itself), 'length', 'errors' (list of str).
    """
    errors = []
    feet = {k: v for k, v in state_feet(data, start_state).items()}
    cur = {k: list(v) for k, v in feet.items()}   # where every foot is in the world
    acts = {}                                     # what every foot did last: key -> 'touch', 'kick' or None (a step)
    last_h = {k: v[2] for k, v in feet.items()}   # each foot's last world heading, winding included
    frame = Frame(0, 0, 0)
    state = start_state
    free = {'L': leader_free or data['states'][start_state].get('leader_free', 'L')}
    free['F'] = follower_free or OTHER[free['L']]
    hands = list(data['states'][start_state].get('hands', []))
    t = 0.0
    steps, elements, danced = [], [], []
    leave = {}      # dancer -> the points that his free foot passes when it leaves the element before (its "leave"), in the world

    def add(elem, name, is_filler, group=None, end_options=None, pinned=None):
        nonlocal frame, free, state, t, hands, leave
        begins, ends_ = free_start(elem), element_free_feet_end(elem); danced.append(elem)
        and_at = elem.get('and', swing)   # where its "&" falls: at the music's swing, or where the element says (half way, for the Charleston's legs that swing back)
        elements.append({'name': name, 'start': t, 'beats': elem['beats'], 'and': and_at, 'start_state': state, 'end_state': elem['end_state'],
                         'free': begins['L'], 'free_f': begins['F'], 'end_free': ends_['L'], 'end_free_f': ends_['F'], 'filler': is_filler, 'group': group,
                         'end_options': end_options or [elem['end_state']], 'pinned': pinned})
        base = element_base_count(elem)
        hand_changes = {str(hc['count']): hc['hands'] for hc in elem.get('hands', [])}
        seen = []
        st = state_feet(data, state)
        # his and her weight-bearing foot: the one that is not free (for one who stands on both, the one this element leaves standing)
        weighted = [f'{d}.' + OTHER[free[d] if len(free[d]) == 1 else begins[d]] for d in 'LF']
        frame = couple_frame(st, stood(cur, acts, free, st), frame, weighted)   # the join: the middle of the weighted feet and his-to-her direction stay
        # an element's headings assume its start state's headings: a foot that arrives wound by a full turn keeps it, instead of
        # spinning back on its first step
        wind = {k: 360.0 * round((last_h[k] - (frame.h + st[k][2])) / 360.0) for k in last_h}
        for d in 'LF':   # a foot left behind by half a turn follows the way its dancer turned, not the other way round
            if left_behind(cur, free, d, st, acts): wind[f'{d}.{free[d]}'] = wind[f'{d}.{OTHER[free[d]]}']
        moved = set()
        for s in elem['steps']:
            c = str(s['count'])
            if c in hand_changes and c not in seen:
                hands = list(hand_changes[c]); seen.append(c)
            wx, wy, wh = frame.apply((s['x'], s['y'], s['heading']))
            k_ = f"{s['dancer']}.{s['foot']}"
            wh += wind[k_]
            via = [list(frame.apply((v[0], v[1], 0.0))[:2]) for v in (s.get('via') or [])]   # the path's anchors, in the world
            # the first move of a dancer's free foot leaves the place where the element before left it: round the standing foot, where that one says so.
            # So an element's own first step needs no detour, and from the start position the foot goes straight (the user, 2026-12-26)
            if s['dancer'] not in moved and free[s['dancer']] == s['foot']: via = leave.get(s['dancer'], []) + via
            moved.add(s['dancer'])
            last_h[k_] = wh; cur[k_] = [wx, wy, wh]; acts[k_] = (LOOSE if s.get('note') == LOOSE else None) if takes_weight(s) else s['kind']
            steps.append({'t': t + count_time(c, and_at) - base, 'count': c, 'dancer': s['dancer'], 'foot': s['foot'],
                          'x': wx, 'y': wy, 'heading': wh, 'element': len(elements) - 1,
                          'exempt': bool(s.get('exempt')), 'hands': list(hands), 'filler': is_filler, 'kind': s.get('kind') or None, 'via': via, **({'note': s['note']} if s.get('note') else {})})
        leave = {d: [list(frame.apply((p[0], p[1], 0.0))[:2]) for p in way] for d, way in (elem.get('leave') or {}).items()}
        ef = element_end_frame(elem, st, state_feet(data, elem['end_state']) if elem['end_state'] in data['states'] else None)
        frame = Frame(*frame.apply((ef.x, ef.y, ef.h)))   # only a fallback for the next join (see couple_frame)
        free = ends_
        state = elem['end_state']
        t += elem['beats']

    # which version of each element: several may start alike and end apart. From the back: from which conditions (state, his
    # free foot, hers) can the rest of the sequence still be danced; then from the front: the first version that honours the
    # entry's pinned ending and keeps the rest possible (user 2026-10-25). The same in the app's Composer.
    pins = list(ends or [])[:len(sequence)] + [None] * max(0, len(sequence) - len(ends or []))
    feas = [None] * (len(sequence) + 1)   # None: anything may follow (after the last element)
    def fits(c, i):
        if element_problem(c): return False
        if feas[i + 1] is None: return True
        e = element_free_feet_end(c)
        return any((c['end_state'], l, f) in feas[i + 1] for l in e['L'] for f in e['F'])
    for i in range(len(sequence) - 1, -1, -1):
        feas[i] = {(c['start_state'], l, f) for c in data['elements']
                   if c['name'] == sequence[i] and (not pins[i] or c['end_state'] == pins[i]) and fits(c, i)
                   for l in may_begin(c)['L'] for f in may_begin(c)['F']}
    if sequence and not leader_free and not follower_free:   # with whose feet it begins, when nobody says
        his = free['L']
        for l, f in ((his, OTHER[his]), (OTHER[his], his), (his, his), (OTHER[his], OTHER[his])):
            if (start_state, l, f) in feas[0]:
                free = {'L': l, 'F': f}; break
    start_free = dict(free)

    for idx, name in enumerate(sequence):
        cs = candidates(data, name, state, free['L'], free['F'])
        elem = None
        if cs:
            pinned = pins[idx]
            cs_p = [c for c in cs if c['end_state'] == pinned] if pinned else cs
            if not cs_p:
                errors.append(f"no {name!r} from {state!r} ending in {pinned!r} (element {idx + 1} of {len(sequence)}); stopping")
                break
            good = [c for c in cs_p if fits(c, idx)]
            elem = good[0] if good else cs_p[0]
            options = []
            for c in cs:
                if fits(c, idx) and c['end_state'] not in options:
                    options.append(c['end_state'])
        if elem is None:
            other = next((e for e in data['elements'] if e['name'] == name and e['start_state'] == state), None)
            where = f" (element {idx + 1} of {len(sequence)})"
            if other is not None:
                errors.append(f"{name!r} from {state!r} begins with {feet_words(may_begin(other) if not element_problem(other) else free_start(other))}, but {feet_words(free)} are free here{where}; stopping")
            else:
                errors.append(f"no skeleton for {name!r} starting from state {state!r}{where}; stopping")
            break
        problem = element_problem(elem)
        if problem:
            errors.append(f"{name!r} from {state!r}: {problem} (element {idx + 1} of {len(sequence)}); stopping")
            break
        add(elem, name, False, groups[idx] if groups and idx < len(groups) else None, options or [elem['end_state']], pins[idx])
    # pad only an element that ends where it started (only then can fillers close the loop); one that ends elsewhere restarts
    # from its start each time, unpadded (user 2026-10-25: "we dance side to side without filling")
    opens = may_begin(danced[0]) if danced else start_free
    back = lambda: all(set(free[d]) & set(opens[d] if len(opens[d]) == 2 else start_free[d]) for d in 'LF')   # the feet that began it are free again
    if pad_to_loop and not errors and sequence and state == start_state:
        fillers = 0
        while not back() and fillers < 4:
            cs = [c for c in candidates(data, filler, state, free['L'], free['F']) if not element_problem(c)]
            elem = next((c for c in cs if c['end_state'] == state), cs[0] if cs else None)   # one that stays in this state, so the loop closes
            if elem is None:
                break   # no filler for this condition: it plays unpadded (it restarts from its start), not an error
            add(elem, filler, True)
            fillers += 1
    steps.sort(key=lambda s: (s['t'], s['dancer']))
    return {'steps': steps, 'elements': elements, 'start': feet, 'start_hands': list(data['states'][start_state].get('hands', [])),
            'end_state': state, 'end_free': free['L'], 'end_free_f': free['F'], 'length': t, 'errors': errors,
            'start_free': start_free['L'], 'start_free_f': start_free['F'], 'closes': not errors and t > 0 and state == start_state and back()}

@alone
def load_compositions(path=COMPOSITIONS):
    with open(path, encoding='utf-8') as f:
        return json.load(f)['compositions']

def find_composition(name, path=COMPOSITIONS, course=None):
    """the composition of this name; course: of this course ("" for the first one), where two courses have one of the same name"""
    for c in load_compositions(path):
        if c['name'] == name and (course is None or c.get('course', '') == course):
            return c
    return None

ENTRY_RE = re.compile(r'^(.*?)\s*(?:[xX×]\s*(\d+))?\s*$')
END_RE = re.compile(r'\s*(?:→|->)\s*([A-Za-z_]+)\s*$')

def parse_entry_full(entry):
    """'triple step x2 → facing' -> ('triple step', 2, 'facing', False); '(RTT x5)' -> ('RTT', 5, None, True). The ending
    (since 2026-10-25) pins which version of an element is danced when several start alike; without it the composer picks
    the one that lets the rest continue. Written back by make_entry in the same form (the editor and the app do the same)."""
    t = str(entry).strip(); quiet = False
    if len(t) > 2 and t.startswith('(') and t.endswith(')'):
        t = t[1:-1].strip(); quiet = True
    end = None
    m = END_RE.search(t)
    if m:
        end = m.group(1); t = t[:m.start()].strip()
    m = ENTRY_RE.match(t)
    return m.group(1).strip(), max(1, int(m.group(2) or 1)), end, quiet

def make_entry(name, times=1, end=None, quiet=False):
    t = name + (f' x{times}' if times > 1 else '') + (f' → {end}' if end else '')
    return f'({t})' if quiet else t

def parse_entry(entry):
    """'RTT x12' -> ('RTT', 12); 'rock step' -> ('rock step', 1); '(RTT x5)' -> ('RTT', 5). An entry in parentheses is
    quiet in the phone app (danced but never announced, not a swipe stop); here it is danced like any other."""
    name, times, _end, _quiet = parse_entry_full(entry)
    return name, times

@alone
def load_subs(path=COMPOSITIONS):
    with open(path, encoding='utf-8') as f:
        return json.load(f).get('sub_compositions', [])

def expand_sequence(entries, subs, _depth=0, _inside=()):
    """Expand sub-composition names and 'x N' repeats into a flat list of (element name, group label or None, ending or None).
    A group label names the sub-composition an element came from, e.g. 'RTT #3'. Inside a sub-composition its own name (or
    that of one it is inside) means the element of that name: a sub-composition "side to side" made of the element "side to
    side" twice is that element twice, not itself again and again (2026-10-25)."""
    by_name = {s['name']: s for s in (subs or [])}
    out = []
    counters = {}
    for entry in entries:
        if str(entry).strip().lower().startswith('say:'):
            continue  # an annotation (shown and read aloud by the phone app), no steps
        name, times, end, _q = parse_entry_full(entry)
        for _ in range(times):
            if name in by_name and name not in _inside and _depth < 6:
                counters[name] = counters.get(name, 0) + 1
                label = f"{name} #{counters[name]}"
                for el, _g, en in expand_sequence(by_name[name]['elements'], subs, _depth + 1, _inside + (name,)):
                    out.append((el, label, en))
            else:
                out.append((name, None, end))
    return out

def expand_annotations(entries, subs, _depth=0, _inside=()):
    """For each element of expand_sequence(entries, subs), in the same order: what the phone says for it, 2 beats before
    it starts (the app's CompositionStore.expand and DanceFloorActivity): 'say', the "say:" texts written before its
    entry, and 'announce', at the start of an entry that is not quiet, the entry with how often it repeats ("lead
    underarm pass, 10 times"). The voice says the number; what is written on the floor drops it, in an entry and in a
    "say:" text that ends in ", N times" alike (user 2026-11-16)."""
    by_name = {s['name']: s for s in (subs or [])}
    out, pending = [], None
    for entry in entries:
        t = str(entry).strip()
        if t.lower().startswith('say:'):
            pending = (pending + '. ' if pending else '') + t[4:].strip()
            continue
        name, times, _end, quiet = parse_entry_full(entry)
        spoken = f'{name}, {times} times' if times > 1 else name
        for rep in range(times):
            if name in by_name and name not in _inside and _depth < 6:
                inner = expand_annotations(by_name[name]['elements'], subs, _depth + 1, _inside + (name,))
                for j in range(len(inner)):
                    first = rep == 0 and j == 0
                    out.append({'say': pending if first else None, 'announce': spoken if first and not quiet else None})
            else:
                out.append({'say': pending if rep == 0 else None, 'announce': spoken if rep == 0 and not quiet else None})
            if rep == 0:
                pending = None
    return out

def blocks_for(comp, subs=None, elements=None):
    """The sub-compositions in the order in which a composition finds them: where two courses have one of the same name (dance/courses.py), the last
    one counts, and that is its own course's. What its own course has as an element is that element, not another course's block: the Charleston's
    "side to side" is no Lindy Hop side to side (2026-12-25). elements: the user's, when they are not the ones on disk."""
    subs = subs if subs is not None else load_subs(); mine = lambda x: x.get('course') == comp.get('course'); lent = [s for s in subs if not mine(s)]
    own = {e['name'] for e in (load()['elements'] if elements is None else elements) if mine(e)} if lent else set()
    return [s for s in lent if s['name'] not in own] + [s for s in subs if mine(s)]

def composition_sequence(comp, subs=None, elements=None):
    """The flat element list of a composition: its entries (sub-compositions and 'x N' expanded) repeated 'repeat' times."""
    flat = expand_sequence(comp['elements'], blocks_for(comp, subs, elements))
    return [el for el, _g, _e in flat] * int(comp.get('repeat', 1))

def composition_groups(comp, subs=None):
    flat = expand_sequence(comp['elements'], blocks_for(comp, subs))
    return [g for _el, g, _e in flat] * int(comp.get('repeat', 1))

def composition_ends(comp, subs=None, elements=None):
    """The pinned endings of the flat sequence (None where the composer chooses)."""
    flat = expand_sequence(comp['elements'], blocks_for(comp, subs, elements))
    return [en for _el, _g, en in flat] * int(comp.get('repeat', 1))
