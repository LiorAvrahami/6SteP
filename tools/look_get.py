"""The pictures of a run of .github/workflows/look.yml, small, by way of the run's notices.

    python tools/look_get.py FOLDER [RUN_ID]          fetches them (needs gh, signed in; without a run, the latest one)
    python tools/look_get.py --tell FOLDER FROM TO    in the run itself: says pictures FROM to TO as notices"""
import base64, glob, json, os, subprocess, sys

REPO = 'LiorAvrahami/6SteP'
MARK = 'picture:'


def tell(folder, a, b):
    from PIL import Image
    for p in sorted(glob.glob(os.path.join(folder, '*.png')))[a:b]:
        im = Image.open(p).convert('RGB'); im = im.resize((1200, round(im.height * 1200 / im.width)))
        for quality in (80, 65, 50, 35):
            im.save('/tmp/small.jpg', quality=quality, optimize=True)
            if os.path.getsize('/tmp/small.jpg') < 46000: break
        print(f'::notice title={os.path.basename(p)}::{MARK}' + base64.b64encode(open('/tmp/small.jpg', 'rb').read()).decode())


def api(path):
    return json.loads(subprocess.run(['gh', 'api', f'repos/{REPO}/{path}'], check=True, capture_output=True, text=True).stdout)


def fetch(folder, run=None):
    run = run or api('actions/workflows/look.yml/runs?per_page=1')['workflow_runs'][0]['id']
    os.makedirs(folder, exist_ok=True)
    for job in api(f'actions/runs/{run}/jobs')['jobs']:
        print(job['name'], job['status'], job['conclusion'], [(s['name'], s['conclusion']) for s in job['steps'] if s['conclusion'] not in ('success', 'skipped', None)])
        for n in api(f'check-runs/{job["id"]}/annotations?per_page=100'):
            if n['message'].startswith(MARK):
                name = os.path.join(folder, n['title'].replace('.png', '.jpg'))
                with open(name, 'wb') as f: f.write(base64.b64decode(n['message'][len(MARK):]))
                print('  ', name)
            else: print('  ', n['annotation_level'], n['title'] or '', n['message'][:300])


if __name__ == '__main__':
    if sys.argv[1] == '--tell': tell(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    else: fetch(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
