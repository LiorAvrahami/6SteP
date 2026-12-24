"""Looks at a draft (one element, the same JSON as a file in dance/skeletons/elements/) without touching the user's files.

    python review.py DRAFT.json                          # the rules of dance/check.py, in words
    python review.py DRAFT.json --top OUT.png             # and a storyboard from above, count by count
    python review.py DRAFT.json --video V --times 1=12.30,2=12.75,3=... --side OUT_DIR [--az 25 --dist 430 --height 150] [--crop ...]
                                                         # the video's still beside the draft seen from the same side, count by count
az: where the camera stands, seen from the leader at the element's start: 0 in front of him, 90 on his right, 180 behind, 270 on his left.
"""
import argparse, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, HERE)
import model, check, view3d, sheets
from PIL import Image, ImageDraw, ImageFont

KICK_CM = 25   # how high a kicking foot is drawn (its place on the floor is what the draft says)


def states():
    return json.load(open(os.path.join(model.SKELETONS, model.STATES_FILE), encoding='utf-8'))['states']


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('draft'); ap.add_argument('--top'); ap.add_argument('--video'); ap.add_argument('--times')
    ap.add_argument('--side'); ap.add_argument('--az', type=float, default=0); ap.add_argument('--dist', type=float, default=430)
    ap.add_argument('--height', type=float, default=150); ap.add_argument('--crop')
    o = ap.parse_args(); e = json.load(open(o.draft, encoding='utf-8')); st = states(); out = []
    if not e.setdefault('hands', []): st = {k: {**v, 'hands': []} for k, v in st.items()}      # no hands given: nothing to say about them
    e['steps'].sort(key=lambda s: (model.count_time(s['count']), s['dancer'] != 'L'))
    errs, warns = check.check_element(e, st, out)
    print('RULES:', 'all kept' if not errs else f'{len(errs)} broken')
    for x in errs: print('  broken:', x)
    for x in warns: print('  note:', x)
    if model.element_problem(e): return
    if o.top: check.storyboard(e, st, o.top); print('storyboard:', o.top)
    if not (o.side and o.video): return
    os.makedirs(o.side, exist_ok=True); times = dict(p.split('=') for p in o.times.split(','))
    w, h, _, _ = sheets.probe(o.video); crop = None
    if o.crop:
        c = [float(x) for x in o.crop.split(',')]
        if max(c) <= 1: c = [c[0] * w, c[1] * h, c[2] * w, c[3] * h]
        crop = [int(v) // 2 * 2 for v in c]
    mom = [('start', dict(model.state_feet({'states': st}, e['start_state'])), None, {})] + [(m.count, m.feet, m.weighted, m.acts) for m in check.moments(e, st)]
    font = ImageFont.load_default(20); rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for c, feet, wt, acts in mom:
            if c not in times: continue
            p = os.path.join(tmp, 'a.png'); sheets.still(o.video, float(times[c]), crop, 640, p); a = Image.open(p).convert('RGB')
            xs = [v[0] for v in feet.values()]; ys = [v[1] for v in feet.values()]; mid = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
            cam = view3d.Camera(az=o.az, dist=o.dist, height=o.height, target=(mid[0], mid[1], 72), size=(640, 360))
            ww = {d: {f: (0.5 if wt is None else float(f in wt[d]) / len(wt[d])) for f in 'LR'} for d in 'LF'}      # 'LR': both feet, after a jump
            b = view3d.scene(feet, ww, cam, lift={k: KICK_CM for k, a in acts.items() if a == 'kick'}, centre=mid)
            row = Image.new('RGB', (1290, max(a.height, b.height) + 28), (20, 20, 20)); row.paste(a, (0, 28)); row.paste(b, (650, 28))
            ImageDraw.Draw(row).text((6, 3), f'count {c}   {float(times[c]):.2f} s: the video | the draft from the same side', fill=(255, 235, 120), font=font); rows.append(row)
    for i in range(0, len(rows), 3):
        part = rows[i:i + 3]; sh = Image.new('RGB', (1290, sum(r.height for r in part))); y = 0
        for r in part: sh.paste(r, (0, y)); y += r.height
        f = os.path.join(o.side, f'side_{i // 3 + 1:02d}.jpg'); sh.save(f, quality=90); print(f)


if __name__ == '__main__':
    main()
