"""From where the shoes are in the stills to where they are on the floor. You (the reader) look and say where each shoe is in the
picture; this does the arithmetic of the camera, and draws the answer back onto the stills so that you can see whether it is true.

    python measure.py MARKS.json --out DIR                 # the floor, count by count: DIR/floor.json, DIR/top.png, DIR/on_*.jpg
    python measure.py MARKS.json --out DIR --draft D.json   # and a draft of the footwork, drawn on the same stills beside it

MARKS.json, the pixels being the video's own (look.py --ruler shows them along the edges of an enlarged still):

    {"event": "events/gt1", "start_state": "side", "leader_free_start": "L",          ("follower_free_start": "L" too, when both begin with the same foot)
     "counts": [{"count": "start", "t": 34.90, "marks": {"A": {"L.L": [heel_x, heel_y, toe_x, toe_y], "L.R": [...], "F.L": [...], "F.R": [...],
                                                               "L.head": [x, y], "F.head": [x, y]}}},
                {"count": "1", "t": 35.36, "lands": ["L.L", "F.R"], "marks": {"A": {...}, "B": {...}}}, ...]}

heel and toe: the back end and the tip of the shoe where it meets the floor. head: the top of the head. Leave out what cannot be
seen; one end alone is fine ([null, null, 431, 341]: the toe, the heel is hidden); add "?" as a last value when you are not sure
([412, 330, 431, 341, "?"]). "lands": the feet that come down on this count
(steps, touches); every other foot is taken to stay where it was, turning a little ("?" or a missing mark does no harm to it). One that
stands and turns on its ball by more than 30 degrees since the still before: "pivots": ["F.R"]. A foot in the air (a kick) has no place
on the floor: name it in "air": ["L.L"] and leave its mark out. When the two dancers land a count at different moments, give two stills
({"count": "3", ...}, {"count": "3 hers", ...}), each with the feet that have landed since the one before.
"floor.NAME": [x, y] is a point of the floor that never moves (the end of a plank, the foot of a column, where the curtain's corner
touches the floor), "room.NAME": [x, y] one higher up (a corner of the mirror, a lamp): the same name in every still where you see it.
Four to seven of them, near the couple if possible, tie the stills to one another. They are not optional: the phone moves in the hand
that holds it, and without them everything drifts, on pretend clips by 20 to 30 cm; with them half of the shoes come out within 2 to 5 cm.
Two views (A, B) of the same instant are used together. "t" is the event's time (view A's clock).

Result: centimetres in the couple's own frame at the start (x to the leader's right, y to his front, headings clockwise), with how
sure each number is. Marks that do not fit the rest are listed: look at them again.
"""
import argparse, json, math, os, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')   # small sums: quicker on one processor, and others are at work
import numpy as np
from scipy.optimize import least_squares
from scipy.optimize._numdiff import approx_derivative, group_columns
from scipy.sparse import csr_matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, HERE)
import model, draw, shoe, look
from PIL import Image, ImageDraw, ImageFont

FEET = ('L.L', 'L.R', 'F.L', 'F.R')
BALL = 5.0                                       # the ball of the foot, ahead of the shoe's middle: a foot turns on it
SHOE = {'L': (29.0, 1.0), 'F': (26.0, 1.2)}      # a shoe's length, and how far off that may be
TALL = {'L': (174.0, 7.0), 'F': (163.0, 7.0)}    # the top of the head above the floor, dancing
CAM_H = (145.0, 15.0)                            # a phone held up to film
FOCAL = (0.80, 0.10)                             # in widths of the picture's long side
MARK = 0.0030                                    # how far off a mark is, in long sides (2.5 px of 848)
WALK = 8.0                                       # how far the one who films moves from one count to the next
SLIP, PIVOT = 2.5, 14.0                          # a standing foot from one count to the next: cm, degrees
APART = 60.0                                     # degrees between a dancer's two feet: seldom much more


def nums(p):
    """a mark's numbers without its "?"; None where an end of the shoe is hidden"""
    return [None if x is None else float(x) for x in p if x != '?']


def rot(p, a):
    """clockwise by a radians, as headings go"""
    c, s = math.cos(a), math.sin(a); return np.array([p[0] * c + p[1] * s, -p[0] * s + p[1] * c])


