"""A class video beside the footwork that was read from it, moving in step with each other, to judge the drafts by eye.

    python dance/from_videos/beside.py EVENT ROUTINE.json --out OUT.mp4 [--slow 0.5] [--fps 25]
    python dance/from_videos/beside.py EVENT ROUTINE.json --still 7.1,8.4 --out DIR       (pictures of single moments instead)

EVENT is the folder with the videos of one dance (A.mp4 ..., event.json: how many seconds each phone started after the first).
ROUTINE.json says what is danced when (dance/from_videos/drafts/<dance>/routine.json); the drafts, one element per file as in
dance/skeletons/elements, lie beside it and in the folders of the other dances:

    {"title": "...", "view": "A", "passages": [{"start_state": "side", "free": "L", "figures": [
        {"name": "send out", "end": "facing", "beats": 6, "times": {"start": 13.6, "1": 14.0, "2": 14.3, "3": ..., "3&": ...}, "faces": 90}, ...]}]}

times: the second (on the first phone's clock) at which each count lands; between them the footwork moves evenly.
faces: where the leader looks in the picture when the figure starts: 0 away from the camera, 90 to the right of the picture, 180 to
the camera, 270 to the left. The floor is drawn as seen from above from where the phone is: up is away from it. It is turned
again at the start of a figure when what is drawn has drifted more than 40 degrees from the video.
The whole dance runs once at full speed and then once slowly (--slow 0: only once).
The videos show people: neither they nor what this makes of them go into the repository.
"""
import argparse, glob, json, math, os, statistics, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import model, courses, draw, render, positions, beat
from PIL import Image, ImageDraw

SWING = 0.67
INK, DIM, LINE, PAPER, DARK = (40, 38, 34), (120, 115, 105), (232, 229, 220), (248, 246, 240), (24, 24, 26)

def load_data(folder):
    """what a dance of this folder is made of: the drafts of its course (a folder with a routine.json is a dance), then the user's own elements, as
    its course finds them, without any that has a draft here of the same name, start, feet and ending; the positions with the proposed ones"""
    top = os.path.dirname(os.path.abspath(folder)); read = lambda f: json.load(open(f, encoding='utf-8')); drafts, have = [], set()
    mine = os.path.join(os.path.abspath(folder), 'routine.json'); course = read(mine).get('course') if os.path.exists(mine) else None
    for r in sorted(glob.glob(os.path.join(top, '*', 'routine.json'))):
        if course and read(r).get('course') not in (None, course): continue
        for f in sorted(glob.glob(os.path.join(os.path.dirname(r), '*.json'))):
            if f != r: e = read(f); e['draft'] = True; drafts.append(e); have.add(model.element_file(e, False))
    own = model.of_course(model.load(), None if course == courses.load()['default'] else course)['elements']
    return {'states': positions.states(), 'elements': drafts + [e for e in own if model.element_file(e, False) not in have]}

