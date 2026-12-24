"""Draws footwork as a class camera would see it: two simple figures on a wooden floor, in perspective.

Used two ways (dance/from_videos/README.md):
- side_by_side.py puts a draft next to the real video's stills, count by count, so that whoever checks it compares like with like;
- fake_class.py films the user's own elements with a pretend camera, to try the reading method on footwork whose answer is known.

World: cm, x to the leader's starting right, y to his starting front, z up (dance/model.py). A camera is
{'az': degrees, 'dist': cm, 'height': cm, 'fov': degrees, 'target': (x, y, z)}: az 0 stands in front of the leader's start and
looks back at him, 90 stands on his right, 180 behind him, 270 on his left.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import shoe
from PIL import Image, ImageDraw

LOOK = {'L': {'shirt': (52, 74, 110), 'legs': (58, 58, 66), 'shoe': (35, 30, 30), 'skin': (205, 160, 130), 'hair': (50, 38, 30)},
        'F': {'shirt': (190, 70, 80), 'legs': (120, 96, 84), 'shoe': (240, 236, 226), 'skin': (222, 180, 152), 'hair': (120, 70, 35)}}
PLANK = 12.0   # cm


class Camera:
    def __init__(self, az=0, dist=420, height=150, fov=42, target=(10, 0, 70), size=(960, 540)):
        a = math.radians(az)
        self.p = (target[0] + dist * math.sin(a), target[1] + dist * math.cos(a), height)
        self.w, self.h = size
        f = [target[i] - self.p[i] for i in range(3)]; n = math.sqrt(sum(c * c for c in f)); self.f = [c / n for c in f]
        r = (self.f[1], -self.f[0], 0.0); n = math.hypot(r[0], r[1]); self.r = (r[0] / n, r[1] / n, 0.0)
        self.u = (self.r[1] * self.f[2] - self.r[2] * self.f[1], self.r[2] * self.f[0] - self.r[0] * self.f[2],
                  self.r[0] * self.f[1] - self.r[1] * self.f[0])
        self.k = (self.w / 2) / math.tan(math.radians(fov / 2))

    def depth(self, q):
        return sum((q[i] - self.p[i]) * self.f[i] for i in range(3))

    def px(self, q):
        d = [q[i] - self.p[i] for i in range(3)]
        z = max(1.0, sum(d[i] * self.f[i] for i in range(3)))
        return (self.w / 2 + self.k * sum(d[i] * self.r[i] for i in range(3)) / z,
                self.h / 2 - self.k * sum(d[i] * self.u[i] for i in range(3)) / z)


def _shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def _dir(h):
    r = math.radians(h); return (math.sin(r), math.cos(r)), (math.cos(r), -math.sin(r))   # forward, right


def _floor(d, cam, cx, cy):
    d.rectangle([0, 0, cam.w, cam.h], fill=(222, 220, 214))
    R = 420
    x0 = math.floor((cx - R) / PLANK) * PLANK
    k = 0
    while x0 < cx + R:
        quad = [(x0, cy - R, 0), (x0 + PLANK, cy - R, 0), (x0 + PLANK, cy + R, 0), (x0, cy + R, 0)]
        if all(cam.depth(q) > 20 for q in quad):
            tone = 1.0 + 0.05 * (((int(round(x0 / PLANK)) * 7919) % 5) - 2)
            d.polygon([cam.px(q) for q in quad], fill=_shade((186, 142, 96), tone), outline=(150, 110, 72))
        x0 += PLANK; k += 1


def _box(items, cam, c, fwd, rt, half, z0, z1, col, front=None, taper=1.0):
    """a block standing on z0: half = (half width, half depth); its faces go to items, each at its own depth"""
    def corner(a, b, z, k=1.0):
        return (c[0] + a * half[0] * k * rt[0] + b * half[1] * fwd[0], c[1] + a * half[0] * k * rt[1] + b * half[1] * fwd[1], z)
    lo = {(a, b): corner(a, b, z0, taper) for a in (-1, 1) for b in (-1, 1)}
    hi = {(a, b): corner(a, b, z1) for a in (-1, 1) for b in (-1, 1)}
    faces = [((-1, 1), (1, 1), 'front'), ((-1, -1), (1, -1), 'back'), ((-1, -1), (-1, 1), 'side'), ((1, -1), (1, 1), 'side')]
    dep = cam.depth((c[0], c[1], (z0 + z1) / 2))
    for p, q, kind in faces:
        poly = [lo[p], lo[q], hi[q], hi[p]]
        colr = front if (kind == 'front' and front) else _shade(col, {'front': 1.0, 'back': 0.8, 'side': 0.9}[kind])
        items.append((dep, cam.depth(tuple(sum(v[i] for v in poly) / 4 for i in range(3))), poly, colr))
    poly = [hi[(-1, -1)], hi[(1, -1)], hi[(1, 1)], hi[(-1, 1)]]
    items.append((dep, cam.depth(tuple(sum(v[i] for v in poly) / 4 for i in range(3))), poly, _shade(col, 1.12)))


def _limb(items, cam, a, b, wa, wb, col):
    """a leg part: a flat strip facing the camera from a to b, wa and wb cm wide"""
    r = cam.r
    poly = [tuple(a[i] - r[i] * wa / 2 for i in range(3)), tuple(a[i] + r[i] * wa / 2 for i in range(3)),
            tuple(b[i] + r[i] * wb / 2 for i in range(3)), tuple(b[i] - r[i] * wb / 2 for i in range(3))]
    dep = cam.depth(tuple((a[i] + b[i]) / 2 for i in range(3)))
    items.append((dep, dep, poly, col))


def scene(feet, weights, cam, lift=None, bodies=True, centre=(20, 10)):
    """feet: {'L.L': (x, y, heading), ...}; weights: {'L': {'L': 0..1, 'R': 0..1}, 'F': ...}; lift: {'L.L': cm off the floor}"""
    img = Image.new('RGB', (cam.w * 2, cam.h * 2)); big = Camera.__new__(Camera); big.__dict__ = dict(cam.__dict__)
    big.w, big.h, big.k = cam.w * 2, cam.h * 2, cam.k * 2
    d = ImageDraw.Draw(img); lift = lift or {}
    _floor(d, big, *centre)
    items = []
    for who in 'LF':
        look = LOOK[who]; tall = 1.0 if who == 'L' else 0.93
        P = {f: feet[f'{who}.{f}'] for f in 'LR'}; w = weights[who]; tot = (w['L'] + w['R']) or 1.0
        wl = 0.25 + 0.5 * w['L'] / tot; wr = 1 - wl                       # the hips lean over the foot that carries the weight
        c = (P['L'][0] * wl + P['R'][0] * wr, P['L'][1] * wl + P['R'][1] * wr)
        dh = P['R'][2] - P['L'][2]; bh = P['L'][2] + dh * wr
        fw, rt = _dir(bh)
        for f in 'LR':
            x, y, h = P[f]; z = lift.get(f'{who}.{f}', 0.0)
            for piece in shoe.outlines(f, 5):                                 # the shoe: its sole's outline, 7 cm high
                ff, fr = _dir(h)
                ring = [(x + u * fr[0] + v * ff[0], y + u * fr[1] + v * ff[1]) for u, v in piece]
                dep = big.depth((x, y, z + 3))
                for i in range(len(ring)):
                    a, b = ring[i - 1], ring[i]
                    poly = [(a[0], a[1], z), (b[0], b[1], z), (b[0], b[1], z + 6), (a[0], a[1], z + 6)]
                    items.append((dep, big.depth(poly[0]), poly, _shade(look['shoe'], 0.82)))
                items.append((dep, dep - 6, [(p[0], p[1], z + 6) for p in ring], look['shoe']))
            if bodies:
                ff, _ = _dir(h)
                s = -1 if f == 'L' else 1
                hip = (c[0] + s * 9 * rt[0], c[1] + s * 9 * rt[1], 88 * tall)
                ank = (x - 6 * ff[0], y - 6 * ff[1], z + 8)
                bend = 6 + 12 * (1 - w[f] / tot) + 0.6 * z
                knee = ((hip[0] + ank[0]) / 2 + bend * (fw[0] + ff[0]) / 2, (hip[1] + ank[1]) / 2 + bend * (fw[1] + ff[1]) / 2, (hip[2] + ank[2]) / 2)
                _limb(items, big, ank, knee, 9, 12, look['legs']); _limb(items, big, knee, hip, 12, 17, look['legs'])
        if bodies:
            _box(items, big, c, fw, rt, (17 * tall, 10), 84 * tall, 145 * tall, look['shirt'], front=_shade(look['shirt'], 1.35), taper=0.85)
            _box(items, big, c, fw, rt, (7.5, 9), 150 * tall, 174 * tall, look['hair'], front=look['skin'])
    for _, _, poly, col in sorted(items, key=lambda it: (-it[0], -it[1])):
        d.polygon([big.px(q) for q in poly], fill=col)
    return img.resize((cam.w, cam.h), Image.LANCZOS)
