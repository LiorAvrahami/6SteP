"""Reading and writing the elements at the same time, as the editor's server does when it answers several requests at once:
python dance/editor/test/test_files.py (it works on a copy in a temporary folder)"""
import os, shutil, sys, tempfile, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import model


def main(seconds=2.0):
    with tempfile.TemporaryDirectory() as top:
        path = os.path.join(top, 'skeletons'); shutil.copytree(model.SKELETONS, path)
        whole = model.load(path); fewer = {**whole, 'elements': whole['elements'][: len(whole['elements']) // 2]}; sizes = {len(whole['elements']), len(fewer['elements'])}
        wrong, until, reads = [], time.time() + seconds, [0]
        def write():
            while time.time() < until and not wrong:
                for d in (fewer, whole): model.save({**d}, path)
        def read():
            while time.time() < until and not wrong:
                try:
                    if len(model.load(path)['elements']) not in sizes: wrong.append('half a folder was read')
                    model.skeletons_version(path); reads[0] += 1
                except Exception as e: wrong.append(repr(e))
        threads = [threading.Thread(target=write)] + [threading.Thread(target=read) for _ in range(4)]
        for t in threads: t.start()
        for t in threads: t.join()
        assert not wrong, wrong[0]
    print(f'{reads[0]} readings while the files were being written, all whole')


if __name__ == '__main__': main()
