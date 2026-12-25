"""Pictures of a dance's drafts for whoever compares them with the class video: one sheet per figure, a tile per count, the floor
seen from above from where phone A is (up = away from it), and the same in words.

    python dance/from_videos/figures.py DRAFTS/<dance> --out DIR [--all] [--only NAME ...]

DIR/01.jpg ... and DIR/list.json: per figure its name, where it starts and ends, what each foot does on each count, how far it turned
since it last stood, and the seconds of every time it is danced. Only the drafts of this dance; --all: also the figures that the user or
another dance already has. NAME may say which version: "swing out@facing" (starts there), "hand to hand charleston>facing_offset" (ends there).
"""
import argparse, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import beside, draw, model, render
from PIL import Image, ImageDraw

TILE, COLS, HEAD, TOP, WIDE = 330, 4, 30, 34, 210      # pixels; a tile shows WIDE cm of floor
who = lambda s: 'he' if s['dancer'] == 'L' else 'she'


def sheet(data, e, f, path):
    """the figure alone, from its own start position, turned as the phone sees it that time"""
    p = beside.Passage(data, {'start_state': e['start_state'], 'free': model.feet_key(model.free_start(e)), 'figures': [f]})
    counts = sorted({s['count'] for s in e['steps']}, key=lambda c: model.count_time(c, beside.SWING)); base = model.count_time(counts[0], 0.0)
    tiles = [('start', -0.6)] + [(c, model.count_time(c, e.get('and', beside.SWING)) - base + 0.14) for c in counts]
    img = Image.new('RGB', (COLS * TILE, math.ceil(len(tiles) / COLS) * (TILE + HEAD) + TOP), (255, 255, 255)); d = ImageDraw.Draw(img)
    d.text((8, 6), f"{e['name']}: {e['start_state']} -> {e['end_state']}, {e['beats']} beats", font=draw._font(20), fill=(20, 20, 20))
    spots = [r for b in (0, p.comp['length'] / 2, p.comp['length']) for r in p.feet(b).values()]; cx = sum(r[0] for r in spots) / len(spots); cy = sum(r[1] for r in spots) / len(spots)
    a = math.radians(p.turns[0]); ca, sa = math.cos(a), math.sin(a)
    for k, (c, b) in enumerate(tiles):
        x, y = k % COLS * TILE, TOP + k // COLS * (TILE + HEAD); floor = Image.new('RGBA', (TILE, TILE), render.BG); view = draw.View(0, 0, TILE / WIDE, TILE, TILE)
        feet = p.feet(b); act = {z: p.tracks[z[0]]['tracks'][z[2]].act_at(b) for z in feet}; weight = {z: render.weights_at(p.tracks[z], b + 0.2) for z in 'LF'}
        for z in sorted(feet, key=lambda z: (act[z]['act'] == 'kick', weight[z[0]][z[2]])):
            q = feet[z]; px, py = (q[0] - cx) * ca + (q[1] - cy) * sa, -(q[0] - cx) * sa + (q[1] - cy) * ca
            draw.draw_foot(floor, view, px, py, q[2] + p.turns[0], z[2], draw.LEADER_RGB if z[0] == 'L' else draw.FOLLOWER_RGB, weight[z[0]][z[2]], **act[z])
        img.paste(floor.convert('RGB'), (x, y + HEAD)); d.rectangle([x, y, x + TILE - 1, y + TILE + HEAD - 1], outline=(180, 180, 180))
        does = lambda dancer: ', '.join(f"{s['foot']} {s.get('kind') or 'step'}" for s in e['steps'] if s['count'] == c and s['dancer'] == dancer) or 'nothing'
        t = f['times'].get(c); d.text((x + 6, y + 6), c if c == 'start' else f"{c}{f' ({t:.2f} s)' if t is not None else ''}: he {does('L')}; she {does('F')}", font=draw._font(13), fill=(20, 20, 20))
    img.save(path, quality=88)


def in_words(data, e):
    last = {k: q[2] for k, q in data['states'][e['start_state']]['feet'].items()}; out = []
    for c in sorted({s['count'] for s in e['steps']}, key=lambda c: model.count_time(c, beside.SWING)):
        say = {'L': [], 'F': []}
        for s in (s for s in e['steps'] if s['count'] == c):
            z = f"{s['dancer']}.{s['foot']}"; turned = s['heading'] - last[z]; last[z] = s['heading']
            say[s['dancer']].append(f"{s['foot']} {s.get('kind') or 'step'}" + (f" (this foot turns {abs(turned):.0f} degrees {'clockwise' if turned > 0 else 'anticlockwise'} since it last stood)" if abs(turned) >= 30 else ''))
        out.append(f"{c}: he {', '.join(say['L']) or 'nothing'}; she {', '.join(say['F']) or 'nothing'}")
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('dance'); ap.add_argument('--out', required=True); ap.add_argument('--all', action='store_true'); ap.add_argument('--only', nargs='*')
    o = ap.parse_args(); folder = os.path.abspath(o.dance); doc = json.load(open(os.path.join(folder, 'routine.json'), encoding='utf-8')); data = beside.load_data(folder)
    here = set(os.listdir(folder)); danced = {}
    for ps in doc['passages']:
        c = model.compose(data, [f['name'] for f in ps['figures']], ps['start_state'], beside.SWING, leader_free=ps['free'][0], follower_free=ps['free'][1:] or None, ends=[f.get('end') for f in ps['figures']])
        if c['errors']: sys.exit('\n'.join(c['errors']))
        for f, x in zip(ps['figures'], c['elements']):
            e = next(e for e in data['elements'] if (e['name'], e['start_state'], e['end_state'], e['beats']) == (x['name'], x['start_state'], x['end_state'], x['beats']) and x['free'] in (model.feet_key(model.free_start(e)), model.free_start(e)['L']))
            if o.all or model.element_file(e) in here: danced.setdefault(model.element_file(e), (e, []))[1].append(f)
    if o.only: danced = {k: v for k, v in danced.items() if {v[0]['name'], f"{v[0]['name']}@{v[0]['start_state']}", f"{v[0]['name']}>{v[0]['end_state']}"} & set(o.only)}
    os.makedirs(o.out, exist_ok=True); listing = []
    for n, (e, fs) in enumerate(danced.values(), 1):
        path = os.path.abspath(os.path.join(o.out, f'{n:02d}.jpg')); sheet(data, e, fs[0], path)
        listing.append({'picture': path, 'name': e['name'], 'from': e['start_state'], 'to': e['end_state'], 'beats': e['beats'], 'notes': e.get('notes', ''), 'counts': in_words(data, e),
                        'danced': [{'dance': f.get('from', ''), 'seconds_on_view_A': {k: round(v, 2) for k, v in f['times'].items()}} for f in fs]})
        print(f"{n:02d} {e['name']}: {e['start_state']} -> {e['end_state']}, danced {len(fs)}x")
    json.dump(listing, open(os.path.join(o.out, 'list.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


if __name__ == '__main__': main()
