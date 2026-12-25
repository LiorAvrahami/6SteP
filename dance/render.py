"""Render a sequence of elements to a video with the music.

    python dance/render.py "rock step" "triple step" "triple step" "follower underarm pass" "circle" --track hot --out dance/out/demo.mp4
    python dance/render.py --list                      # the elements that exist, by start state
    python dance/render.py --composition "rock double triple step" --track hot
    options: --start side|facing|reversed_side   --track hot|sunday|slow   --fps 30   --size 1280x720   --start-bar N   --frames-dir DIR

Timing (from the track's beat grid JSON in music/chosen): count n of an element is beat (start + n - 1) of the track,
the "&" is swing*beat later (0.68 on Hot Swing). The dance starts on the first bar that begins at or after 3 s
unless --start-bar is given. One bar of the start position is shown before the first step.

Weight and travel: a foot lands on its count and its weight ramps up over the next 0.3 beat (or less if the next
step of either dancer who landed then comes sooner) while the other foot's weight ramps down; a foot travels only while its weight is zero, from the
moment it is released until it lands. Opacity = weight over a grey base of 0.2 (user Q7).
A touch and a kick (model.KINDS) take no weight: the other foot keeps it, and the foot that touched or kicked stays there
as long as a step takes to settle, then moves on to its next landing. A kick rises on its way and comes down on the next.
A jump (both feet of a dancer land on one count): both are in the air for JUMP beats at most, and share the weight after it,
until one of them moves on: then the weight goes over to the other one first, as it does from the neutral stance.
After a hold a foot waits where it is until TRAVEL beats before its count.
The same timing is in the editor (index.html) and the app (Timeline.kt).
"""
import sys, os, json, math, argparse, subprocess, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model, draw
from model import fwd, right, add, dist, norm_angle
from PIL import Image, ImageDraw

MUSIC = os.path.join(os.path.dirname(model.HERE), 'music', 'chosen')
TRACKS = {
    'hot': 'Hot Swing - Kevin MacLeod - 5min loop (144bpm, CC BY)',
    'sunday': '15 - Laughing Manny - Sunday Reflection (127bpm)',
    'slow': '16 - Laughing Manny - Slow Your Roll (123bpm)',
}
RAMP = 0.3          # beats, weight transfer after landing
RAMP_FRACTION = 0.45  # at most this fraction of the gap to the dancer's next step
BG = (248, 246, 240, 255)
MIN_SCALE, MAX_SCALE = 3.6, 5.0   # px per cm

def load_grid(track):
    name = TRACKS[track]
    with open(os.path.join(MUSIC, name + ' - beatgrid.json'), encoding='utf-8') as f:
        g = json.load(f)
    return g, os.path.join(MUSIC, name + '.mp3')

def beat_seconds(grid, b):
    """Seconds of fractional beat index b (0-based index into beats[])."""
    beats = grid['beats']
    k = int(math.floor(b)); frac = b - k
    if k + 1 < len(beats):
        return beats[k] + frac * (beats[k + 1] - beats[k])
    return beats[-1] + (b - (len(beats) - 1)) * grid['beat']

def start_beat_index(grid, start_bar=None):
    bars, beats = grid['bars'], grid['beats']
    if start_bar is None:
        t = next(b for b in bars if b >= 3.0)
    else:
        t = bars[start_bar]
    return min(range(len(beats)), key=lambda i: abs(beats[i] - t))

def smoothstep(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)

FREE_TURN = 0.5   # the part of its way on which a leg that kicks or taps turns
def turned(u, was, nxt):
    """How much of its turn a foot has done after part u of its way. A leg swings out straight: on the way into a kick or a touch the foot turns
    near the standing one and then goes out, and out of a kick it comes back straight and turns at the end. So a kick needs no "&" before or after
    it for the turn (the user, 2026-12-25: "the leg does rotate as the kick happens"), and two legs that kick between the partners do not sweep
    across each other. was, nxt: what the foot did last and what it is on its way to (the kinds of FootTrack.landings)."""
    if was != 'kick' and nxt in ('kick', 'touch'): return smoothstep(u / FREE_TURN)
    return smoothstep(1 - (1 - u) / FREE_TURN) if was == 'kick' and nxt != 'kick' else u

