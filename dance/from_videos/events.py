"""From a pile of class videos to one folder per dance: finds by the sound which videos show the same dance, and how much later each
phone started.

    python dance/from_videos/events.py VIDEO... --out OUT          (OUT outside the project: the videos show people)
    options: --pairs   only say which belong together, make nothing      --no-stills   leave the stills out (look.py is slower then)
             --beats PYTHON   a Python that has librosa (music/tools/beattrack.py needs it): also find the beats of the music

Every folder of OUT is an event as look.py, measure.py and beside.py want it: A.mp4 (the phone that started first), B.mp4, C.mp4,
event.json (how many seconds after A the others started), beats.json, and frames/ with thirty stills a second. words.json (what is
said and when) can be laid beside them.

How it decides: two phones in one room hear the same onsets. The sound of every pair is laid over each other at every shift; where they
belong together one shift stands far above all others (the 11 real pairs of the first 35 class videos: 20 to 62 times the usual
scatter; pairs that do not belong together, even with the same song: never above 14). The shift is then measured again in many pieces of
ten seconds; they agree to a few thousandths of a second.
"""
import argparse, itertools, json, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve, stft

RATE, STEP, FINE = 16000, 160, 80      # the sound, and its steps: a hundredth of a second to find a pair, half of that for the shift
SURE, CLEAR = 17.0, 2.0                # one shift stands this far above the scatter, and is this many times the next best one
OVERLAP = 8.0                          # seconds two videos must share


def onsets(path, step):
    """how suddenly it gets louder, in 16 bands of pitch, step by step"""
    fs, x = wavfile.read(path); x = x.astype(float); x /= x.std() + 1e-9
    f, _, z = stft(x, fs, nperseg=512, noverlap=512 - step); m = np.log(np.abs(z) + 1e-3); edges = np.geomspace(120, 7000, 17)
    b = np.array([m[(f >= lo) & (f < hi)].mean(0) for lo, hi in zip(edges[:-1], edges[1:])]); d = np.maximum(0, np.diff(b, axis=1))
    d -= d.mean(1, keepdims=True); return d / (d.std(1, keepdims=True) + 1e-9)


def together(X, Y):
    """(score, next best score, seconds by which the second video started later) at the best of all shifts"""
    c = sum(fftconvolve(x, y[::-1]) for x, y in zip(X, Y)) / len(X); lags = np.arange(len(c)) - (Y.shape[1] - 1); h = STEP / RATE
    shared = np.minimum(X.shape[1], Y.shape[1] + lags) - np.maximum(0, lags); ok = shared * h > OVERLAP
    if not ok.any(): return 0.0, 0.0, 0.0
    z = np.where(ok, c / np.sqrt(np.maximum(shared, 1)), -9.0); k = int(np.argmax(z)); s = z[ok].std()
    return z[k] / s, float(np.max(np.where(np.abs(lags - lags[k]) > 30, z, -9.0))) / s, lags[k] * h


def shift(X, Y, about):
    """the seconds by which the second video started later, from many pieces of ten seconds; and how many of them agree"""
    h = FINE / RATE; w, r = int(10 / h), int(0.6 / h); got = []
    for s in range(0, X.shape[1] - w, int(5 / h)):
        lo = s - int(round(about / h))
        if lo - r < 0 or lo + w + r > Y.shape[1]: continue
        c = np.array([float((X[:, s:s + w] * Y[:, lo + k:lo + k + w]).mean()) for k in range(-r, r + 1)]); k = int(np.argmax(c))
        part = 0.5 * (c[k - 1] - c[k + 1]) / (c[k - 1] - 2 * c[k] + c[k + 1] + 1e-12) if 0 < k < 2 * r else 0.0
        got.append(((c[k] - c.mean()) / (c.std() + 1e-12), (s - (lo + k - r + part)) * h))
    good = [v for q, v in got if q > 6]
    return (float(np.median(good)), len(good), len(got), max(good) - min(good)) if good else (about, 0, len(got), 0.0)


