"""Drawing helpers shared by the storyboard (check.py) and the video renderer (render.py). PIL only."""
import math
from PIL import Image, ImageDraw, ImageFont
from model import fwd, right, add, dist, SHOULDER_HALF, ARM_MAX, BODY_DIAM, FOOT_DIAM
import shoe

LEADER_RGB = (46, 110, 230)
FOLLOWER_RGB = (235, 80, 160)
GREY = (120, 120, 120)
FOOT_LEN = shoe.LENGTH            # cm, the shoe from heel to toe
# not drawn for now (user 2026-10-19): the body circle with its heading line, and the arms (hands are a research project
# of their own). The hand data and the reach check (a warning) stay; set these to True to see them again.
SHOW_BODIES = False
SHOW_HANDS = False

def _font(size):
    for name in ('arial.ttf', 'DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()

class View:
    """Maps world cm -> pixels. y up in the world, down on screen."""
    def __init__(self, cx, cy, scale, w, h):
        self.cx, self.cy, self.scale, self.w, self.h = cx, cy, scale, w, h
    def px(self, p):
        return (self.w / 2 + (p[0] - self.cx) * self.scale, self.h / 2 - (p[1] - self.cy) * self.scale)

def foot_polygons(x, y, heading, side, grow=1.0):
    """The shoe sole of a foot (shoe.py: the front sole and the heel, as two polygons), in world cm. Its pointed toe shows
    where the foot faces; the big-toe side tells left from right (user 2026-10-19: the same shoes as the app).
    grow: how much bigger it is drawn, about its middle (a foot in the air is nearer to the eye)."""
    f = fwd(heading); r = right(heading)
    return [[(x + (u * r[0] + v * f[0]) * grow, y + (u * r[1] + v * f[1]) * grow) for u, v in piece] for piece in shoe.outlines(side)]

def _blend(img, pts, draw_fn, pad=6):
    """Draw translucent shapes through a layer the size of their bounding box (not the whole frame) and composite it.
    draw_fn(d, ox, oy) draws on the layer with coordinates shifted by (-ox, -oy)."""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0 = max(0, int(min(xs)) - pad); y0 = max(0, int(min(ys)) - pad)
    x1 = min(img.width, int(max(xs)) + pad + 1); y1 = min(img.height, int(max(ys)) + pad + 1)
    if x1 <= x0 or y1 <= y0:
        return
    layer = Image.new('RGBA', (x1 - x0, y1 - y0), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer), x0, y0)
    img.alpha_composite(layer, dest=(x0, y0))

# How a foot that carries no weight shows what it does (user 2026-12-24: the Charleston's touches and kicks). A filled shoe
# carries the weight, so neither of these is filled. A touch: the shoe's outline in the dancer's colour, with a dot under the
# ball of the foot, where it touches the floor; while it plays a ring spreads from the dot. A kick: a white shoe with the
# outline, a little bigger and with its shadow beside it, because it is above the floor. The same numbers are in the editor
# (index.html) and in the app (Floor.kt, FeetPainter); change all three together. All in cm of floor.
ACT_LINE = 0.9        # the outline
BALL_V, BALL_R = 5.0, 1.7   # the dot: how far before the foot's middle, and its radius
RING_R = 9.0          # how far a tap's ring spreads
KICK_GROW = 0.22      # a kicking foot is drawn this much bigger at its full height
KICK_SHADOW = 3.4     # and its shadow lies this far to the right and down
SHADOW_ALPHA = 0.38
AA = 3                # these are drawn this many times bigger and scaled down, so that thin lines are smooth