class FootTrack:
    """Landings of one foot: list of (t_land, t_release_prev, placement, via, kind). Travel happens in [t_release_prev, t_land],
    along the curve through the anchors via (the user's, in the editor). kind: None for a step, 'touch', 'kick', or 'jump' (a step
    with which the other foot lands too)."""
    def __init__(self, start_placement):
        self.landings = [(-1e9, -1e9, start_placement, [], None)]
    def index_at(self, t):
        """the last landing with t_land <= t"""
        i = 0
        for j, l in enumerate(self.landings):
            if l[0] <= t: i = j
        return i
    def placement_at(self, t):
        i = self.index_at(t); p = self.landings[i][2]
        if i + 1 < len(self.landings):   # are we travelling toward the next one?
            ntl, ntr, npl, via, kind = self.landings[i + 1]
            if t >= ntr and t < ntl:
                u = smoothstep((t - ntr) / max(1e-6, ntl - ntr))
                dh = npl[2] - p[2]   # the raw difference: the stored winding chooses the way round
                x, y = model.curve_at([p] + list(via) + [npl], u)
                return (x, y, p[2] + dh * turned(u, self.landings[i][4], kind))
        return p
    def act_at(self, t):
        """What the foot shows without weight: {'act': None | 'touch' | 'kick', 'lift', 'touch', 'line', 'ring'} as draw.draw_foot takes
        them. A kick's height grows on the way to it and goes on the way to the next landing (between two kicks it dips half way);
        a touch shows from its landing until the foot is on its way again, or until the weight comes onto it where it is. Out of a
        touch into the air the outline stays (a kick has one too) while the touch's dot fades."""
        i = self.index_at(t); tl, tr, p, _v, kind = self.landings[i]
        nxt = self.landings[i + 1] if i + 1 < len(self.landings) else None
        going = nxt is not None and t >= nxt[1]
        u = (t - nxt[1]) / max(1e-6, nxt[0] - nxt[1]) if going else 0.0
        mark = 1 - smoothstep(u / TOUCH_FADE) if going else 1.0
        air = lambda lift, line: {'act': 'kick', 'lift': lift, 'touch': mark if kind == 'touch' else 0.0, 'line': line if kind == 'touch' else lift}
        if going and nxt[4] == 'jump' and kind != 'kick':   # both feet are off the floor: drawn as a low kick is
            lift = JUMP_LIFT * math.sin(math.pi * u)
            if lift > 0.001:
                return air(lift, max(lift, mark))
        if kind == 'kick' or (going and nxt[4] == 'kick'):
            s = smoothstep(u)
            lift = 1.0 if not going else (1 - KICK_DIP * math.sin(math.pi * u) if kind == 'kick' and nxt[4] == 'kick' else (1 - s if kind == 'kick' else s))
            if lift > 0.001:
                return air(lift, 1.0)
        if kind == 'touch':
            return {'act': 'touch', 'touch': mark, 'ring': (t - tl) / RING_BEATS if t - tl < RING_BEATS else None}
        if i > 0 and kind is None and self.landings[i - 1][4] == 'touch' and tr >= tl and t - tl < RAMP:   # a step where it touched
            return {'act': 'touch', 'touch': 1 - smoothstep((t - tl) / RAMP), 'ring': None}
        return {'act': None}

KICK_DIP = 0.5        # how far a foot comes down between two kicks, of a kick's height
TOUCH_FADE = 0.35     # of its way to the next landing: by then a touch's mark is gone
RING_BEATS = 0.5      # a tap's ring spreads for this long
JUMP_LIFT = 0.6       # how high the feet are in the middle of a jump, of a kick's height
SHIFT = 0.3           # beats: the weight of a stand on both feet moving onto the standing foot, before the other one leaves
SHIFT_FRACTION = 0.2  # at most this fraction of the gap between the dancer's landings (after a jump)
TRAVEL = 1.7          # beats: the longest a foot is on its way (what two beats between landings leave it)
JUMP = 0.6            # beats: the longest a jump is in the air, and the first foot of the dance on its way

