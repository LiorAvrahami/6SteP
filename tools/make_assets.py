"""Builds the non-code assets of the 6SteP app from the dance and music project: skeletons, compositions, tracks with
their beat grids and tempo variants, and the metronome sounds. Run from anywhere: python tools/make_assets.py
(the launcher icon is made by design/make_icon.py)."""
import os, json, shutil, math, wave, struct
import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
SW = os.path.dirname(HERE)   # the project root: dance/, music/ and tools/ (this file) live here
R = SW                       # the Android project shares that root (app/, design/)
A = os.path.join(R, 'app', 'src', 'main', 'assets')
RES = os.path.join(R, 'app', 'src', 'main', 'res')
for d in ['dance/beatgrids', 'music']:
    os.makedirs(os.path.join(A, d), exist_ok=True)
for d in ['raw']:
    os.makedirs(os.path.join(RES, d), exist_ok=True)

# ---- dance data: skeletons as they are; compositions with the "daily exercise" name the app looks for
# an element still being built in the editor (no steps for a dancer, a bad count label) must not reach the app
import sys as _sys
_sys.path.insert(0, os.path.join(SW, 'dance'))
import model as _model
_unfinished = [f"{e['name']} [from {e['start_state']}, free {_model.feet_key(_model.free_start(e))}]: {_model.element_problem(e)}"
               for e in _model.load()['elements'] if _model.element_problem(e)]
if _unfinished:
    _sys.exit('REFUSING: elements not finished in the editor would reach the app:\n  ' + '\n  '.join(_unfinished))
# nor must a composition that can no longer be danced: when an element changes under it (the yoyo's last step went on
# 2026-11-16, so it ended on the other foot) the daily exercise and the launcher's quick recap show nothing on the phone
_doc = json.load(open(os.path.join(SW, 'dance', 'compositions.json'), encoding='utf-8'))   # fails here on broken JSON
_subs = _doc.get('sub_compositions', [])
_data = _model.load()
def _errors(c):
    return _model.compose(_model.of_course(_data, c.get('course')), _model.composition_sequence(c, _subs), c.get('start_state', 'side'), ends=_model.composition_ends(c, _subs))['errors']
_broken = [f"{c['name']}: " + '; '.join(_errors(c)) for c in _doc.get('compositions', []) if _errors(c)]
if _broken:
    _sys.exit('REFUSING: compositions that cannot be danced would reach the app (fix dance/compositions.json, nothing was written):\n  ' + '\n  '.join(_broken))
for _c in _subs:   # a building block that cannot be danced only loses its row in Explore: say so, and go on
    if _errors(_c):
        print(f"  warning: the building block {_c['name']!r} cannot be danced: " + '; '.join(_errors(_c)))
# the app reads a pair of files per course (dance/courses.py: the user's elements of that course, and the drafts from the class
# videos that they have not taken over yet, marked as such). The default course's pair keeps the old names, and is what it was
# before there were courses: nothing that is added to another course can change it.
import courses as _courses
_doc_courses = _courses.load()
_unknown = sorted({c for c in [e.get('course') for e in _data['elements']] + [c.get('course') for c in _doc.get('compositions', []) + _subs] if c and c not in _courses.ids()})
if _unknown:
    _sys.exit(f'REFUSING: no such course (dance/courses.json): {", ".join(_unknown)}')
_built = {c['id']: _courses.build(c['id']) for c in _doc_courses['courses']}
_wrong = [f"{c['name']}: {x}" for c in _doc_courses['courses'] for x in _built[c['id']][3]]
if _wrong:
    _sys.exit('REFUSING: the app would not dance what the editor dances (nothing was written):\n  ' + '\n  '.join(_wrong))
_listed = []
for _c in _doc_courses['courses']:
    _sk, _co, _left, _ = _built[_c['id']]
    _main = _c['id'] == _doc_courses['default']; _dir = 'dance' if _main else 'dance/' + _c['id']
    os.makedirs(os.path.join(A, _dir), exist_ok=True)
    with open(os.path.join(A, _dir, 'skeletons.json'), 'w', encoding='utf-8') as _f:
        json.dump(_sk, _f, ensure_ascii=False, **({'indent': 1} if _main else {'separators': (',', ':')})); _f.write('\n')
    if _main and _co == _doc:   # as written: revisions, quiet entries
        shutil.copyfile(os.path.join(SW, 'dance', 'compositions.json'), os.path.join(A, 'dance', 'compositions.json'))
    else:
        with open(os.path.join(A, _dir, 'compositions.json'), 'w', encoding='utf-8') as _f:
            json.dump(_co, _f, indent=1, ensure_ascii=False); _f.write('\n')
    for _x in _left:
        print(f"  warning: {_c['name']}: a draft dance that no longer fits together stays out: {_x}")
    _picks = _courses.picks(_c, _sk['elements'])
    _listed.append({**{k: _c[k] for k in ('id', 'name', 'color') if k in _c}, **({'elements': _picks} if _picks is not None else {}), 'skeletons': _dir + '/skeletons.json', 'compositions': _dir + '/compositions.json'})
