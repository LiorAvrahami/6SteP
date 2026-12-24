"""Stills from a video, laid out on sheets with the time under each, for an agent (or a person) to read.

    python sheets.py VIDEO OUT_DIR --from 12 --to 20 --fps 6                    # a stretch, six stills a second
    python sheets.py VIDEO OUT_DIR --times 12.30,12.71,13.12 --names 1,2,3      # chosen moments, named (the counts)
    options: --crop x,y,w,h (in the video's own pixels, or fractions 0..1)   --cols 3   --tile 620 (width of a still)
             --rows 3 (a new sheet after that many rows)   --prefix NAME

Prints the sheets it wrote. A still is the frame nearest the time asked for.
"""
import argparse, json, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont


def probe(video):
    j = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'stream=width,height,avg_frame_rate:format=duration:stream_side_data=rotation', '-of', 'json', video]))
    s = j['streams'][0]; w, h = s['width'], s['height']
    rot = next((int(d['rotation']) for d in s.get('side_data_list', []) if 'rotation' in d), 0)
    if rot % 180: w, h = h, w                                  # a phone's upright video: ffmpeg turns the frames by itself
    a, b = s['avg_frame_rate'].split('/')
    return w, h, float(a) / float(b or 1), float(j['format']['duration'])


def still(video, t, crop, width, path):
    vf = (f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}," if crop else '') + f"scale={width}:-2:flags=lanczos"
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-ss', f'{max(0, t):.3f}', '-i', video, '-frames:v', '1', '-vf', vf, path])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video'); ap.add_argument('out')
    ap.add_argument('--from', dest='a', type=float); ap.add_argument('--to', dest='b', type=float); ap.add_argument('--fps', type=float, default=4)
    ap.add_argument('--times'); ap.add_argument('--names'); ap.add_argument('--crop'); ap.add_argument('--cols', type=int, default=3)
    ap.add_argument('--rows', type=int, default=3); ap.add_argument('--tile', type=int, default=620); ap.add_argument('--prefix', default='sheet')
    o = ap.parse_args()
    w, h, rate, dur = probe(o.video)
    if o.times: times = [float(x) for x in o.times.split(',')]
    else:
        a = o.a or 0.0; b = min(dur, o.b if o.b is not None else dur); n = int((b - a) * o.fps) + 1
        times = [a + i / o.fps for i in range(n) if a + i / o.fps < dur - 0.02]
    names = o.names.split(',') if o.names else [''] * len(times)
    crop = None
    if o.crop:
        c = [float(x) for x in o.crop.split(',')]
        if max(c) <= 1.0: c = [c[0] * w, c[1] * h, c[2] * w, c[3] * h]
        crop = [int(v) // 2 * 2 for v in c]
    os.makedirs(o.out, exist_ok=True)
    font = ImageFont.load_default(20); per = o.cols * o.rows
    with tempfile.TemporaryDirectory() as tmp:
        for s in range(0, len(times), per):
            tiles = []
            for i, t in enumerate(times[s:s + per]):
                p = os.path.join(tmp, f'{i}.png'); still(o.video, t, crop, o.tile, p); tiles.append(Image.open(p).convert('RGB'))
            th = tiles[0].height + 28; rows = (len(tiles) + o.cols - 1) // o.cols
            sheet = Image.new('RGB', (o.cols * (o.tile + 6), rows * (th + 6)), (20, 20, 20)); d = ImageDraw.Draw(sheet)
            for i, im in enumerate(tiles):
                x, y = (i % o.cols) * (o.tile + 6), (i // o.cols) * (th + 6); sheet.paste(im, (x, y + 28))
                nm = names[s + i]; d.text((x + 6, y + 3), f"{'count ' + nm + '   ' if nm else ''}{times[s + i]:.2f} s", fill=(255, 235, 120), font=font)
            f = os.path.join(o.out, f'{o.prefix}_{s // per + 1:02d}.jpg'); sheet.save(f, quality=90); print(f, sheet.size)


if __name__ == '__main__':
    main()
