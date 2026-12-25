"""The picking page: every figure of the class videos as a short clip, the class beside the drawn floor and the beats under it, for the
user to keep, to skip and to name. That is how they check the drafts (their first round, 2026-12-25, found the wrong beats at once).

    python dance/from_videos/pick.py PLAN.json --events WORK/events --out WORK/site [--drafts DIR] [--only-data]

PLAN.json:
    {"courses": [["charleston", "Charleston", "#F6C48F"]],                                     the tabs, as in dance/courses.json
     "lessons": [{"id": "charleston-w6", "course": "charleston", "title": "Week 6", "event": "event01", "dance": "week6_charleston",
                  "count": {"text": "Counted like ...", "by": 2, "button": "Count the rock step 1, 2"}}],       "count" only where two ways to count are possible
     "same": {"mess around, 4 beats": "mess around"},                  figures that are only another version of one: they share its card
     "notes": {"kick the dog": {"was": "what the user wrote", "now": "what was changed", "heard": "what the teachers call it"}}}

One card per figure, however often and in however many versions it is danced; single steps of one beat, danced one after the other, are one card
together; a rock step or triple step alone gets none. It writes index.html (pick.html), figures.js, posters.js and v/*.mp4 into the folder; clips that
are there already are kept. The page keeps the answers in the artifact's own database: publish the folder as a private artifact that declares
{"db": {"rules": [{"path": "picks", "read": "view", "write": "owner"}]}}. A card's id is made of its lesson and its name, so an answer stays with its
figure when the page is made again; when a figure is cut anew, carry the answer over, and tell the user what became of what they wrote ("notes").
The clips show people: the folder never goes into the repository, nor to anybody else.
"""
import argparse, base64, json, math, os, re, shutil, statistics, subprocess, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import beside, draw, model, render
from PIL import Image, ImageDraw
H, FLOOR, FPS = 464, 456, 25        # the clip's height, and the width of the floor beside the class


def picture_size(video):
    s = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height:stream_side_data=rotation', '-of', 'json', video], capture_output=True, text=True).stdout)['streams'][0]
    turned = any(abs(int(x.get('rotation', 0))) % 180 == 90 for x in s.get('side_data_list', [])); return (s['height'], s['width']) if turned else (s['width'], s['height'])

def floor(P, t):
    """the floor from above at second t, turned as the phone sees it"""
    b = min(P.at(t), P.comp['length'] + 0.2); turn = P.turns[P.figure_at(b)]; pts = [q for k in range(-3, 4) for q in P.feet(b + k * 0.4).values()]; c = [sum(q[j] for q in pts) / len(pts) for j in (0, 1)]
    im = Image.new('RGBA', (FLOOR, H), render.BG); d = ImageDraw.Draw(im); scale = min(FLOOR, H) / 200; view = draw.View(0, 0, scale, FLOOR, H); a = math.radians(turn); ca, sa = math.cos(a), math.sin(a)
    spin = lambda q: ((q[0] - c[0]) * ca + (q[1] - c[1]) * sa, -(q[0] - c[0]) * sa + (q[1] - c[1]) * ca); reach = math.hypot(FLOOR, H) / scale / 2 + 50
    for ax in (0, 1):
        for k in range(math.floor((c[ax] - reach) / 50), math.ceil((c[ax] + reach) / 50) + 1):
            d.line([view.px(spin(q)) for q in ([(k * 50, c[1] - reach), (k * 50, c[1] + reach)] if ax == 0 else [(c[0] - reach, k * 50), (c[0] + reach, k * 50)])], fill=beside.LINE)
    feet = P.feet(b); acts = {k: P.tracks[k[0]]['tracks'][k[2]].act_at(b) for k in feet}; w = {q: render.weights_at(P.tracks[q], b) for q in 'LF'}
    for k in sorted(feet, key=lambda k: (acts[k]['act'] == 'kick', w[k[0]][k[2]])):
        q = spin(feet[k]); draw.draw_foot(im, view, q[0], q[1], feet[k][2] + turn, k[2], draw.LEADER_RGB if k[0] == 'L' else draw.FOLLOWER_RGB, w[k[0]][k[2]], **acts[k])
    return im.convert('RGB')