def build_tracks(comp, swing):
    """Per dancer: the foot tracks, and how the weight moves: (from, to, {'L', 'R'} after it), in order."""
    rows = {'L': [], 'F': []}   # the dancer's steps by the moment they land: one, or two (a jump)
    for s in sorted(comp['steps'], key=lambda s: s['t']):
        g = rows[s['dancer']]
        if g and abs(g[-1][0]['t'] - s['t']) < 1e-6: g[-1].append(s)
        else: g.append([s])
    # how long a landing takes to settle: the weight moves onto a step for that long, and only then the next foot leaves. What
    # lands together settles together, by the dancer whose next step comes sooner: so there is an instant at which both stand
    moment, settles = lambda t: round(t * 1e6), {}
    for mine in rows.values():
        for g, nxt in zip(mine, mine[1:] + [None]):
            k, gap = moment(g[0]['t']), nxt[0]['t'] - g[0]['t'] if nxt else 2.0
            settles[k] = min(settles.get(k, RAMP), RAMP_FRACTION * gap)
    out = {}
    for d in 'LF':
        tracks, landings = {'L': FootTrack(comp['start'][f'{d}.L']), 'R': FootTrack(comp['start'][f'{d}.R'])}, rows[d]
        shifts, on = [], {'L': 0.5, 'R': 0.5}   # before the first step: the neutral stance, weight on both feet (user 2026-10-19)
        was, settle = None, 0.0                  # the landing before, and how long it took to settle
        for g in landings:
            t = g[0]['t']; moving = {s['foot'] for s in g}; lands = {s['foot'] for s in g if model.takes_weight(s)}
            jump, under = len(lands) == 2, model.carries(g)   # under: the feet that carry the dancer afterwards
            # a foot leaves once the landing before it has settled; one that carries weight first gives it to the other
            loaded = any(on[f] > 0 for f in moving)
            shift = SHIFT if was is None else min(SHIFT, SHIFT_FRACTION * (t - was)) if loaded else 0.0
            release = t - JUMP if was is None else max(was + settle + shift, t - (JUMP if len(moving) == 2 else TRAVEL))
            leaves = t
            for s in g:
                tr = tracks[s['foot']]; prev, kind = tr.landings[-1][2], ('jump' if jump else None) if model.takes_weight(s) else s['kind']
                still = dist(prev, (s['x'], s['y'])) < 0.5 and abs(prev[2] - s['heading']) < 0.5 and not jump and 'kick' not in (kind, tr.landings[-1][4])
                away = t if still else min(release, t)   # replace: no travel (a kick or a jump on the spot does go up and down)
                tr.landings.append((t, away, (s['x'], s['y'], s['heading']), list(s.get('via') or []), kind)); leaves = min(leaves, away)
            if loaded:
                on = {f: 0.0 if f in moving else 1.0 for f in 'LR'}; shifts.append((leaves - shift, leaves, on))
            was, settle = t, settles[moment(t)]
            if lands:
                on = {f: 1.0 / len(under) if f in under else 0.0 for f in 'LR'}; shifts.append((t, t + settle, on))
        out[d] = {'tracks': tracks, 'shifts': shifts}
    return out

def weights_at(dancer_tracks, t):
    w = {'L': 0.5, 'R': 0.5}
    for t0, t1, to in dancer_tracks['shifts']:
        if t < t0: break
        u = smoothstep((t - t0) / max(1e-6, t1 - t0))
        w = {f: w[f] + (to[f] - w[f]) * u for f in 'LR'}
    return w

def hands_at(comp, t):
    hands = list(comp['start_hands'])
    for s in comp['steps']:
        if s['t'] <= t: hands = s['hands']
        else: break
    return hands

def label_at(comp, t):
    for i, e in enumerate(comp['elements']):
        if e['start'] <= t < e['start'] + e['beats']:
            return e['name'], e
    return None, None