with open(os.path.join(A, 'dance', 'courses.json'), 'w', encoding='utf-8') as _f:
    json.dump({'default': _doc_courses['default'], 'courses': _listed}, _f, indent=1, ensure_ascii=False); _f.write('\n')
for _d in os.listdir(os.path.join(A, 'dance')):   # the folder of a course that is gone, or has another id now
    if _d not in _courses.ids() and os.path.exists(os.path.join(A, 'dance', _d, 'skeletons.json')): shutil.rmtree(os.path.join(A, 'dance', _d))

# ---- music and beat grids
# The order here is the order the songs are stored in, and so the order "Play all" goes through them: it starts with the
# first and comes back to it after the last (user 2026-11-21: Slow Your Roll, then Sunday Reflection, then Hot Swing).
TR = [
    ('slow', '16 - Laughing Manny - Slow Your Roll (123bpm)', 'Slow Your Roll', 'Laughing Manny & The Swinging Dicks', 'CC BY-NC-SA'),
    ('sunday', '15 - Laughing Manny - Sunday Reflection (127bpm)', 'Sunday Reflection', 'Laughing Manny & The Swinging Dicks', 'CC BY-NC-SA'),
    ('hot', 'Hot Swing - Kevin MacLeod - 5min loop (144bpm, CC BY)', 'Hot Swing', 'Kevin MacLeod (incompetech.com)', 'CC BY 4.0'),
]
tracks = []
for key, base, title, artist, lic in TR:
    shutil.copyfile(os.path.join(SW, 'music', 'chosen', base + '.mp3'), os.path.join(A, 'music', key + '.mp3'))
    g = json.load(open(os.path.join(SW, 'music', 'chosen', base + ' - beatgrid.json'), encoding='utf-8'))
    slim = {k: g[k] for k in ('bpm', 'beat', 't0', 'swing', 'duration', 'beats', 'bars') if k in g}
    json.dump(slim, open(os.path.join(A, 'dance', 'beatgrids', key + '.json'), 'w'))
    diff = {'slow': 'hard: the tempo moves, the band plays with the beat', 'sunday': 'steady', 'hot': 'steady (sequenced)'}.get(key, 'steady')
    tracks.append({'key': key, 'title': title, 'artist': artist, 'licence': lic, 'bpm': round(g['bpm'], 1), 'duration': g['duration'], 'file': 'music/' + key + '.mp3', 'grid': 'dance/beatgrids/' + key + '.json',
                   'difficulty': diff, 'grid_kind': g.get('grid', 'fixed')})
# ---- tempo variants: the same music time-stretched offline (music/tools/make_variants.py, Rubber Band R3), pitch unchanged.
# Offset 0 is the original file; a beat of the track's grid lands at beats[i] / tempo seconds in a variant file.
VAR = os.path.join(SW, 'music', 'variants')
manifest = json.load(open(os.path.join(VAR, 'variants.json'), encoding='utf-8')) if os.path.exists(os.path.join(VAR, 'variants.json')) else {}
for t in tracks:
    key = t['key']; vs = []
    for v in sorted(manifest.get(key, {}).get('variants', []), key=lambda v: v['offset']):
        if v.get('check', 'pass') != 'pass':
            print('  skipping a variant that failed its check:', key, v['offset']); continue
        if v['offset'] == 0:
            vs.append({'offset': 0, 'bpm': t['bpm'], 'tempo': 1.0, 'file': t['file']}); continue
        src = os.path.join(SW, 'music', v['file'].replace('/', os.sep)); dst_name = f"{key}_{v['offset']}.mp3"
        shutil.copyfile(src, os.path.join(A, 'music', dst_name))
        vs.append({'offset': v['offset'], 'bpm': round(v['bpm'], 2), 'tempo': round(v['tempo'], 6), 'file': 'music/' + dst_name})
    if not any(v['offset'] == 0 for v in vs): vs.insert(0, {'offset': 0, 'bpm': t['bpm'], 'tempo': 1.0, 'file': t['file']})
    t['variants'] = vs
json.dump({'tracks': tracks}, open(os.path.join(A, 'dance', 'tracks.json'), 'w'), indent=1)