def _smooth(img, pts, draw_fn, pad):
    """as _blend, with smooth edges: draw_fn(d, to) draws AA times bigger; to(p) turns a pixel place into the layer's"""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0 = max(0, int(min(xs) - pad)); y0 = max(0, int(min(ys) - pad)); x1 = min(img.width, int(max(xs) + pad) + 1); y1 = min(img.height, int(max(ys) + pad) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    layer = Image.new('RGBA', ((x1 - x0) * AA, (y1 - y0) * AA), (255, 255, 255, 0))
    draw_fn(ImageDraw.Draw(layer), lambda p: ((p[0] - x0) * AA, (p[1] - y0) * AA))
    # scaled down with the colours weighed by their opacity, so that the edges do not turn pale
    img.alpha_composite(layer.convert('RGBa').resize((x1 - x0, y1 - y0), Image.BOX).convert('RGBA'), dest=(x0, y0))

def draw_foot(img, view, x, y, heading, side, rgb, weight, outline=None, act=None, lift=1.0, touch=None, line=None, ring=None):
    """A shoe: grey base at 0.2 under the colour at opacity = weight (user Q7). No arrow or letter, as in the app.
    act: None, 'touch' or 'kick', what the foot does without weight; lift: how high a kick is, 0 .. 1; touch: how plainly a
    touch shows, 0 .. 1 (under a kick: what is left of the touch before it); line: how plain a kick's outline is (as its height, when
    not given); ring: how far a tap's ring has spread, 0 .. 1, or None. outline: a colour drawn round the shoe on top of it all."""
    lift = max(0.0, min(1.0, lift)) if act == 'kick' else 0.0
    px = view.scale; f = fwd(heading); ball = view.px((x + f[0] * BALL_V, y + f[1] * BALL_V)); w = max(1.2, ACT_LINE * px)
    if touch is None:
        touch = 1.0 if act == 'touch' else 0.0
    def circle(d, to, r, **kw):
        q = to(ball); d.ellipse([q[0] - r * AA, q[1] - r * AA, q[0] + r * AA, q[1] + r * AA], **kw)
    ends = lambda r: [(ball[0] - r, ball[1] - r), (ball[0] + r, ball[1] + r)]
    if lift > 0.001:
        off = KICK_SHADOW * lift * px
        shadow = [[(a + off, b + off) for a, b in map(view.px, piece)] for piece in foot_polygons(x, y, heading, side, 1 + KICK_GROW / 2 * lift)]
        shoe_ = [[view.px(p) for p in piece] for piece in foot_polygons(x, y, heading, side, 1 + KICK_GROW * lift)]
        grey = GREY + (int(255 * (0.2 + (SHADOW_ALPHA - 0.2) * lift)),); a = int(255 * lift); la = int(255 * (lift if line is None else line))
        _smooth(img, sum(shadow, []), lambda d, to: [d.polygon([to(p) for p in piece], fill=grey) for piece in shadow], 2)
        _smooth(img, sum(shoe_, []), lambda d, to: [d.polygon([to(p) for p in piece], fill=(255, 255, 255, a)) for piece in shoe_], 2)
        _smooth(img, sum(shoe_, []), lambda d, to: [d.line([to(p) for p in piece + piece[:2]], fill=rgb + (la,), width=round(w * AA), joint='curve') for piece in shoe_], w + 2)
        if touch > 0:
            _smooth(img, ends(BALL_R * px), lambda d, to: circle(d, to, BALL_R * px, fill=rgb + (int(255 * touch),)), 2)
        for poly in shoe_ if outline else []:
            ImageDraw.Draw(img).polygon(poly, outline=outline)
        return
    pieces = [[view.px(p) for p in piece] for piece in foot_polygons(x, y, heading, side)]
    for poly in pieces:
        _blend(img, poly, lambda d, ox, oy: d.polygon([(px_ - ox, py_ - oy) for px_, py_ in poly], fill=GREY + (int(255 * 0.2),)))
        if weight > 0.001:
            _blend(img, poly, lambda d, ox, oy: d.polygon([(px_ - ox, py_ - oy) for px_, py_ in poly], fill=rgb + (int(255 * max(0.0, min(1.0, weight))),)))
    if act == 'touch':
        a = int(255 * max(0.0, min(1.0, touch)))
        if a > 0:
            _smooth(img, sum(pieces, []), lambda d, to: ([d.line([to(p) for p in piece + piece[:2]], fill=rgb + (a,), width=round(w * AA), joint='curve') for piece in pieces],
                                                         circle(d, to, BALL_R * px, fill=rgb + (a,))), w + 2)
        if ring is not None and 0 <= ring < 1:
            r = (BALL_R + (RING_R - BALL_R) * ring) * px
            _smooth(img, ends(r), lambda d, to: circle(d, to, r, outline=rgb + (int(255 * 0.75 * (1 - ring)),), width=round(w * AA)), w + 2)
    for poly in pieces if outline else []:
        ImageDraw.Draw(img).polygon(poly, outline=outline)

def body(feet, weights=None):
    """Body centre and heading from the two feet (dict 'L','R' -> (x,y,h))."""
    (lx, ly, lh), (rx, ry, rh) = feet['L'], feet['R']
    cx, cy = (lx + rx) / 2, (ly + ry) / 2
    # circular mean of the two headings
    sx = math.sin(math.radians(lh)) + math.sin(math.radians(rh))
    sy = math.cos(math.radians(lh)) + math.cos(math.radians(rh))
    h = math.degrees(math.atan2(sx, sy)) if (abs(sx) + abs(sy)) > 1e-9 else lh
    return (cx, cy, h)

def shoulder(b, side):
    cx, cy, h = b
    return add((cx, cy), right(h), SHOULDER_HALF if side == 'R' else -SHOULDER_HALF)

def body_point(b, which):
    cx, cy, h = b
    if which == 'back':
        return add((cx, cy), fwd(h), -8.0)
    if which == 'lshoulder':
        return shoulder(b, 'L')
    if which == 'rshoulder':
        return shoulder(b, 'R')
    if which == 'lhip':
        return add((cx, cy), right(h), -12.0)
    if which == 'rhip':
        return add((cx, cy), right(h), 12.0)
    raise ValueError(which)

def resolve_hand(conn, bodies):
    """conn like 'LL-FR', 'LR-back', 'LL-FR^F' (joined hands raised, the follower passes under them; '^L' = the leader does).
    Returns a list of arms: (dancer, hand side, shoulder point, hand point, raised, ok)."""
    raised = '^' in conn
    under = conn.split('^')[1] if raised and len(conn.split('^')[1]) == 1 else None
    c = conn.split('^')[0]
    owner, target = c.split('-')
    d1, h1 = owner[0], owner[1]
    b1 = bodies[d1]
    s1 = shoulder(b1, h1)
    arms = []
    if len(target) == 2 and target[0] in 'LF':
        d2, h2 = target[0], target[1]
        s2 = shoulder(bodies[d2], h2)
        if under in ('L', 'F'):
            # the joined hands are above the head of the dancer who goes under them
            bu = bodies[under]
            hand = (bu[0], bu[1])
        else:
            hand = ((s1[0] + s2[0]) / 2, (s1[1] + s2[1]) / 2)
        ok = dist(s1, hand) <= ARM_MAX and dist(s2, hand) <= ARM_MAX
        arms.append((d1, h1, s1, hand, raised, ok))
        arms.append((d2, h2, s2, hand, raised, ok))
    else:
        d2 = 'F' if d1 == 'L' else 'L'
        hand = body_point(bodies[d2], target)
        ok = dist(s1, hand) <= ARM_MAX
        arms.append((d1, h1, s1, hand, raised, ok))
    return arms

def elbow(sh, hand, side_sign):
    """Upper arm and forearm have a maximum length (ARM_MAX/2 each) but no minimum (user): the elbow sits a little
    outside the shoulder->hand line (side_sign: +1 = to the right of that line), never so far that a segment exceeds its max."""
    half = ARM_MAX / 2
    d = dist(sh, hand)
    mx, my = (sh[0] + hand[0]) / 2, (sh[1] + hand[1]) / 2
    if d < 1e-6:
        return (mx, my)
    limit = math.sqrt(max(0.0, half * half - (d / 2) ** 2))
    off = min(0.22 * d + 4.0, limit)
    ux, uy = (hand[0] - sh[0]) / d, (hand[1] - sh[1]) / d
    nx, ny = uy * side_sign, -ux * side_sign
    return (mx + nx * off, my + ny * off)

def draw_arm(img, view, dancer, hand_side, sh, hand, raised, ok, alpha=255):
    rgb = LEADER_RGB if dancer == 'L' else FOLLOWER_RGB
    col = (rgb if ok else (220, 30, 30)) + (alpha if not raised else int(alpha * 0.55),)
    el = elbow(sh, hand, 1 if hand_side == 'R' else -1)
    w = max(2, int(view.scale * 2.0))
    r = max(2, int(view.scale * 2.2))
    a, b, c = view.px(sh), view.px(el), view.px(hand)
    def arm(d, ox, oy):
        d.line([(a[0] - ox, a[1] - oy), (b[0] - ox, b[1] - oy)], fill=col, width=w)
        d.line([(b[0] - ox, b[1] - oy), (c[0] - ox, c[1] - oy)], fill=col, width=w)
        d.ellipse([c[0] - ox - r, c[1] - oy - r, c[0] - ox + r, c[1] - oy + r], fill=col)
    _blend(img, [a, b, c], arm, pad=w + r + 2)

def draw_body(img, view, b, rgb, alpha=60):
    cx, cy, h = b
    r = BODY_DIAM / 2 * view.scale
    p = view.px((cx, cy))
    tip = view.px(add((cx, cy), fwd(h), BODY_DIAM / 2 + 6))
    lw = max(1, int(view.scale))
    def body_(d, ox, oy):
        d.ellipse([p[0] - ox - r, p[1] - oy - r, p[0] - ox + r, p[1] - oy + r], fill=rgb + (alpha,), outline=rgb + (140,))
        d.line([(p[0] - ox, p[1] - oy), (tip[0] - ox, tip[1] - oy)], fill=rgb + (160,), width=lw)
    _blend(img, [(p[0] - r, p[1] - r), (p[0] + r, p[1] + r), tip], body_, pad=lw + 2)
