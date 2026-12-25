"""The pictures of a run of .github/workflows/look.yml, small, by way of the run's log.

    python tools/look_get.py FOLDER [RUN_ID]    fetches them (needs gh, signed in; without a run, the latest one)
    python tools/look_get.py --tell FOLDER      in the run itself: writes the pictures into the log"""
import base64, glob, json, os, re, subprocess, sys

REPO = 'LiorAvrahami/6SteP'
MARK = 'picture:'


def tell(folder):
    from PIL import Image
    for p in sorted(glob.glob(os.path.join(folder, '*.png'))):
        im = Image.open(p).convert('RGB'); im.resize((1200, round(im.height * 1200 / im.width))).save('/tmp/small.jpg', quality=82, optimize=True)
        text = base64.b64encode(open('/tmp/small.jpg', 'rb').read()).decode()
        for i in range(0, len(text), 3000): print(f'{MARK}{os.path.basename(p)[:-4]}.jpg:{text[i:i + 3000]}')   # short lines: long ones are cut


def gh(path):
    return subprocess.run(['gh', 'api', f'repos/{REPO}/{path}'], check=True, capture_output=True).stdout


def fetch(folder, run=None):
    run = run or json.loads(gh('actions/workflows/look.yml/runs?per_page=1'))['workflow_runs'][0]['id']
    os.makedirs(folder, exist_ok=True)
    for job in json.loads(gh(f'actions/runs/{run}/jobs'))['jobs']:
        print(job['name'], job['status'], job['conclusion'], [s['name'] for s in job['steps'] if s['conclusion'] == 'failure'])
        log = gh(f'actions/jobs/{job["id"]}/logs').decode('utf-8', 'replace'); pictures = {}
        for line in log.splitlines():
            m = re.search(re.escape(MARK) + r'([\w-]+\.jpg):([A-Za-z0-9+/=]+)$', line)
            if m: pictures[m.group(1)] = pictures.get(m.group(1), '') + m.group(2)
            elif re.search(r'(picture \d|tapped |nothing to tap|no crash|the app crashed|FATAL)', line): print('  ', re.sub(r'^\S+Z ', '', line)[:200])
        for name, text in pictures.items():
            with open(os.path.join(folder, name), 'wb') as f: f.write(base64.b64decode(text))
            print('  ', os.path.join(folder, name))


if __name__ == '__main__':
    if sys.argv[1] == '--tell': tell(sys.argv[2])
    else: fetch(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