# ---- the songs the app knows the beats of but does not bring along (music/mapped/songs.json, user 2026-11-19: "the other
# songs such as "like it is" the user will have to download themselves"): the listener adds their own copy with the song
# menu's "Upload". The app recognises the copy by the song's onset curve (music/tools/onset_curve.py) and plays it on
# the song's beat grid. Only the grid and the curve ship: the rhythm, never the audio.
MAPPED = os.path.join(SW, 'music', 'mapped')
os.makedirs(os.path.join(A, 'dance', 'onsets'), exist_ok=True)
known = []
for s in json.load(open(os.path.join(MAPPED, 'songs.json'), encoding='utf-8'))['songs']:
    key = s['key']
    if key in [t['key'] for t in tracks] or key in [k['key'] for k in known]:
        _sys.exit('REFUSING: two songs with the key %r (music/mapped/songs.json)' % key)
    g = json.load(open(os.path.join(MAPPED, s['grid']), encoding='utf-8'))
    o = json.load(open(os.path.join(MAPPED, s['onsets']), encoding='utf-8'))
    json.dump({k: g[k] for k in ('bpm', 'beat', 't0', 'swing', 'duration', 'beats', 'bars') if k in g}, open(os.path.join(A, 'dance', 'beatgrids', key + '.json'), 'w'))
    json.dump({'rate': o['rate'], 't0': o['t0'], 'values': o['values']}, open(os.path.join(A, 'dance', 'onsets', key + '.json'), 'w'), separators=(',', ':'))
    known.append({'key': key, 'title': s['title'], 'artist': s.get('artist', ''), 'bpm': round(g['bpm'], 1), 'duration': g['duration'],
                  'grid': 'dance/beatgrids/' + key + '.json', 'onsets': 'dance/onsets/' + key + '.json', 'difficulty': s.get('difficulty', '')})
json.dump({'songs': known}, open(os.path.join(A, 'dance', 'songs.json'), 'w'), indent=1)

# ---- metronome sounds: a snare drum (the 1) and a closed hi-hat (the & and the 2), synthesised, 44.1 kHz 16-bit mono
def wav(path, samples):
    s = np.clip(samples, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100)
        w.writeframes((s * 32767).astype('<i2').tobytes())
sr = 44100
def finish(x, peak_db, fade_out):
    """1 ms linear fade-in and a raised-cosine fade-out (seconds) that ends on exactly 0, then the peak set to peak_db dBFS."""
    i, o = int(sr * 0.001), int(sr * fade_out)
    x[:i] *= np.arange(i) / i
    x[-o:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, o))
    return x / np.abs(x).max() * 10 ** (peak_db / 20)
bp = lambda lo, hi, x: signal.sosfiltfilt(signal.butter(2, [lo, hi], 'bandpass', fs=sr, output='sos'), x)
# snare: a drum body of two decaying partials (185 and 340 Hz, as in the 808) whose pitch starts a fifth high and settles
# within 10 ms, plus the "snares": white noise from 1.5 kHz up with a 2.5-5 kHz crack, a sharp 6 ms snap and a 38 ms tail.
# The noise carries 4 dB more energy than the body, which is what separates a snare from a tom.
ts = np.arange(int(sr * 0.2)) / sr
def partial(f0, tau): return np.sin(2 * np.pi * f0 * (ts + 0.5 * 0.003 * (1 - np.exp(-ts / 0.003)))) * np.exp(-ts / tau)
body = partial(185, 0.028) + 0.7 * partial(340, 0.02)
white = np.random.RandomState(6).randn(len(ts))
snares = (bp(1500, 9000, white) + 0.5 * bp(2500, 5000, white)) * (np.exp(-ts / 0.038) + 0.6 * np.exp(-ts / 0.006))
snares *= np.sqrt(np.sum(body ** 2) / np.sum(snares ** 2)) * 10 ** (4 / 20)
wav(os.path.join(RES, 'raw', 'snare.wav'), finish(body + snares, -1, 0.02))
# closed hi-hat, the 808 recipe: six square waves summed, high-passed at 7 kHz and band-passed 8-11 kHz (the metallic
# cluster), then a fast decay (11 ms time constant, -40 dB after ~50 ms) with an extra 2 ms snap; a bit quieter than the snare
tb = np.arange(int(sr * 0.3)) / sr
bank = sum(signal.square(2 * np.pi * f * tb) for f in (205.3, 304.4, 369.6, 522.7, 540.0, 800.0))
metal = bp(8000, 11000, signal.sosfiltfilt(signal.butter(4, 7000, 'high', fs=sr, output='sos'), bank))
th = np.arange(int(sr * 0.075)) / sr
hat = metal[len(tb) // 2:len(tb) // 2 + len(th)] * (np.exp(-th / 0.011) + 0.5 * np.exp(-th / 0.002))
wav(os.path.join(RES, 'raw', 'hihat.wav'), finish(hat, -4, 0.015))
for old in ('thump.wav', 'tick.wav'):  # the previous kick-like thump and sine tick
    if os.path.exists(os.path.join(RES, 'raw', old)): os.remove(os.path.join(RES, 'raw', old))

# ---- the launcher icon is not made here: design/make_icon.py draws it (the user's design, since v11). The five
# workshop options in design/icons/option*.png were drawn by an earlier version of this script and are kept as they are.

print('assets ready:', len(tracks), 'tracks,', len(known), 'more that the listener can add,', sum(os.path.getsize(os.path.join(A, 'music', f)) for f in os.listdir(os.path.join(A, 'music'))) // 1048576, 'MB of music in', len(os.listdir(os.path.join(A, 'music'))), 'files')
