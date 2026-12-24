"""Films the user's own elements with a pretend class camera, to rehearse the reading method on footwork whose answer is known.

    python fake_class.py OUT.mp4 --entries "rock step;triple step;triple step;Circle" --az 25 [--track slow] [--height 150]
                         [--dist 430] [--truth TRUTH.json]

The dancers are simple figures (view3d.py) on a wooden floor, with music, two bars of standing first. --truth writes when each
element starts and the second of every count: for the scorer only, never for the agents that read the video.
"""
import argparse, json, math, os, subprocess, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, HERE)
import model, render, view3d

G = {}
KICK_CM = 25   # how high a kicking foot is drawn (as review.py)


def _frame(i):
    t = G['b0'] + i / G['fps']                                 # seconds in the track
    beats = G['grid']['beats']; k = max(j for j in range(len(beats)) if beats[j] <= t + 1e-9)
    b = k + (t - beats[k]) / (beats[k + 1] - beats[k]) - G['start']   # beats since the dance began
    feet, lift, w = {}, {}, {}
    for d in 'LF':
        tr = G['tracks'][d]; w[d] = render.weights_at(tr, b)
        for f in 'LR':
            ft = tr['tracks'][f]; feet[f'{d}.{f}'] = ft.placement_at(b)
            for tl, rel, *_ in ft.landings[1:]:
                if rel <= b < tl:
                    lift[f'{d}.{f}'] = 5.0 * math.sin(math.pi * (b - rel) / max(1e-6, tl - rel))
                elif tl - 0.35 <= b < tl and rel >= tl:           # a step in place still lifts the foot a little
                    lift[f'{d}.{f}'] = 3.0 * math.sin(math.pi * (b - tl + 0.35) / 0.35)
            a = ft.act_at(b)
            if a['act'] == 'kick':
                lift[f'{d}.{f}'] = max(lift.get(f'{d}.{f}', 0.0), KICK_CM * a['lift'])
    img = view3d.scene(feet, w, G['cam'], lift, centre=G['centre'])
    img.save(os.path.join(G['tmp'], f'{i:05d}.jpg'), quality=92)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--entries', required=True); ap.add_argument('--az', type=float, default=0)
    ap.add_argument('--dist', type=float, default=430); ap.add_argument('--height', type=float, default=150); ap.add_argument('--track', default='slow')
    ap.add_argument('--fps', type=int, default=30); ap.add_argument('--truth')
    o = ap.parse_args()
    data = model.load(); names, ends = [], []
    for e in o.entries.split(';'):
        n, _, end = e.strip().partition('->'); names.append(n.strip()); ends.append(end.strip() or None)
    comp = model.compose(data, names, 'side', ends=ends)
    if comp['errors']: sys.exit('; '.join(comp['errors']))
    grid, audio = render.load_grid(o.track); start = render.start_beat_index(grid); sw = grid.get('swing', 0.68)
    comp = model.compose(data, names, 'side', swing=sw, ends=ends)
    pts = [(s['x'], s['y']) for s in comp['steps']] + [p[:2] for p in comp['start'].values()]
    c = ((min(p[0] for p in pts) + max(p[0] for p in pts)) / 2, (min(p[1] for p in pts) + max(p[1] for p in pts)) / 2)
    b0 = grid['beats'][start - 8]; total = render.beat_seconds(grid, start + comp['length'] + 1.5) - b0
    tmp = o.out + '.frames'; os.makedirs(tmp, exist_ok=True)
    G.update(b0=b0, fps=o.fps, grid=grid, start=start, tracks=render.build_tracks(comp, sw), centre=c, tmp=tmp,
             cam=view3d.Camera(az=o.az, dist=o.dist, height=o.height, target=(c[0], c[1], 72)))
    with Pool() as p: p.map(_frame, range(int(total * o.fps)), chunksize=8)
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-framerate', str(o.fps), '-i', os.path.join(tmp, '%05d.jpg'), '-ss', f'{b0:.3f}',
        '-t', f'{total:.3f}', '-i', audio, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-c:a', 'aac', '-shortest', o.out])
    for f in os.listdir(tmp): os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    if o.truth:
        when = lambda b: round(render.beat_seconds(grid, start + b) - b0, 3)
        out = [{'name': e['name'], 'start_state': e['start_state'], 'end_state': e['end_state'], 'free': e['free'], 'from': when(e['start']),
                'to': when(e['start'] + e['beats']), 'counts': {str(s['count']): when(s['t']) for s in comp['steps'] if s['element'] == i}}
               for i, e in enumerate(comp['elements'])]
        json.dump({'az': o.az, 'elements': out}, open(o.truth, 'w'), indent=1)
    print(o.out, f'{total:.1f} s')


if __name__ == '__main__':
    main()