class Passage:
    """figures danced one after the other without a break: the footwork as one chain, and which beat of it belongs to which second"""
    def __init__(self, data, p):
        self.figures = p['figures']; free = p.get('free', 'L')
        self.comp = model.compose(data, [f['name'] for f in self.figures], p['start_state'], SWING, leader_free=free[0],
                                  follower_free=free[1:] or None, ends=[f.get('end') for f in self.figures])
        if self.comp['errors']: sys.exit('\n'.join(self.comp['errors']))
        for f, e in zip(self.figures, self.comp['elements']):
            if f['beats'] != e['beats']: sys.exit(f"{f['name']}: danced in {f['beats']} beats, drawn in {e['beats']}")
        self.tracks = render.build_tracks(self.comp, SWING)
        knots = []
        for f, e in zip(self.figures, self.comp['elements']):
            counts = sorted((c for c in f['times'] if c != 'start'), key=lambda c: model.count_time(c, SWING)); base = model.count_time(counts[0], 0.0)
            knots += [(f['times'][c], e['start'] + model.count_time(c, e['and']) - base) for c in counts]
        self.knots = [knots[0]]
        for t, b in knots[1:]:
            if t > self.knots[-1][0] + 0.02 and b > self.knots[-1][1]: self.knots.append((t, b))
        self.beat = (self.knots[-1][0] - self.knots[0][0]) / (self.knots[-1][1] - self.knots[0][1])   # seconds
        self.begin = self.knots[0][0] - 1.2; self.end = self.seconds(self.comp['length']) + 0.5
        self.new = [any(e.get('draft') and e['name'] == f['name'] and e['start_state'] == c['start_state'] and e['end_state'] == c['end_state'] for e in data['elements'])
                    for f, c in zip(self.figures, self.comp['elements'])]
        self.turns = self.views(data)
        self.clock = self.beats() if self.figures and all(any(not beat.half(c) for c in f['times'] if c != 'start') for f in self.figures) else None
    def beats(self):
        """per figure (the second of its beat 1, seconds a beat, where in its beat an "&" falls when somebody steps on it). Beats are even, whatever the feet
        do: a line through the seconds of the whole counts, over eight beats before and after where the dance keeps the same pace"""
        pts = [[(e['start'] + beat.whole(c) - 1, t) for c, t in f['times'].items() if c != 'start' and not beat.half(c)] for f, e in zip(self.figures, self.comp['elements'])]; own = []
        for i, q in enumerate(pts):
            nx = pts[i + 1][:1] if i + 1 < len(pts) else []; g = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(q, q[1:] + nx) if b[0] > a[0]]; own.append(statistics.median(g) if g else self.beat)
        out = []
        for i, (e, q) in enumerate(zip(self.comp['elements'], pts)):
            near = []
            for side in (range(i, -1, -1), range(i + 1, len(pts))):
                for k in side:
                    if abs(own[k] / own[i] - 1) > 0.25: break
                    near += [z for z in pts[k] if e['start'] - 8 <= z[0] <= e['start'] + e['beats'] + 8]
            mx, my = statistics.mean(z[0] for z in near), statistics.mean(z[1] for z in near); sxx = sum((z[0] - mx) ** 2 for z in near)
            b = sum((z[0] - mx) * (z[1] - my) for z in near) / sxx if sxx else own[i]; out.append((statistics.median(z[1] - b * z[0] for z in q) + b * e['start'], b))
        steps = {(s['element'], s['count']) for s in self.comp['steps'] if model.takes_weight(s)}
        late = [(t - out[i][0]) / out[i][1] - beat.whole(c) + 1 for i, f in enumerate(self.figures) for c, t in f['times'].items() if beat.half(c) and (i, c) in steps]
        half = round(statistics.median(late), 2) if late else 0.5; return [(a, b, half) for a, b in out]
    def does(self, i):
        """what the feet of figure i do, in the words of the class: [(beat, or beat + 0.5 for its &; 0 he, 1 she; which foot; step, touch, kick, jump or both feet; back,
        fwd, turn, side, across or nothing)]. A leg that only swings back between two beats is left out: it is no thing of its own"""
        out, lay, feet = [], {}, {k: tuple(v) for k, v in self.comp['start'].items()}; rows = self.comp['steps']
        for s, back in zip(rows, beat.swings(self)):
            k = f"{s['dancer']}.{s['foot']}"; x, y, h = feet[f"{s['dancer']}.{model.OTHER[s['foot']]}"][:3]; was = lay.get(k, feet[k]); feet[k] = (s['x'], s['y'], s['heading'])
            if not back: lay[k] = feet[k]
            if s['element'] != i or (back and beat.half(s['count'])): continue
            a = math.radians(h); dx, dy = s['x'] - x, s['y'] - y; ahead = dx * math.sin(a) + dy * math.cos(a); side = (dx * math.cos(a) - dy * math.sin(a)) * (1 if s['foot'] == 'R' else -1)
            both = len({q['foot'] for q in rows if q['element'] == i and q['count'] == s['count'] and q['dancer'] == s['dancer'] and model.takes_weight(q)}) == 2; foot, way = s['foot'], ''
            if s['kind'] == 'kick': word = 'kick'; way = 'back' if back else ''
            elif s['kind'] == 'touch': word = 'touch'; way = 'back' if ahead < -12 else 'fwd' if ahead > 12 else ''
            elif s['kind'] == 'both': word = 'both feet'
            elif both:
                if foot == 'R': continue
                word, foot = 'jump', 'L R'
            else:
                word = 'weight' if s.get('note') == 'weight' else 'step'; stays = math.hypot(s['x'] - was[0], s['y'] - was[1]) < 10
                way = '' if word == 'weight' else 'turn' if abs(s['heading'] - h) > 60 else '' if stays else 'back' if ahead < -12 else 'fwd' if ahead > 12 else 'side' if side > 38 else 'across' if side < 2 else ''
            out.append((beat.whole(s['count']) + (0.5 if beat.half(s['count']) else 0), 0 if s['dancer'] == 'L' else 1, foot, word, way))
        return out
    def at(self, t):
        """the beat danced at second t"""
        k = self.knots
        if t <= k[0][0]: return k[0][1] + (t - k[0][0]) / self.beat
        for (t0, b0), (t1, b1) in zip(k, k[1:]):
            if t < t1: return b0 + (t - t0) / (t1 - t0) * (b1 - b0)
        return k[-1][1] + (t - k[-1][0]) / self.beat
    def seconds(self, b):
        k = self.knots
        for (t0, b0), (t1, b1) in zip(k, k[1:]):
            if b0 <= b <= b1: return t0 + (b - b0) / (b1 - b0) * (t1 - t0)
        return k[-1][0] + (b - k[-1][1]) * self.beat
    def feet(self, b):
        return {f'{d}.{f}': self.tracks[d]['tracks'][f].placement_at(b) for d in 'LF' for f in 'LR'}
    def views(self, data):
        """per figure: by how much the floor is turned so that he faces on the screen where he faces in the video"""
        out = []; now = None
        for f, e in zip(self.figures, self.comp['elements']):
            if f.get('faces') is not None:
                # where he faces, which is not always where his standing foot points: hand to hand it is turned towards the partner (model.faces)
                # and what every foot did last counts, not where it is swinging to
                q = dict(self.comp['start']); did = {}; free = e['free'] if len(e['free']) == 1 else 'L'; at = model.state_feet(data, e['start_state'])
                for s in self.comp['steps']:
                    if s['t'] < e['start'] - 0.01: k = f"{s['dancer']}.{s['foot']}"; q[k] = (s['x'], s['y'], s['heading']); did[k] = s['kind']
                want = model.norm_angle(f['faces'] - model.faces(q, did, 'L', model.OTHER[free], at, model.left_behind(q, {'L': free}, 'L', at)))
                if now is None or abs(model.norm_angle(want - now)) > 40: now = want
            out.append(now or 0.0)
        return out
    def figure_at(self, b):
        """the figure being danced; a foot that lands on its first count has set off before it"""
        i = 0
        for k, e in enumerate(self.comp['elements']):
            if b >= e['start'] - 0.5: i = k
        return i