class Fit:
    def __init__(self, m, base):
        self.m, self.counts = m, m['counts']; d = os.path.join(base, m['event']); self.event = look.event(d if os.path.isdir(d) else m['event'])
        self.views = sorted({v for c in self.counts for v in c['marks']}); self.n = len(self.counts)
        self.size = {v: self.event['views'][v]['size'] for v in self.views}
        self.marks = []                          # (count index, view, key, which end, u, v, sigma px)
        for k, c in enumerate(self.counts):
            for v, ms in c['marks'].items():
                s0 = MARK * max(self.size[v])
                if sum(key in FEET for key in ms) < 2 and sum(key.startswith(('floor.', 'room.')) for key in ms) < 3: continue      # one shoe does not say where the camera is
                for key, p in ms.items():
                    if key.startswith('_'): continue
                    unsure = 3.0 if p[-1] == '?' else 1.0; q = nums(p)
                    if key.startswith(('floor.', 'room.')): self.marks.append((k, v, key, 'fixed', q[0], q[1], s0 * unsure))
                    elif key.endswith('.head'): self.marks.append((k, v, key[0], 'head', q[0], q[1], 2.5 * s0 * unsure))
                    elif key in FEET and len(q) == 4:
                        if q[0] is not None: self.marks.append((k, v, key, 'heel', q[0], q[1], 1.3 * s0 * unsure))
                        if q[2] is not None: self.marks.append((k, v, key, 'toe', q[2], q[3], s0 * unsure))
                    else: sys.exit(f'count {c["count"]}, view {v}: {key} {p}: a shoe is [heel_x, heel_y, toe_x, toe_y], a head or a fixed point [x, y]')
        self.seen = {(k, key) for k, _, key, e, *_ in self.marks if e in ('heel', 'toe')}
        self.fixed = sorted({key for _, _, key, e, *_ in self.marks if e == 'fixed'}); once = {f for f in self.fixed if sum(m[2] == f for m in self.marks) < 2}
        self.marks = [m for m in self.marks if m[2] not in once]; self.fixed = [f for f in self.fixed if f not in once]      # seen in one still only: says nothing
        # where every number lives in the vector of unknowns
        i = 0; self.i_view = {}
        for v in self.views: self.i_view[v] = i; i += 2                         # log focal, height
        self.i_body = i; i += 4                                                 # his and her shoe length, his and her height
        self.i_foot = i; i += 3 * 4 * self.n                                     # ball x, y, heading (radians) per count and foot
        self.cams = [(k, v) for k, c in enumerate(self.counts) for v in self.views if any(a == k and b == v for a, b, *_ in self.marks)]
        self.i_cam = {kv: i + 5 * j for j, kv in enumerate(self.cams)}; i += 5 * len(self.cams)   # x, y, yaw, tilt, roll
        self.i_fixed = i; self.size_x = i + 3 * len(self.fixed)                  # x, y, height of the points that never move
        self.mk = np.array([k for k, *_ in self.marks]); self.mfoot = np.array([0 if e == 'fixed' else FEET.index(key) if e != 'head' else (0 if key == 'L' else 2) for _, _, key, e, *_ in self.marks])
        self.mfix = np.array([self.fixed.index(key) if e == 'fixed' else 0 for _, _, key, e, *_ in self.marks])
        self.mend = np.array([{'heel': 0, 'toe': 1, 'head': 2, 'fixed': 3}[e] for _, _, _, e, *_ in self.marks]); self.muv = np.array([[a, b] for *_, a, b, _ in self.marks])
        self.msig = np.array([s for *_, s in self.marks]); self.mcam = np.array([self.i_cam[(k, v)] for k, v, *_ in self.marks]); self.mview = np.array([self.i_view[v] for _, v, *_ in self.marks])
        self.mcen = np.array([[self.size[v][0] / 2, self.size[v][1] / 2] for _, v, *_ in self.marks]); self.mwho = np.array([0 if key[0] == 'L' else 1 for _, _, key, *_ in self.marks])

    # ---------------------------------------------------------------- the camera
    @staticmethod
    def back(u, v, f, H, tilt, cen):
        """a pixel to the floor, seen by a camera over (0, 0) that looks along +y"""
        x, y = (u - cen[0]) / f, (cen[1] - v) / f; down = math.sin(tilt) - y * math.cos(tilt)
        z = H / max(down, 0.02); return np.array([x * z, z * (math.cos(tilt) + y * math.sin(tilt))])

    def project(self, X, pts, cam, view, cen):
        """world points (n, 3) to pixels, each by its own camera (cam, view: where its numbers start in X)"""
        c = X[cam[:, None] + np.arange(5)] if np.ndim(cam) else X[cam:cam + 5][None]; f = np.exp(X[view]); H = X[np.asarray(view) + 1]
        q = np.column_stack([pts[:, 0] - c[:, 0], pts[:, 1] - c[:, 1], pts[:, 2] - H]); sa, ca, st, ct = np.sin(c[:, 2]), np.cos(c[:, 2]), np.sin(c[:, 3]), np.cos(c[:, 3])
        z = np.maximum(ct * (sa * q[:, 0] + ca * q[:, 1]) - st * q[:, 2], 20.0); x = ca * q[:, 0] - sa * q[:, 1]; y = st * (sa * q[:, 0] + ca * q[:, 1]) + ct * q[:, 2]
        u, v = f * x / z, -f * y / z; cr, sr = np.cos(c[:, 4]), np.sin(c[:, 4])
        return np.column_stack([cen[:, 0] + u * cr - v * sr, cen[:, 1] + u * sr + v * cr])

    def ends(self, X):
        """the marked points in the world"""
        F = X[self.i_foot:self.i_foot + 12 * self.n].reshape(self.n, 4, 3); b = X[self.i_body:self.i_body + 4]; L = b[self.mwho]; T = b[2 + self.mwho]
        p = F[self.mk, self.mfoot]; fw = np.column_stack([np.sin(p[:, 2]), np.cos(p[:, 2])])
        along = np.where(self.mend == 1, L / 2 - BALL, -L / 2 - BALL)[:, None]; pts = np.column_stack([p[:, :2] + along * fw, np.zeros(len(p))])
        h = self.mend == 2
        if h.any():
            mids = (F[self.mk[h], self.mfoot[h], :2] + F[self.mk[h], self.mfoot[h] + 1, :2]) / 2; pts[h] = np.column_stack([mids, T[h]])
        h = self.mend == 3
        if h.any(): pts[h] = X[self.i_fixed:].reshape(-1, 3)[self.mfix[h]]
        return pts

    # ---------------------------------------------------------------- a first guess
    def guess(self, focal=FOCAL[0], height=CAM_H[0], first=None):
        """count by count: each still is laid on the floor by what is known to stand still (the feet that did not move, the points of
        the room), starting from where the camera was before; first: the view to begin with"""
        X = np.zeros(self.size_x); X[self.i_body:self.i_body + 4] = [SHOE['L'][0], SHOE['F'][0], TALL['L'][0], TALL['F'][0]]
        for v in self.views: X[self.i_view[v]] = math.log(focal * max(self.size[v])); X[self.i_view[v] + 1] = height
        F = np.full((self.n, 4, 3), np.nan); was_cam, spot = {}, {}      # spot: the floor's own points, as soon as a still has placed them
        home = HOME(self.m['start_state'])
        for k, v in sorted(self.cams, key=lambda kv: (kv[0], kv[1] != first, kv[1])):
            ms = {key: nums(q) for key, q in self.counts[k]['marks'][v].items() if not key.startswith('_')}; f, H = math.exp(X[self.i_view[v]]), height; cen = [s / 2 for s in self.size[v]]; s0 = MARK * max(self.size[v]); tilts = []
            for d in 'LF':
                ys = [q[i] for key, q in ms.items() if key in FEET and key[0] == d for i in (1, 3) if q[i] is not None]
                if f'{d}.head' in ms and ys:
                    lo = sum(ys) / len(ys); hi = ms[f'{d}.head'][1]; tilts.append(math.atan((cen[1] - (lo - (lo - hi) * H / TALL[d][0])) / f))
            tilt = sum(tilts) / len(tilts) if tilts else (was_cam[v][3] if v in was_cam else 0.12)
            def lay(cam):                          # where a pose puts the shoes and floor points of this still
                loc = {}
                for key, q in ms.items():
                    if key in FEET:
                        heel, toe = (None if q[i] is None else rot(self.back(q[i], q[i + 1], f, H, cam[3], cen), cam[2]) + cam[:2] for i in (0, 2)); half = SHOE[key[0]][0] / 2
                        if heel is None or toe is None:      # one end is hidden: it points where it pointed before
                            i = FEET.index(key); h = F[k - 1, i, 2] if k and not np.isnan(F[k - 1, i, 2]) else home[i][2]; fw = np.array([math.sin(h), math.cos(h)])
                            loc[key] = np.array([*((heel + (half + BALL) * fw) if toe is None else (toe - (half - BALL) * fw)), h]); continue
                        a = toe - heel; h = math.atan2(a[0], a[1]); loc[key] = np.array([*((heel + toe) / 2 + BALL * np.array([math.sin(h), math.cos(h)])), h])
                    elif key.startswith('floor.'):
                        p = self.back(*q, f, H, cam[3], cen); loc[key] = rot(p * min(1.0, 1200 / max(1.0, np.hypot(*p))), cam[2]) + cam[:2]
                return loc
            # what is known: the feet of this count when the other phone showed them, else those that did not move; else all as they were
            moves = set(self.counts[k].get('lands', []) + self.counts[k].get('air', [])); same = not np.isnan(F[k]).all()
            prev = F[k] if same else (F[k - 1] if k else np.array(home)); known = {key: prev[i] for i, key in enumerate(FEET) if key in ms and not np.isnan(prev[i]).any() and (same or key not in moves)}
            if not known and not any(key in spot for key in ms): known = {key: prev[i] for i, key in enumerate(FEET) if key in ms and not np.isnan(prev[i]).any()}
            if v not in was_cam:                   # the first still of a phone: turned and shifted until its shoes lie on the known ones
                loc = lay(np.array([0.0, 0.0, 0.0, tilt])); ids = [key for key in known if key in loc]
                if not ids: continue
                A = np.array([p for i in ids for p in (loc[i][:2], loc[i][:2] - 12 * np.array([math.sin(loc[i][2]), math.cos(loc[i][2])]))]); B = np.array([p for i in ids for p in (known[i][:2], known[i][:2] - 12 * np.array([math.sin(known[i][2]), math.cos(known[i][2])]))])
                a0, b0 = A.mean(0), B.mean(0); a, b = A - a0, B - b0; turn = math.atan2((a[:, 1] * b[:, 0] - a[:, 0] * b[:, 1]).sum(), (a * b).sum()); C = b0 - rot(a0, turn); cam = np.array([C[0], C[1], turn, tilt])
            else:                                  # later ones: from the camera's last place, to where the known things are seen where they were marked
                pts, uv = [], []
                for key, w in known.items():
                    L = SHOE[key[0]][0]; fw = np.array([math.sin(w[2]), math.cos(w[2])])
                    for i, along in ((0, -L / 2 - BALL), (2, L / 2 - BALL)):
                        if ms[key][i] is not None: pts.append(w[:2] + along * fw); uv.append(ms[key][i:i + 2])
                for key in ms:
                    if key in spot: pts += [spot[key]] * 2; uv += [ms[key]] * 2
                old = was_cam[v]; cam = old.copy(); cam[3] = tilt
                if pts:
                    P = np.array(pts); UV = np.array(uv); m0, q0 = P.mean(0) - old[:2], UV.mean(0); cam[2] = math.atan2(m0[0], m0[1]) - math.atan((q0[0] - cen[0]) / f)
                    def off(c):
                        q = P - c[:2]; z = np.maximum(math.cos(c[3]) * (math.sin(c[2]) * q[:, 0] + math.cos(c[2]) * q[:, 1]) + math.sin(c[3]) * H, 20.0); x = math.cos(c[2]) * q[:, 0] - math.sin(c[2]) * q[:, 1]
                        y = math.sin(c[3]) * (math.sin(c[2]) * q[:, 0] + math.cos(c[2]) * q[:, 1]) - math.cos(c[3]) * H
                        return np.concatenate([(cen[0] + f * x / z - UV[:, 0]) / (2 * s0), (cen[1] - f * y / z - UV[:, 1]) / (2 * s0), (c[:2] - old[:2]) / WALK, [(c[3] - tilt) / 0.06]])
                    cam = least_squares(off, cam, loss='soft_l1', x_scale=[10, 10, 0.05, 0.05], max_nfev=40).x
            was_cam[v] = cam; X[self.i_cam[(k, v)]:self.i_cam[(k, v)] + 5] = [*cam, 0.0]; loc = lay(cam)
            for i, key in enumerate(FEET):
                if key in loc and np.isnan(F[k, i, 0]):
                    was = F[k - 1, i, 2] if k and not np.isnan(F[k - 1, i, 2]) else home[i][2]; F[k, i] = [*loc[key][:2], was + (loc[key][2] - was + math.pi) % (2 * math.pi) - math.pi]
            for key in loc:
                if key.startswith('floor.') and key not in spot: spot[key] = loc[key]
            for i in range(4):
                if np.isnan(F[k, i, 0]) and k and not np.isnan(F[k - 1, i, 0]): F[k, i] = F[k - 1, i]
        for k in range(self.n):                    # what no still showed: as before, or as after, or as the start position has it
            for i in range(4):
                if np.isnan(F[k, i, 0]):
                    near = [F[j, i] for j in list(range(k - 1, -1, -1)) + list(range(k + 1, self.n)) if not np.isnan(F[j, i, 0])]; F[k, i] = near[0] if near else home[i]
        X[self.i_foot:self.i_foot + 12 * self.n] = F.ravel()
        for j, name in enumerate(self.fixed):      # the floor's points as found; one higher up where the rays of its stills come together, about 6 m away
            i = self.i_fixed + 3 * j; use = np.array([m[2] == name for m in self.marks])
            if name in spot: X[i:i + 2] = spot[name]; continue
            k, v, *_, u, w, _ = next(m for m in self.marks if m[2] == name); f = math.exp(X[self.i_view[v]]); c = X[self.i_cam[(k, v)]:self.i_cam[(k, v)] + 5]; cen = [s / 2 for s in self.size[v]]; x, y = (u - cen[0]) / f, (cen[1] - w) / f
            p0 = np.array([*(rot((600 * x, 600.0), c[2]) + c[:2]), height + 600 * (y - math.tan(c[3]))]); n = int(use.sum())
            X[i:i + 3] = least_squares(lambda p: np.concatenate([((self.project(X, np.repeat(p[None], n, 0), self.mcam[use], self.mview[use], self.mcen[use]) - self.muv[use]) / 5).ravel(), (p - p0) / 300]), p0, loss='soft_l1', max_nfev=40).x
        return X

    # ---------------------------------------------------------------- everything at once
    def residuals(self, X):
        r = [((self.project(X, self.ends(X), self.mcam, self.mview, self.mcen) - self.muv) / self.msig[:, None])]
        r[0][self.mend == 2, 0] *= 0.15            # a head is not over the feet: only its height in the picture counts
        out = [r[0].ravel()]; F = X[self.i_foot:self.i_foot + 12 * self.n].reshape(self.n, 4, 3); b = X[self.i_body:self.i_body + 4]
        out.append([(b[0] - SHOE['L'][0]) / SHOE['L'][1], (b[1] - SHOE['F'][0]) / SHOE['F'][1], (b[2] - TALL['L'][0]) / TALL['L'][1], (b[3] - TALL['F'][0]) / TALL['F'][1]])
        for v in self.views: out.append([(X[self.i_view[v]] - math.log(FOCAL[0] * max(self.size[v]))) / FOCAL[1], (X[self.i_view[v] + 1] - CAM_H[0]) / CAM_H[1]])
        last = {}
        for k, v in self.cams:
            c = X[self.i_cam[(k, v)]:self.i_cam[(k, v)] + 5]; out.append([c[4] / math.radians(2.0), (c[3] - 0.15) / 0.2])   # held level, a little downwards
            if v in last: out.append((c[:2] - last[v][1]) / (WALK * math.sqrt(max(1, k - last[v][0]))))
            last[v] = (k, c[:2])
        soft = lambda q: q * np.sqrt(2 / (1 + np.sqrt(1 + q * q)))      # grows like the root: a real turn may be large
        for k in range(1, self.n):
            c = self.counts[k]; free = set(c.get('lands', []) + c.get('air', [])); turn = set(c.get('pivots', []))
            for i, key in enumerate(FEET):
                d = F[k, i] - F[k - 1, i]; loose = 1.0 if key not in free else (0.02 if (k, key) in self.seen else 0.1)
                out.append(d[:2] / SLIP * loose); out.append([soft(d[2] / math.radians(PIVOT)) * (0.1 if key in turn else loose)])
            for i in (0, 2): out.append([soft((F[k, i, 2] - F[k, i + 1, 2]) / math.radians(APART))])
        for j, name in enumerate(self.fixed):
            p = X[self.i_fixed + 3 * j:self.i_fixed + 3 * j + 3]; out.append([p[2] / (0.5 if name.startswith('floor.') else 400.0)])
        for i, key in enumerate(FEET):             # the start position is only a hint: real dancers stand further apart
            h = HOME(self.m['start_state'])[i]; out.append((F[0, i] - h) * np.array([1 / 25, 1 / 25, 1 / math.radians(25)]))
        return np.concatenate([np.ravel(x) for x in out])

    def solve(self):
        starts = [self.guess(f, h, v) for v in self.views for f, h in ((0.80, 145), (0.72, 152), (0.90, 138), (0.80, 128))]; X0 = starts[0]
        # most numbers touch only a few of the misses: the slopes are found many at a time
        X1 = X0 + np.random.default_rng(1).normal(0, 0.01, len(X0)); touch = csr_matrix(approx_derivative(self.residuals, X1, method='2-point') != 0); groups = group_columns(touch)
        slopes = lambda X: approx_derivative(self.residuals, X, method='2-point', sparsity=(touch, groups)).toarray()
        n = 2 * len(self.marks)
        def forgiving(z, scale):                   # a mark may be plainly wrong and then counts little; what is known of feet and cameras always counts
            rho = np.vstack([z, np.ones_like(z), np.zeros_like(z)]); q = z[:n] / scale; rho[0, :n] = scale * np.log1p(q); rho[1, :n] = 1 / (1 + q); rho[2, :n] = -1 / (scale * (1 + q) ** 2)
            return rho
        go = lambda x, forgive, n: least_squares(self.residuals, x, jac=slopes, loss=lambda z: forgiving(z, forgive), x_scale='jac', max_nfev=n)
        # from several first guesses, because a wrong one can end in a wrong answer: the best two are worked out to the end
        tries = sorted((go(x, 25.0, 30) for x in starts), key=lambda r: r.cost)[:2]
        r = min((go(q.x, 4.0, 80) for q in tries), key=lambda r: r.cost); self.X = r.x; self.cost = r.cost
        J = r.jac; self.cov = np.linalg.pinv(J.T @ J, rcond=1e-12); return self

    # ---------------------------------------------------------------- the answer, in the couple's frame at the start
    def floor(self):
        F = self.X[self.i_foot:self.i_foot + 12 * self.n].reshape(self.n, 4, 3); rows = []
        def feet(k): return {key: (F[k, i, 0] - BALL * math.sin(F[k, i, 2]), F[k, i, 1] - BALL * math.cos(F[k, i, 2]), math.degrees(F[k, i, 2])) for i, key in enumerate(FEET)}
        free = self.m.get('leader_free_start', 'L'); hers = self.m.get('follower_free_start') or ('R' if free == 'L' else 'L'); w = ['L.' + ('R' if free == 'L' else 'L'), 'F.' + ('R' if hers == 'L' else 'L')]; home = model.state_feet({'states': STATES}, self.m['start_state'])
        self.frame = model.couple_frame(home, feet(0), model.Frame(0, 0, 0), w); self.home = home
        a = math.radians(self.frame.h); full = 2 * math.pi
        for k in range(self.n):                    # which way round: a foot that moved is within half a turn of the dancer's other foot, one that stood of itself before
            c = self.counts[k]; free = set(c.get('lands', []) + c.get('air', [])); now = [FEET[i] in free or not k for i in range(4)]
            for i in sorted(range(4), key=lambda i: now[i]):
                o = i ^ 1; near = (F[k - 1, i, 2] if k else 0.0) if not now[i] or now[o] else F[k, o, 2]; F[k, i, 2] += full * round((near - F[k, i, 2]) / full)
        for k, c in enumerate(self.counts):
            row = {'count': c['count'], 't': c['t'], 'lands': c.get('lands', []), 'air': c.get('air', []), 'feet': {}}
            for i, key in enumerate(FEET):
                x, y, h = feet(k)[key]; p = rot((x - self.frame.x, y - self.frame.y), -a); j = self.i_foot + 12 * k + 3 * i
                sd = np.sqrt(np.maximum(0, np.diag(self.cov)[j:j + 3])); row['feet'][key] = {'x': round(p[0], 1), 'y': round(p[1], 1), 'heading': round(h - self.frame.h), 'cm': round(float(max(sd[:2])), 1), 'deg': round(math.degrees(sd[2])), 'seen': (k, key) in self.seen}
            rows.append(row)
        return rows

    def misses(self):
        return np.hypot(*(self.project(self.X, self.ends(self.X), self.mcam, self.mview, self.mcen) - self.muv).T)

    # ---------------------------------------------------------------- the pictures
    def outline(self, k, v, feet, which=None):
        """shoes at placements in the couple's frame, as pixels of count k's still: {key: [polygons]}"""
        out = {}; cam, view = self.i_cam[(k, v)], self.i_view[v]; cen = np.array([[s / 2 for s in self.size[v]]]); a = math.radians(self.frame.h)
        for key, (x, y, h) in feet.items():
            if which and key not in which: continue
            L = self.X[self.i_body + (0 if key[0] == 'L' else 1)] / 26.0; hh = math.radians(h) + a; o = rot((x, y), a) + np.array([self.frame.x, self.frame.y]); polys = []
            for piece in shoe.outlines(key[2], 6):
                pts = np.array([[o[0] + (u * math.cos(hh) + w * math.sin(hh)) * L, o[1] + (-u * math.sin(hh) + w * math.cos(hh)) * L, 0.0] for u, w in piece])
                polys.append(self.project(self.X, pts, np.full(len(pts), cam), np.full(len(pts), view), np.repeat(cen, len(pts), 0)))
            out[key] = polys
        return out


