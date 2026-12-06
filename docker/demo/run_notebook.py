#!/usr/bin/env python
"""Run the code cells of one of the ICRA 2021 AcinoSet notebooks (src/TRI|SBA|EKF|FTE.ipynb) headless.

The notebook code is executed unmodified, cell by cell, in one namespace (like Jupyter), with only:
  * IPython magics (%load_ext autoreload, %autoreload) skipped;
  * the parameter cell (DATA_DIR / start_frame / end_frame / dlc_thresh) followed by an override
    from the command line (defaults are the notebooks' own values);
  * the interactive pyqtgraph 3D viewer (app.plot_cheetah_reconstruction) and the labelled-video
    rendering (app.create_labeled_videos, re-encodes the full-length videos) replaced by no-ops
    unless --videos is given.
Usage (cwd must be src/):  python run_notebook.py FTE.ipynb --trial 2019_03_09/lily/run --start 70 --end 170 --thresh 0.5
"""
import argparse
import json
import os
import sys
import time

ap = argparse.ArgumentParser()
ap.add_argument('notebook')
ap.add_argument('--trial', default='2019_03_09/lily/run')
ap.add_argument('--start', type=int, default=70)
ap.add_argument('--end', type=int, default=170)
ap.add_argument('--thresh', type=float, default=0.5)
ap.add_argument('--videos', action='store_true', help='also render the labelled videos')
args = ap.parse_args()

sys.path.insert(0, os.getcwd())
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.show = lambda *a, **k: None

from lib import app  # noqa: E402

app.plot_cheetah_reconstruction = lambda *a, **k: print('[runner] skipped interactive 3D viewer (plot_cheetah_reconstruction)')
if not args.videos:
    app.create_labeled_videos = lambda *a, **k: print('[runner] skipped labelled-video rendering (create_labeled_videos)')

nb = json.load(open(args.notebook))
ns = {'__name__': '__main__'}
override = (f"DATA_DIR = os.path.join(ROOT_DATA_DIR, *{args.trial.strip('/').split('/')!r})\n"
            f"start_frame = {args.start}\nend_frame = {args.end}\ndlc_thresh = {args.thresh}\n")
t_all = time.time()
for i, cell in enumerate(nb['cells']):
    if cell['cell_type'] != 'code':
        continue
    src = ''.join(cell['source'])
    src = '\n'.join(l for l in src.splitlines() if not l.lstrip().startswith(('%', '!')))
    if not src.strip():
        continue
    print(f'[runner] {args.notebook} cell {i}', flush=True)
    t0 = time.time()
    exec(compile(src, f'{args.notebook}[cell {i}]', 'exec'), ns)
    if 'DATA_DIR = os.path.join(ROOT_DATA_DIR' in src:
        exec(override, ns)
        print(f"[runner] parameters: DATA_DIR={ns['DATA_DIR']} start_frame={ns['start_frame']} "
              f"end_frame={ns['end_frame']} dlc_thresh={ns['dlc_thresh']}", flush=True)
    print(f'[runner] cell {i} done in {time.time() - t0:.1f} s', flush=True)
print(f'[runner] {args.notebook} finished in {time.time() - t_all:.1f} s', flush=True)