def table(d, x, y, w, p, i, t, font, small):
    """the beats of figure i, all equally wide, and what each foot does on them; the beat of second t marked. Returns the height used.
    (Until 2026-12-25 it had a column for every movement, so the mark jumped by half beats and by whole ones, and nobody saw that the counts were no beats.)"""
    e = p.comp['elements'][i]; t0, spb, half = p.clock[i]; does = p.does(i); left = 42; cw = min(74.0, (w - left) / e['beats']); hh, rh = 24, 34; pos = (t - t0) / spb + 0.03
    for k in range(1, int(e['beats']) + 1):
        two = any(q[0] == k + 0.5 for q in does); parts = [(k, 0.0, 0.5 if two else 1.0), (k + 0.5, 0.5, 0.5)][:2 if two else 1]
        for at, off, wide in parts:
            cx = x + left + (k - 1 + off) * cw; ww = cw * wide; first = k - 1 + (half if off else 0); last = k - 1 + half if two and not off else k
            if first <= pos < last: d.rounded_rectangle([cx + 1, y - 2, cx + ww - 1, y + hh + 2 * rh], 5, fill=(255, 226, 138))
            d.text((cx + ww / 2, y + hh / 2), f'{k}&' if off else str(k), font=small if off else font, fill=INK, anchor='mm')
            for r, rgb in enumerate((draw.LEADER_RGB, draw.FOLLOWER_RGB)):
                for _at, who, foot, word, way in does:
                    if _at != at or who != r: continue
                    yy = y + hh + r * rh; d.text((cx + ww / 2, yy + 11), foot, font=font, fill=rgb, anchor='mm')
                    if word != 'step' or way: d.text((cx + ww / 2, yy + 26), word if word != 'step' else way, font=small, fill=DIM, anchor='mm')
        d.line([(x + left + (k - 1) * cw, y), (x + left + (k - 1) * cw, y + hh + 2 * rh)], fill=(214, 206, 196))
    for r, (who, rgb) in enumerate((('he', draw.LEADER_RGB), ('she', draw.FOLLOWER_RGB))):
        d.text((x, y + hh + r * rh + 11), who, font=font, fill=rgb, anchor='lm')
    return hh + 2 * rh + 6

