"""Stills of a class event on sheets, from one phone or from two at the same instant, for an agent (or a person) to read.

An event is a folder: event.json ({"views": {"A": {"file": "A.mp4", "minus": 0.0}, "B": {"file": "B.mp4", "minus": 11.82}}}),
the videos, and, when there, beats.json and words.json. **There is one clock: view A's.** The second phone's own time is
that minus "minus"; you never need it.

    python look.py EVENT --from 12 --to 20 --fps 2                    # the whole picture, two stills a second, every view
    python look.py EVENT --times 12.30,12.71 --names 1,2 --view A     # chosen moments of one view, named (the counts)
    python look.py EVENT --from 12 --to 15 --fps 8 --view A --box 0.38,0.62,0.30,0.32         # enlarged: a part of the picture
    ... --box "12:0.30,0.62,0.3,0.32 15:0.45,0.60,0.3,0.32"           # the same, gliding from one place to another as they move
    python look.py EVENT --from 13 --to 15.6 --view A --box "..." --strip --beat 13.42,0.627     # the feet, close: 12 stills a second, 8 in a row, each with its beat
    options: --cols N  --rows N (stills per sheet)  --px W (width of one still)  --ruler (the video's own pixels along the edges)
             --out DIR (default EVENT/sheets)  --name PREFIX

A box is its middle x, middle y, width, height, as fractions of the whole picture (0,0 = the top left corner). With two views
give a box per view: --box "A ..." --box "B ...". Over each still: the view, the time in seconds, and the nearest beat found in
the sound with the distance to it (b14+0.05: 0.05 s after beat 14); with --beat (the second of the dancers' beat 1, seconds a beat) their beat instead
(3-0.04; 3& is half way to 4), green on a beat. Prints the sheets it wrote; look at them with the Read tool.
"""
import argparse, json, os, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont

MAX_W, MAX_H = 2000, 1500          # a sheet no bigger than this is shown to you at its full size


def event(d):
    e = json.load(open(os.path.join(d, 'event.json'), encoding='utf-8'))
    for v in e['views'].values():
        v['path'] = os.path.join(d, v['file']); f = os.path.join(d, 'frames', os.path.splitext(v['file'])[0], '00001.jpg')
        if os.path.exists(f):   # the stills know their own size (a video filmed upright says it lying down)
            with Image.open(f) as im: v['size'] = list(im.size)
    p = os.path.join(d, 'beats.json'); e['beats'] = json.load(open(p, encoding='utf-8'))['beats'] if os.path.exists(p) else []
    return e


def frame(view, t, path):
    """The view's frame at the event's time t, whole; None outside the video. From the frames taken out before (frames/A/00001.jpg,
    30 a second: ffmpeg -i A.mp4 -vf fps=30 -q:v 3 frames/A/%05d.jpg, then an empty file "done" beside them) when they are there."""
    tt = t - view['minus']
    if tt < 0 or tt > view['length'] - 0.02: return None
    d = os.path.join(os.path.dirname(view['path']), 'frames', os.path.splitext(view['file'])[0])
    if os.path.exists(os.path.join(d, 'done')):
        f = os.path.join(d, f'{round(tt * 30) + 1:05d}.jpg')
        if os.path.exists(f): return Image.open(f).convert('RGB')
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-ss', f'{tt:.3f}', '-i', view['path'], '-frames:v', '1', path])
    return Image.open(path).convert('RGB') if os.path.exists(path) else None


def box_at(spec, t):
    """"x,y,w,h" or "t:x,y,w,h t:x,y,w,h ...": the box at time t, between two places in proportion."""
    pts = []
    for part in spec.split():
        a, _, b = part.rpartition(':'); pts.append((float(a) if a else 0.0, [float(v) for v in b.split(',')]))
    pts.sort(key=lambda q: q[0])
    if t <= pts[0][0]: return pts[0][1]
    for (t0, a), (t1, b) in zip(pts, pts[1:]):
        if t <= t1: f = (t - t0) / max(1e-6, t1 - t0); return [p + (q - p) * f for p, q in zip(a, b)]
    return pts[-1][1]


def cut(im, box):
    w, h = im.size; bw, bh = min(1, box[2]) * w, min(1, box[3]) * h
    x = min(max(0, box[0] * w - bw / 2), w - bw); y = min(max(0, box[1] * h - bh / 2), h - bh)
    return im.crop((int(x), int(y), int(x + bw), int(y + bh))), int(x), int(y)