def count_label(comp, t, swing):
    """The musical count being danced: the element's own numbering (a triple on 5&6 shows 5, 5&, 6); '&' only where a step exists."""
    el, e = label_at(comp, t)
    if e is None: return ''
    idx = comp['elements'].index(e)
    counts = [s['count'] for s in comp['steps'] if s['element'] == idx]
    base = int(str(counts[0]).rstrip('&'))
    b = t - e['start']
    k = int(math.floor(b)); frac = b - k
    n = base + k
    if frac >= e.get('and', swing) - 0.02 and f"{n}&" in counts:
        return f"{n}&"
    return str(n)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('elements', nargs='*')
    ap.add_argument('--start', default='side')
    ap.add_argument('--end', default=None, help='the version of the elements that ends in this state (when several start alike)')
    ap.add_argument('--free', default=None, choices=['L', 'R', 'LL', 'RR'], help='the feet that are free at the start: his left (and her right), his right, both left, both right')
    ap.add_argument('--track', default='hot', choices=list(TRACKS))
    ap.add_argument('--out', default=os.path.join(model.HERE, 'out', 'sequence.mp4'))
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--size', default='1280x720')
    ap.add_argument('--start-bar', type=int, default=None)
    ap.add_argument('--frames-dir', default=None, help='also write every frame as PNG here')
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--composition', default=None, help='render a named composition from compositions.json instead of element names')
    ap.add_argument('--course', default=None, help='with --composition: which course it is of, where two have one of that name ("" for the first)')
    ap.add_argument('--file', default=model.SKELETONS)
    a = ap.parse_args()
    data = model.load(a.file)
    if a.list:
        for e in data['elements']:
            print(f"{e['name']:35s} from {e['start_state']:14s} -> {e['end_state']:14s} free {model.feet_key(model.free_start(e)):2s}  {e['beats']} beats")
        return
    if a.composition:
        comp_def = model.find_composition(a.composition, course=a.course)
        if comp_def is None:
            ap.error(f'no composition named {a.composition!r} in compositions.json')
        a.elements = model.composition_sequence(comp_def)
        a.groups = model.composition_groups(comp_def)
        a.ends = model.composition_ends(comp_def)
        a.start = comp_def['start_state']
    if not a.elements:
        ap.error('give element names, --composition NAME, or --list')
    grid, mp3 = load_grid(a.track)
    swing = float(grid.get('swing', model.DEFAULT_SWING))
    ends = getattr(a, 'ends', None) or ([a.end] * len(a.elements) if a.end else None)
    comp = model.compose(data, a.elements, a.start, swing, leader_free=a.free and a.free[0], follower_free=a.free and a.free[1:] or None, groups=getattr(a, 'groups', None), ends=ends)
    for err in comp['errors']:
        print('ERROR', err)
    if comp['errors']:
        sys.exit(1)
    W, H = [int(v) for v in a.size.lower().split('x')]
    k0 = start_beat_index(grid, a.start_bar)
    t_end_beats = comp['length'] + 1.0
    t0_s = 0.0
    t_end_s = beat_seconds(grid, k0 + t_end_beats)
    track_end = float(grid.get('duration') or 0.0)
    truncated = None
    if track_end and t_end_s > track_end:
        truncated = (t_end_s, track_end)
        t_end_s = track_end
    nframes = int(math.ceil(t_end_s * a.fps))
    tracks = build_tracks(comp, swing)
    # camera: bounding box of every placement
    pts = [(s['x'], s['y']) for s in comp['steps']] + [(p[0], p[1]) for p in comp['start'].values()]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    bw, bh = max(xs) - min(xs) + 120, max(ys) - min(ys) + 120
    # feet must stay readable: at least MIN_SCALE px per cm; the camera follows the couple when the whole sequence does not fit
    scale = min(W / bw, H / bh)
    follow = False
    if scale < MIN_SCALE:
        follow, scale = True, MIN_SCALE
    scale = min(scale, MAX_SCALE)
    cx0, cy0 = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    # per-frame beat time and centroid (for the following camera, smoothed symmetrically over +-1.5 s)
    frame_beats = []
    inv = []  # seconds -> beats: invert beat_seconds by search
    beats = grid['beats']
    for f in range(nframes):
        ts = f / a.fps
        # beat index at time ts (fractional), relative to k0
        j = max(0, min(len(beats) - 2, next((i for i in range(len(beats) - 1) if beats[i + 1] > ts), len(beats) - 2)))
        b = j + (ts - beats[j]) / (beats[j + 1] - beats[j])
        frame_beats.append(b - k0)
    cents = []
    for b in frame_beats:
        ps = []
        for d in 'LF':
            for f_ in 'LR':
                p = tracks[d]['tracks'][f_].placement_at(b); ps.append((p[0], p[1]))
        cents.append((sum(p[0] for p in ps) / 4, sum(p[1] for p in ps) / 4))
    if follow:
        r = int(1.5 * a.fps)
        sm = []
        for i in range(nframes):
            lo, hi = max(0, i - r), min(nframes, i + r + 1)
            sm.append((sum(c[0] for c in cents[lo:hi]) / (hi - lo), sum(c[1] for c in cents[lo:hi]) / (hi - lo)))
        cents = sm
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if a.frames_dir: os.makedirs(a.frames_dir, exist_ok=True)
    dur = t_end_s
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(a.fps), '-i', '-',
           '-ss', '0', '-t', f'{dur:.3f}', '-i', mp3, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20',
           '-c:a', 'aac', '-b:a', '160k', '-shortest', a.out]
    errlog = open(a.out + '.ffmpeg.log', 'w', encoding='utf-8')
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=errlog)
    font = draw._font(28); small = draw._font(18); big = draw._font(64)
    broken = False
    for f in range(nframes):
        if broken:
            break
        b = frame_beats[f]
        cx, cy = cents[f] if follow else (cx0, cy0)
        view = draw.View(cx, cy, scale, W, H)
        img = Image.new('RGBA', (W, H), BG)
        d = ImageDraw.Draw(img)
        g = 50
        x0 = math.floor((cx - W / scale / 2) / g) * g
        while x0 < cx + W / scale / 2:
            p = view.px((x0, 0)); d.line([(p[0], 0), (p[0], H)], fill=(232, 229, 220)); x0 += g
        y0 = math.floor((cy - H / scale / 2) / g) * g
        while y0 < cy + H / scale / 2:
            p = view.px((0, y0)); d.line([(0, p[1]), (W, p[1])], fill=(232, 229, 220)); y0 += g
        feet = {}; weights = {}; acts = {}
        for dn in 'LF':
            for fo in 'LR':
                feet[f'{dn}.{fo}'] = tracks[dn]['tracks'][fo].placement_at(b); acts[f'{dn}.{fo}'] = tracks[dn]['tracks'][fo].act_at(b)
            weights[dn] = weights_at(tracks[dn], b)
        bodies = {'L': draw.body({'L': feet['L.L'], 'R': feet['L.R']}), 'F': draw.body({'L': feet['F.L'], 'R': feet['F.R']})}
        if draw.SHOW_BODIES:
            draw.draw_body(img, view, bodies['L'], draw.LEADER_RGB, alpha=40)
            draw.draw_body(img, view, bodies['F'], draw.FOLLOWER_RGB, alpha=40)
        for conn in (hands_at(comp, b) if draw.SHOW_HANDS else []):
            for (dn, hs, sh, hand, raised, ok) in draw.resolve_hand(conn, bodies):
                draw.draw_arm(img, view, dn, hs, sh, hand, raised, ok, alpha=230)
        # draw the travelling (weightless) feet first so landed feet sit on top
        order = sorted(feet.keys(), key=lambda k: (acts[k]['act'] == 'kick', weights[k[0]][k[2]]))   # a kicking foot is above them all
        for key in order:
            dn, fo = key.split('.')
            x, y, h = feet[key]
            draw.draw_foot(img, view, x, y, h, fo, draw.LEADER_RGB if dn == 'L' else draw.FOLLOWER_RGB, weights[dn][fo], **acts[key])
        name, e = label_at(comp, b)
        if b < 0:
            name = 'ready: ' + comp['elements'][0]['start_state'].replace('_', ' ') + ' position'
        elif name is None:
            name = 'end: ' + comp['end_state'].replace('_', ' ') + ' position'
        d = ImageDraw.Draw(img)
        d.text((24, 18), name, fill=(30, 30, 30), font=font)
        if e is not None:
            d.text((W - 24, 12), count_label(comp, b, swing), fill=(30, 30, 30), font=big, anchor='ra')
        d.text((24, H - 30), 'leader blue, follower pink; filled = the weight, outlined = a touch (dot) or a kick (shadow); the pointed toe is on the big-toe side', fill=(110, 110, 110), font=small)
        frame = img.convert('RGB')
        try:
            proc.stdin.write(frame.tobytes())
        except (BrokenPipeError, OSError):
            broken = True
        if a.frames_dir:
            frame.save(os.path.join(a.frames_dir, f'f{f:05d}.png'))
    try:
        proc.stdin.close()
    except OSError:
        pass
    proc.wait(); errlog.close()
    ff = open(a.out + '.ffmpeg.log', encoding='utf-8', errors='replace').read().strip()
    try:
        os.remove(a.out + '.ffmpeg.log')
    except OSError:
        pass
    if proc.returncode or broken:
        print(f"ffmpeg failed (exit {proc.returncode}{', pipe closed early' if broken else ''}): {ff or 'no message'}")
        sys.exit(1)
    print(f"wrote {a.out}: {nframes} frames, {dur:.1f} s, {len(comp['elements'])} elements, {comp['length']:g} beats from beat {k0} of {TRACKS[a.track]}")
    if truncated:
        print(f"NOTE: the track ends at {truncated[1]:.0f} s but the dance runs to {truncated[0]:.0f} s; the video stops where the music does. Use a longer track (Hot Swing is 5:15) for the whole thing.")

if __name__ == '__main__':
    main()