class Painter:
    """one picture: the video, the words and the table, the floor from above"""
    def __init__(self, title, size, portrait):
        self.title = title; self.W, self.H = 1280, 720
        if portrait: self.vid = (0, 0, 405, 720); self.words = (425, 14, 840); self.floor = (405, 186, 875, 534)
        else:
            h = round(730 * size[1] / size[0]); self.vid = (0, 0, 730, h); self.words = (18, h + 14, 700); self.floor = (730, 0, 550, 720)
        self.big, self.mid, self.small = draw._font(28), draw._font(17), draw._font(11)
    def centre(self, p, b):
        """the middle of the couple over a beat and a half, so that the floor glides along"""
        pts = [q for k in range(-3, 4) for q in p.feet(b + k * 0.4).values()]
        return sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts)
    def __call__(self, frame, p, t, note=''):
        b = min(p.at(t), p.comp['length'] + 0.2); i = p.figure_at(b); e = p.comp['elements'][i]
        img = Image.new('RGB', (self.W, self.H), PAPER); d = ImageDraw.Draw(img)
        x, y, w, h = self.vid; d.rectangle([x, y, x + w, y + h], fill=DARK); img.paste(frame, (x, y))
        x, y, w = self.words
        d.text((x, y), f"{i + 1}. {p.figures[i]['name']}", font=self.big, fill=INK)
        d.text((x, y + 38), ('new, a draft' if p.new[i] else 'already yours') + f"  ·  {e['start_state'].replace('_', ' ')} → {e['end_state'].replace('_', ' ')}  ·  {e['beats']} beats", font=self.mid, fill=DIM)
        table(d, x, y + 68, w, p, i, t, self.mid, self.small)
        if note: d.text((x + w, y + 8), note, font=self.mid, fill=DIM, anchor='ra')
        # the floor, turned as the phone sees it
        x, y, w, h = self.floor; turn = p.turns[i]; c = self.centre(p, b); floor = Image.new('RGBA', (w, h), render.BG); fd = ImageDraw.Draw(floor)
        scale = min(w, h) / 200.0; view = draw.View(0, 0, scale, w, h); a = math.radians(turn); ca, sa = math.cos(a), math.sin(a)
        spin = lambda q: ((q[0] - c[0]) * ca + (q[1] - c[1]) * sa, -(q[0] - c[0]) * sa + (q[1] - c[1]) * ca)
        reach = math.hypot(w, h) / scale / 2 + 50
        for axis in (0, 1):
            k0 = math.floor((c[axis] - reach) / 50); k1 = math.ceil((c[axis] + reach) / 50)
            for k in range(k0, k1 + 1):
                ends = [(k * 50, c[1] - reach), (k * 50, c[1] + reach)] if axis == 0 else [(c[0] - reach, k * 50), (c[0] + reach, k * 50)]
                fd.line([view.px(spin(q)) for q in ends], fill=LINE)
        feet = p.feet(b); acts = {k: p.tracks[k[0]]['tracks'][k[2]].act_at(b) for k in feet}; weights = {q: render.weights_at(p.tracks[q], b) for q in 'LF'}
        for k in sorted(feet, key=lambda k: (acts[k]['act'] == 'kick', weights[k[0]][k[2]])):
            q = spin(feet[k]); draw.draw_foot(floor, view, q[0], q[1], feet[k][2] + turn, k[2], draw.LEADER_RGB if k[0] == 'L' else draw.FOLLOWER_RGB, weights[k[0]][k[2]], **acts[k])
        d2 = ImageDraw.Draw(floor); d2.text((w - 12, h - 12), 'seen from above, the phone is down here', font=draw._font(13), fill=DIM, anchor='rs')
        img.paste(floor.convert('RGB'), (x, y)); d.line([(x, y), (x, y + h)], fill=(205, 200, 188))
        return img

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('event'); ap.add_argument('routine'); ap.add_argument('--out', required=True); ap.add_argument('--slow', type=float, default=0.5)
    ap.add_argument('--fps', type=int, default=25); ap.add_argument('--still', default=None); a = ap.parse_args()
    R = json.load(open(a.routine, encoding='utf-8')); E = json.load(open(os.path.join(a.event, 'event.json'))); data = load_data(os.path.dirname(os.path.abspath(a.routine)))
    ps = [Passage(data, p) for p in R['passages']]; v = R.get('view', 'A'); video = os.path.join(a.event, v + '.mp4'); minus = E['views'][v]['minus']; length = E['views'][v]['length']
    size = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height:stream_side_data=rotation', '-of', 'json', video], capture_output=True, text=True).stdout)['streams'][0]
    wh = (size['width'], size['height'])
    if any(abs(int(s.get('rotation', 0))) % 180 == 90 for s in size.get('side_data_list', [])): wh = wh[::-1]
    paint = Painter(R.get('title', ''), wh, wh[1] > wh[0]); _, _, w, h = paint.vid
    k = min(w / wh[0], h / wh[1]); fw, fh = int(wh[0] * k) // 2 * 2, int(wh[1] * k) // 2 * 2
    def frames(t0, t1, speed):
        """the class video's pictures from t0 to t1, played at speed"""
        cmd = ['ffmpeg', '-v', 'error', '-ss', f'{t0 - minus:.3f}', '-t', f'{t1 - t0:.3f}', '-i', video, '-vf', f'setpts=PTS/{speed},fps={a.fps},scale={fw}:{fh}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
        pr = subprocess.Popen(cmd, stdout=subprocess.PIPE); n = 0
        while True:
            raw = pr.stdout.read(fw * fh * 3)
            if len(raw) < fw * fh * 3: break
            yield t0 + n * speed / a.fps, Image.frombytes('RGB', (fw, fh), raw); n += 1
        pr.wait()
    if a.still:
        os.makedirs(a.out, exist_ok=True)
        for t in (float(q) for q in a.still.split(',')):
            p = min(ps, key=lambda p: max(p.begin - t, t - p.end, 0)); _, f = list(frames(t, t + 0.1, 1.0))[0]; name = os.path.join(a.out, f'at_{t:06.2f}.jpg'); paint(f, p, t).save(name, quality=90); print(name)
        return
    parts = []; os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    for speed in ([1.0] + ([a.slow] if a.slow else [])):
        for p in ps:
            t0, t1 = max(minus, p.begin), min(minus + length, p.end); part = f'{a.out}.{len(parts)}.mp4'; parts.append(part)
            enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1280x720', '-r', str(a.fps), '-i', '-', '-ss', f'{t0 - minus:.3f}', '-t', f'{t1 - t0:.3f}', '-i', video,
                                    '-map', '0:v', '-map', '1:a?', '-af', f'atempo={speed},aresample=44100', '-ac', '1', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '24', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '96k', '-shortest', part], stdin=subprocess.PIPE)
            for t, f in frames(t0, t1, speed): enc.stdin.write(paint(f, p, t, '' if speed == 1 else f'{speed:g} x speed').tobytes())
            enc.stdin.close(); enc.wait()
    lst = a.out + '.txt'; open(lst, 'w').write(''.join(f"file '{os.path.abspath(q)}'\n" for q in parts))
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', a.out], check=True)
    for q in parts + [lst]: os.remove(q)
    print(a.out, f"{os.path.getsize(a.out) / 1e6:.1f} MB,", sum(len(p.figures) for p in ps), 'figures')

if __name__ == '__main__':
    main()