def film(job):
    """one clip: the class from t0 to t1 with the floor beside it, and its first picture"""
    out, video, minus, t0, t1, passage, drafts = job; P = beside.Passage(beside.load_data(drafts), passage); wh = picture_size(video); fw = round(H * wh[0] / wh[1]) // 2 * 2; cut = ['-ss', f'{t0 - minus:.3f}', '-t', f'{t1 - t0:.3f}', '-i', video]
    src = subprocess.Popen(['ffmpeg', '-v', 'error', *cut, '-vf', f'fps={FPS},scale={fw}:{H}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{fw + FLOOR}x{H}', '-r', str(FPS), '-i', '-', *cut, '-map', '0:v:0', '-map', '1:a?', '-ac', '1', '-threads', '1', '-c:v', 'libx264', '-crf', '26',
                            '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '64k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE); n = 0
    while True:
        raw = src.stdout.read(fw * H * 3)
        if len(raw) < fw * H * 3: break
        im = Image.new('RGB', (fw + FLOOR, H)); im.paste(Image.frombytes('RGB', (fw, H), raw), (0, 0)); im.paste(floor(P, t0 + n / FPS), (fw, 0)); ImageDraw.Draw(im).line([(fw, 0), (fw, H)], fill=(205, 200, 188), width=2); enc.stdin.write(im.tobytes()); n += 1
    enc.stdin.close()
    if enc.wait(): raise RuntimeError(out)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', str((t1 - t0) / 2), '-i', out, '-frames:v', '1', '-vf', 'scale=720:-2', '-q:v', '6', out[:-4] + '.jpg'], check=True); return os.path.basename(out)


def segment(P, i, n, name=''):
    """n figures from the i-th on as one row of beats (single steps one after the other), else one figure"""
    t0, spb, half = P.clock[i]; acts = [list(a) for a in P.does(i)]; beats = P.comp['elements'][i]['beats']
    for k in range(1, n): acts += [[a[0] + beats, *a[1:]] for a in P.does(i + k)]; beats += P.comp['elements'][i + k]['beats']
    if n > 1: spb = (P.clock[i + n - 1][0] - t0) / (n - 1); t0 = statistics.mean(P.clock[i + k][0] - k * spb for k in range(n))
    return {'name': name, 't0': t0, 'spb': spb, 'n': beats, 'acts': acts, 'and': half}

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('plan'); ap.add_argument('--events', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--drafts', default=os.path.join(HERE, 'drafts')); ap.add_argument('--only-data', action='store_true'); o = ap.parse_args(); plan = json.load(open(o.plan, encoding='utf-8')); same, notes = plan.get('same', {}), plan.get('notes', {})
    here = os.path.abspath(__file__); assert not os.path.abspath(o.out).startswith(os.path.dirname(os.path.dirname(os.path.dirname(here))) + os.sep), 'the clips show people: choose a folder outside the project'
    os.makedirs(os.path.join(o.out, 'v'), exist_ok=True); drafts = os.path.abspath(os.path.join(o.drafts, plan['lessons'][0]['dance'])); data = beside.load_data(drafts); lessons, cards, clips, jobs, by_name = [], [], {}, [], {}
    drawn = {(e['name'], e['start_state'], e['end_state'], model.feet_key(model.free_start(e))) for e in data['elements'] if e.get('draft')}
    for l in plan['lessons']:
        doc = json.load(open(os.path.join(o.drafts, l['dance'], 'routine.json'), encoding='utf-8')); view = doc.get('view', 'A'); ev = os.path.join(o.events, l['event']); E = json.load(open(os.path.join(ev, 'event.json')))['views'][view]
        video = os.path.join(ev, view + '.mp4'); wh = picture_size(video); it = {k: l[k] for k in ('id', 'course', 'title', 'count') if k in l}; it['whole'] = []; lessons.append(it)
        def clip(name, passage, segs, before, after):
            t0 = max(E['minus'], segs[0]['t0'] - before); t1 = min(E['minus'] + E['length'] - 0.05, segs[-1]['t0'] + segs[-1]['spb'] * segs[-1]['n'] + after)
            clips[name] = {'w': round(H * wh[0] / wh[1]) // 2 * 2 + FLOOR, 'h': H, 'segs': [{**s, 't0': round(s['t0'] - t0, 3), 'spb': round(s['spb'], 4)} for s in segs]}
            jobs.append((os.path.join(o.out, 'v', name + '.mp4'), video, E['minus'], t0, t1, passage, drafts)); return name
        for k, p in enumerate(doc['passages'], 1):
            P = beside.Passage(data, p); es = P.comp['elements']; whole, i = [], 0
            while i < len(es):
                e = es[i]; n = 1
                if e['beats'] == 1:
                    while i + n < len(es) and es[i + n]['beats'] == 1: n += 1
                name = 'single steps' if e['beats'] == 1 else same.get(e['name'], e['name']); key = (l['course'], name); version = (e['name'], e['start_state'], e['end_state'], e['free'])
                if e['beats'] > 2 or n > 1 or (e['beats'] == 2 and e['name'] not in ('rock step', 'triple step')):
                    c = by_name.get(key)
                    if c is None:
                        c = by_name[key] = {'id': f"{l['id']}-{re.sub('[^a-z0-9]+', '-', name.lower()).strip('-')}", 'lesson': l['id'], 'n': 1 + sum(x['lesson'] == l['id'] for x in cards), 'mine': name, 'beats': e['beats'] * n, 'start': e['start_state'], 'end': es[i + n - 1]['end_state'], 'times': 0,
                                            'status': 'blocks' if n > 1 else 'draft' if (*version[:3], model.feet_key({'L': e['free'], 'F': e['free_f']})) in drawn else 'yours', 'first': 'as shown first', 'versions': [], **notes.get(name, {})}
                        cards.append(c); c['seen'] = [version]; clip(c['id'], p, [segment(P, i, n)], P.clock[i][1], 0.12)
                    elif version not in c['seen'] and n == 1:
                        c['seen'].append(version); v = f"{c['id']}-{len(c['seen'])}"; clip(v, p, [segment(P, i, 1)], P.clock[i][1], 0.12)
                        other = ('' if e['name'] == c['mine'] else e['name'] + ', ') + ('starts otherwise' if version[1:2] + version[3:] != c['seen'][0][1:2] + c['seen'][0][3:] else 'ends otherwise' if version[2] != c['seen'][0][2] else 'danced otherwise') + ('' if c['lesson'] == l['id'] else f", {l['title'].lower()}")
                        c['versions'].append({'clip': v, 'label': other, 'beats': e['beats']})
                    c['times'] += 1; label = f"Figure {c['n']}" + ('' if c['lesson'] == l['id'] else ' of ' + next(x['title'] for x in lessons if x['id'] == c['lesson']).lower()) + ': ' + (name if n > 1 else e['name'])
                else: label = e['name']
                whole.append(segment(P, i, n, label)); i += n
            it['whole'].append(clip(f"{l['id']}-whole{k}", p, whole, 1.3, 0.5))
    for c in cards: del c['seen']
    with open(os.path.join(o.out, 'figures.js'), 'w', encoding='utf-8') as f: f.write('const FIGURES=' + json.dumps({'courses': plan['courses'], 'lessons': lessons, 'cards': cards, 'clips': clips}, ensure_ascii=False, separators=(',', ':')) + ';')
    shutil.copyfile(os.path.join(HERE, 'pick.html'), os.path.join(o.out, 'index.html'))
    for l in lessons: print(f"{l['title']} ({l['course']}):", ', '.join(f"{c['n']} {c['mine']} {c['beats']}" + (f" (+{len(c['versions'])})" if c['versions'] else '') for c in cards if c['lesson'] == l['id']))
    if o.only_data: return
    todo = sorted((j for j in jobs if not os.path.exists(j[0][:-4] + '.jpg')), key=lambda j: j[3] - j[4])
    with Pool(os.cpu_count()) as pool:
        for k, name in enumerate(pool.imap_unordered(film, todo), 1): print(k, 'of', len(todo), name, flush=True)
    with open(os.path.join(o.out, 'posters.js'), 'w') as f:
        f.write('const POSTERS={' + ','.join(f'"{k}":"data:image/jpeg;base64,{base64.b64encode(open(os.path.join(o.out, "v", k + ".jpg"), "rb").read()).decode()}"' for k in clips) + '};')
    print(o.out, len(cards), 'cards,', len(clips), 'clips. Look at it yourself, on a wide screen and a narrow one, before the user does; leave the .jpg files at home, they are in posters.js')


if __name__ == '__main__': main()