def HOME(state):
    h = model.state_feet({'states': STATES}, state)
    return [np.array([h[k][0] + BALL * math.sin(math.radians(h[k][2])), h[k][1] + BALL * math.cos(math.radians(h[k][2])), math.radians(h[k][2])]) for k in FEET]


STATES = json.load(open(os.path.join(HERE, 'states.json'), encoding='utf-8')) if os.path.exists(os.path.join(HERE, 'states.json')) else json.load(open(os.path.join(model.SKELETONS, model.STATES_FILE), encoding='utf-8'))['states']
COL = {'L': (40, 120, 255), 'F': (255, 60, 170)}


def draft_feet(path, counts):
    """a draft's four feet at every count of the marks: {count index: {key: placement}}"""
    e = json.load(open(path, encoding='utf-8')); feet = dict(model.state_feet({'states': STATES}, e['start_state'])); by = {}
    for s in e['steps']: by.setdefault(s['count'], []).append(s)
    out = {}; order = sorted(by, key=model.count_time); done = 0
    for k, c in enumerate(counts):
        if c['count'] != 'start':
            while done < len(order) and model.count_time(order[done]) <= model.count_time(c['count'].split()[0]) + 1e-6:
                for s in by[order[done]]: feet[f"{s['dancer']}.{s['foot']}"] = (s['x'], s['y'], s['heading'])
                done += 1
        out[k] = dict(feet)
    return out