def size(path):
    q = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height:stream_side_data=rotation:format=duration', '-of', 'json', path], check=True, capture_output=True, text=True)
    j = json.loads(q.stdout); s = j['streams'][0]; w, h = s['width'], s['height']
    if any(int(d.get('rotation', 0)) % 180 for d in s.get('side_data_list', [])): w, h = h, w        # filmed upright
    return [w, h], round(float(j['format']['duration']), 2)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('videos', nargs='+'); ap.add_argument('--out'); ap.add_argument('--pairs', action='store_true')
    ap.add_argument('--no-stills', action='store_true'); ap.add_argument('--beats')
    o = ap.parse_args(); vs = [os.path.abspath(v) for v in o.videos]; name = lambda v: os.path.splitext(os.path.basename(v))[0]
    if not o.pairs and not o.out: sys.exit('--out: where the event folders go')
    project = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    if o.out and os.path.commonpath([os.path.realpath(o.out), project]) == project: sys.exit('--out lies in the project, which is public: the videos show people')
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as pool:
        wav = {v: os.path.join(tmp, f'{i}.wav') for i, v in enumerate(vs)}
        list(pool.map(lambda v: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', v, '-ac', '1', '-ar', str(RATE), wav[v]], check=True), vs))
        rough = dict(zip(vs, pool.map(lambda v: onsets(wav[v], STEP), vs))); links = {v: {} for v in vs}
        for a, b in itertools.combinations(vs, 2):
            s, second, lag = together(rough[a], rough[b])
            if s >= SURE and s >= CLEAR * second: links[a][b] = (s, lag); links[b][a] = (s, -lag)
            elif s >= 0.7 * SURE: print(f'not taken as a pair: {name(a)} and {name(b)} (score {s:.0f}, the next best shift {second:.0f})')
        groups, seen = [], set()
        for v in vs:
            if v in seen: continue
            at, todo = {v: 0.0}, [v]; seen.add(v)
            while todo:                                       # from phone to phone, over the clearest links first
                u = todo.pop(0)
                for w, (s, lag) in sorted(links[u].items(), key=lambda q: -q[1][0]):
                    if w not in seen: seen.add(w); at[w] = at[u] + lag; todo.append(w)
            groups.append(sorted(at.items(), key=lambda q: q[1]))
        fine = {v: onsets(wav[v], FINE) for g in groups if len(g) > 1 for v, _ in g}
        for n, g in enumerate(groups, 1):
            first, t0 = g[0]; views = {}; said = []
            for letter, (v, t) in zip('ABCDEFGH', g):
                minus, good, tried, spread = (0.0, 0, 0, 0.0) if v == first else shift(fine[first], fine[v], t - t0)
                views[letter] = (v, round(minus, 3)); said.append(name(v) + ('' if v == first else f' started {minus:.3f} s later ({good} of {tried} pieces agree within {spread:.3f} s)'))
            print(f'event {n:02d}: ' + '; '.join(said))
            if o.pairs: continue
            d = os.path.join(o.out, f'event{n:02d}'); os.makedirs(d, exist_ok=True); ev = {}
            for letter, (v, minus) in views.items():
                f = letter + os.path.splitext(v)[1].lower(); shutil.copyfile(v, os.path.join(d, f)); wh, length = size(v)
                ev[letter] = {'file': f, 'minus': minus, 'length': length, 'size': wh, 'was': os.path.basename(v)}
            json.dump({'views': ev, 'length': round(max(x['minus'] + x['length'] for x in ev.values()), 2)}, open(os.path.join(d, 'event.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
            if o.beats:
                track = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'music', 'tools', 'beattrack.py'); out = os.path.join(d, 'beats.json')
                q = subprocess.run([o.beats, '-P', track, wav[first], '--out', out], capture_output=True, text=True)
                if q.returncode: print('  no beats:', (q.stderr.strip().splitlines() or ['?'])[-1])
            if not o.no_stills:
                def stills(x):
                    p = os.path.join(d, 'frames', os.path.splitext(x['file'])[0]); os.makedirs(p, exist_ok=True)
                    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-threads', '2', '-i', os.path.join(d, x['file']), '-vf', 'fps=30', '-q:v', '3', os.path.join(p, '%05d.jpg')], check=True); open(os.path.join(p, 'done'), 'w').close()
                list(pool.map(stills, ev.values()))


if __name__ == '__main__': main()