def ruler(im, x0, y0, k):
    """Ticks every 10 of the video's own pixels, numbers every 50, along the top and the left edge."""
    d = ImageDraw.Draw(im); f = ImageFont.load_default(15); w, h = im.size
    for p in range((x0 // 10 + 1) * 10, x0 + int(w / k) + 1, 10):
        x = (p - x0) * k; big = p % 50 == 0; d.line([(x, 0), (x, 16 if big else 7)], fill=(255, 0, 255), width=2)
        if big: d.text((x + 3, 6), str(p), fill=(255, 0, 255), font=f, stroke_width=2, stroke_fill=(255, 255, 255))
    for p in range((y0 // 10 + 1) * 10, y0 + int(h / k) + 1, 10):
        y = (p - y0) * k; big = p % 50 == 0; d.line([(0, y), (16 if big else 7, y)], fill=(255, 0, 255), width=2)
        if big: d.text((18, y - 9), str(p), fill=(255, 0, 255), font=f, stroke_width=2, stroke_fill=(255, 255, 255))


def beat_text(beats, t, beat=None):
    if beat:
        at = (t - beat[0]) / beat[1]; k = round(at * 2) / 2; return f"  {int(k // 1) + 1}{'' if k == k // 1 else '&'}{(at - k) * beat[1]:+.2f}"
    if not beats: return ''
    i = min(range(len(beats)), key=lambda k: abs(beats[k] - t))
    return f'  b{i}{t - beats[i]:+.2f}' if abs(beats[i] - t) < 0.6 else ''


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('event'); ap.add_argument('--from', dest='a', type=float); ap.add_argument('--to', dest='b', type=float)
    ap.add_argument('--fps', type=float, default=2); ap.add_argument('--times'); ap.add_argument('--names'); ap.add_argument('--view', default='')
    ap.add_argument('--box', action='append', default=[]); ap.add_argument('--cols', type=int); ap.add_argument('--rows', type=int); ap.add_argument('--px', type=int)
    ap.add_argument('--strip', action='store_true', help='the feet, close: 12 stills a second, 8 in a row'); ap.add_argument('--beat', help='the second of the dancers\' beat 1, seconds a beat: 13.42,0.627')
    ap.add_argument('--ruler', action='store_true'); ap.add_argument('--out'); ap.add_argument('--name', default='s')
    o = ap.parse_args(); e = event(o.event); views = [v for v in e['views'] if not o.view or v in o.view]
    if o.strip: o.fps = 12 if o.fps == 2 else o.fps; o.cols = o.cols or 8
    beat = [float(x) for x in o.beat.split(',')] if o.beat else None
    if o.times: times = [float(x) for x in o.times.split(',')]
    else:
        a = o.a or 0.0; b = o.b if o.b is not None else e['length']; times = [a + i / o.fps for i in range(int((b - a) * o.fps + 1e-6) + 1)]
    names = o.names.split(',') if o.names else [''] * len(times)
    boxes = {}
    for b in o.box:
        b = b.strip()
        if b[:1].isalpha(): boxes[b[0]] = b[1:].strip()
        else: boxes.update({v: b for v in views})
    out = o.out or os.path.join(o.event, 'sheets'); os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(4) as pool:
        got = {(i, v): pool.submit(frame, e['views'][v], t, os.path.join(tmp, f'{i}{v}.png')) for i, t in enumerate(times) for v in views}
        rows = []
        # one still per moment and view; its size: --px, or as big as fits the wanted number of columns
        n = len(views); cols = o.cols or (2 if n == 2 and boxes else 3 if boxes else 4 if n == 1 else 3); font = ImageFont.load_default(17)
        each = o.px or (MAX_W // cols - 8) // n - 4
        cells = []
        for i, t in enumerate(times):
            tiles = []
            for v in views:
                im = got[(i, v)].result()
                if im is None: im = Image.new('RGB', (each, each // 2), (60, 60, 60)); ImageDraw.Draw(im).text((8, 8), 'no picture', fill=(200, 200, 200), font=font); tiles.append((v, im)); continue
                x0 = y0 = 0
                if v in boxes: im, x0, y0 = cut(im, box_at(boxes[v], t))
                k = each / im.width
                if im.height * k > 900: k = 900 / im.height
                im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
                if o.ruler: ruler(im, x0, y0, k)
                tiles.append((v, im))
            w = sum(im.width for _, im in tiles) + 4 * (n - 1); h = max(im.height for _, im in tiles)
            c = Image.new('RGB', (w, h + 24), (20, 20, 20)); d = ImageDraw.Draw(c); x = 0
            for v, im in tiles: c.paste(im, (x, 24)); x += im.width + 4
            on = beat and abs((at := (t - beat[0]) / beat[1]) - round(at)) * beat[1] <= 0.5 / o.fps + 1e-6
            d.text((4, 3), f"{'count ' + names[i] + '  ' if names[i] else ''}{'/'.join(views)}  {t:.2f}s{beat_text(e['beats'], t, beat)}", fill=(120, 255, 120) if on else (255, 235, 120), font=font); cells.append(c)
        cw = max(c.width for c in cells) + 8; ch = max(c.height for c in cells) + 6; rows = max(1, min(o.rows or 99, MAX_H // ch)); per = cols * rows
        for s in range(0, len(cells), per):
            part = cells[s:s + per]; sh = Image.new('RGB', (cw * min(cols, len(part)), ch * ((len(part) + cols - 1) // cols)), (0, 0, 0))
            for i, c in enumerate(part): sh.paste(c, ((i % cols) * cw, (i // cols) * ch))
            f = os.path.join(out, f'{o.name}_{s // per + 1:02d}.jpg'); sh.save(f, quality=90); print(f, sh.size, f'{times[s]:.2f}-{times[min(len(times), s + per) - 1]:.2f} s')


if __name__ == '__main__':
    main()