def stills(fit, rows, out, draft):
    font = ImageFont.load_default(20); made = []
    for v in fit.views:
        ks = [k for k, w in fit.cams if w == v]; W, H = fit.size[v]
        for part in range(0, len(ks), 4):
            tiles = []
            for k in ks[part:part + 4]:
                im = look.frame(fit.event['views'][v], fit.counts[k]['t'], os.path.join(out, 'tmp.png'))
                if im is None: continue
                mine = fit.outline(k, v, {key: (f['x'], f['y'], f['heading']) for key, f in rows[k]['feet'].items() if key not in rows[k]['air']}); theirs = fit.outline(k, v, draft[k]) if draft else {}
                pts = np.concatenate([p for q in mine.values() for p in q]); x0, y0 = pts.min(0) - 28; x1, y1 = pts.max(0) + 28; w = max(x1 - x0, (y1 - y0) * 1.5, 150); h = w / 1.5; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                x0, y0 = min(max(0, cx - w / 2), max(0, W - w)), min(max(0, cy - h / 2), max(0, H - h)); z = 990 / w
                t = im.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((990, 660), Image.LANCZOS); x0, y0 = int(x0), int(y0); d = ImageDraw.Draw(t); at = lambda p: ((p[0] - x0) * z, (p[1] - y0) * z)
                for key, q in mine.items():
                    for p in q: d.line([at(a) for a in p] + [at(p[0])], fill=COL[key[0]] if rows[k]['feet'][key]['seen'] else tuple(c // 2 + 60 for c in COL[key[0]]), width=3)
                for key, q in theirs.items():
                    for p in q: d.line([at(a) for a in p] + [at(p[0])], fill=(255, 220, 0) if key[0] == 'L' else (120, 255, 120), width=3)
                for key, p in fit.counts[k]['marks'][v].items():
                    if key not in FEET: continue
                    a, b = (None if p[i] is None else at(p[i:i + 2]) for i in (0, 2)); kw = dict(fill=(255, 255, 255), width=2)
                    if a: d.ellipse([a[0] - 4, a[1] - 4, a[0] + 4, a[1] + 4], outline=(255, 255, 255), width=2)
                    if b: d.line([b[0] - 6, b[1], b[0] + 6, b[1]], **kw); d.line([b[0], b[1] - 6, b[0], b[1] + 6], **kw)
                    c = b or a; d.text((c[0] + 6, c[1] - 24), key, fill=(255, 255, 255), font=font, stroke_width=2, stroke_fill=(0, 0, 0))
                c = Image.new('RGB', (990, 690), (20, 20, 20)); c.paste(t, (0, 30)); ImageDraw.Draw(c).text((5, 4), f"count {rows[k]['count']}  view {v}  {fit.counts[k]['t']:.2f} s   blue/pink: measured" + ('   yellow/green: the draft' if draft else ''), fill=(255, 235, 120), font=font); tiles.append(c)
            if not tiles: continue
            sh = Image.new('RGB', (1000 * min(2, len(tiles)), 700 * ((len(tiles) + 1) // 2)))
            for i, c in enumerate(tiles): sh.paste(c, ((i % 2) * 1000, (i // 2) * 700))
            f = os.path.join(out, f'on_{v}_{part // 4 + 1:02d}.jpg'); sh.save(f, quality=90); made.append(f)
    return made


def top(rows, out, draft, title):
    """from above, the camera's distances kept: filled = measured, the feet that land on the count with a dark edge; outlines = the draft"""
    allp = [(f['x'], f['y']) for r in rows for f in r['feet'].values()] + ([(p[0], p[1]) for k in draft for p in draft[k].values()] if draft else [])
    x0, x1 = min(p[0] for p in allp) - 25, max(p[0] for p in allp) + 25; y0, y1 = min(p[1] for p in allp) - 25, max(p[1] for p in allp) + 25; span = max(x1 - x0, y1 - y0, 120)
    P = 330; cols = min(5, len(rows)); sheet = Image.new('RGB', (cols * (P + 6), ((len(rows) + cols - 1) // cols) * (P + 32) + 30), (255, 255, 255)); font = ImageFont.load_default(17); ImageDraw.Draw(sheet).text((6, 5), title, fill=(0, 0, 0), font=font)
    for k, r in enumerate(rows):
        im = Image.new('RGBA', (P, P), (255, 255, 255, 255)); view = draw.View((x0 + x1) / 2, (y0 + y1) / 2, P / span, P, P); d = ImageDraw.Draw(im)
        g = math.floor((x0 - span) / 50) * 50
        while g < x1 + span: a = view.px((g, 0))[0]; d.line([(a, 0), (a, P)], fill=(225, 225, 225)); g += 50
        g = math.floor((y0 - span) / 50) * 50
        while g < y1 + span: a = view.px((0, g))[1]; d.line([(0, a), (P, a)], fill=(225, 225, 225)); g += 50
        for key, f in r['feet'].items(): draw.draw_foot(im, view, f['x'], f['y'], f['heading'], key[2], COL[key[0]], 0.75 if key not in r['air'] else 0.15, outline=(0, 0, 0) if key in r['lands'] else None)
        if draft:
            d = ImageDraw.Draw(im)
            for key, p in draft[k].items():
                for poly in draw.foot_polygons(p[0], p[1], p[2], key[2]): q = [view.px(a) for a in poly]; d.line(q + [q[0]], fill=(200, 150, 0) if key[0] == 'L' else (0, 160, 60), width=2)
        x, y = (k % cols) * (P + 6), 30 + (k // cols) * (P + 32); sheet.paste(im.convert('RGB'), (x, y + 24)); ImageDraw.Draw(sheet).text((x + 5, y + 3), f"count {r['count']}", fill=(0, 0, 0), font=font)
    f = os.path.join(out, 'top.png'); sheet.save(f); return f


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('marks'); ap.add_argument('--out', required=True); ap.add_argument('--draft'); ap.add_argument('--quiet', action='store_true'); o = ap.parse_args()
    m = json.load(open(o.marks, encoding='utf-8')); os.makedirs(o.out, exist_ok=True); fit = Fit(m, os.path.dirname(os.path.abspath(o.marks))).solve(); rows = fit.floor(); draft = draft_feet(o.draft, fit.counts) if o.draft else None
    err = fit.misses(); shoes = fit.mend < 2; fixed = fit.mend == 3
    print(f"{int(shoes.sum()) // 2} shoes marked in {len(fit.cams)} stills; a mark is {np.median(err[shoes]):.1f} px from where the answer puts it (half of them nearer)" + (f"; {len(fit.fixed)} points of the room, {np.median(err[fixed]):.1f} px" if fixed.any() else '; no points of the room (floor.NAME, room.NAME): they would make this more exact'))
    for v in fit.views: print(f"  view {v}: the camera {fit.X[fit.i_view[v] + 1]:.0f} cm up, {math.hypot(*(fit.X[[fit.i_cam[c] for c in fit.cams if c[1] == v][0]:][:2] - np.mean(fit.X[fit.i_foot:fit.i_foot + 12].reshape(4, 3)[:, :2], 0))):.0f} cm away; the picture {fit.size[v][0]} x {fit.size[v][1]}, focal {math.exp(fit.X[fit.i_view[v]]) / max(fit.size[v]):.2f}")
    bad = [(e / s, k, v, key, end, e) for e, s, (k, v, key, end, *_) in zip(err, fit.msig, fit.marks) if end != 'head' and e / s > 3]
    for q, k, v, key, end, e in sorted(bad, reverse=True)[:12]: print(f"  look again: count {fit.counts[k]['count']} view {v} {key} {end}: {e:.0f} px off the rest")
    print('\ncm and degrees in the couple\'s frame at the start; * lands on this count, ~ not seen in any still (taken from the counts around it), (±) how sure')
    print('count   ' + ''.join(f'{k:>30}' for k in FEET))
    for r in rows:
        print(f"{r['count']:<6}" + ''.join(f"{('*' if key in r['lands'] else 'air' if key in r['air'] else '') + ('' if f['seen'] else '~'):>4}{f['x']:7.0f},{f['y']:5.0f},{f['heading']:5d}° ±{f['cm']:<3.0f}" for key, f in r['feet'].items()))
    json.dump({'counts': rows}, open(os.path.join(o.out, 'floor.json'), 'w', encoding='utf-8'), indent=1)
    if draft:
        far = [(math.hypot(r['feet'][k]['x'] - draft[i][k][0], r['feet'][k]['y'] - draft[i][k][1]), abs(model.norm_angle(r['feet'][k]['heading'] - draft[i][k][2])), r['count'], k) for i, r in enumerate(rows) for k in r['lands']]
        if far: print('\nthe draft against the measured feet that land:', f"{np.median([a for a, *_ in far]):.0f} cm and {np.median([b for _, b, *_ in far]):.0f} degrees in the middle;", 'furthest:', '; '.join(f'count {c} {k} {a:.0f} cm {b:.0f}°' for a, b, c, k in sorted(far, reverse=True)[:5]))
    made = [] if o.quiet else [top(rows, o.out, draft, os.path.basename(o.marks) + ': from above, the leader\'s front at the start is up; a square is 50 cm')] + stills(fit, rows, o.out, draft)
    for f in made: print(f)


if __name__ == '__main__':
    main()
