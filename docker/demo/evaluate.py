#!/usr/bin/env python
"""Compare the TRI / SBA / EKF / FTE reconstructions of one AcinoSet trial.

Metrics (pixels / metres), all over the frames of the run:
  * reprojection RMSE vs. the released DeepLabCut 2D keypoints (likelihood > dlc_thresh), all cameras;
  * reprojection RMSE vs. the authors' released 3D result (fte.pickle from the AcinoSet data release,
    which the README offers as "3D GT"), reprojected to every camera -- the closest available analogue
    of the paper's Table V (RMSE vs. hand-checked 3D ground truth reprojected to the 6 cameras);
  * 3D mean per-joint position error (MPJPE) vs. the same released result.
EKF is evaluated on its smoothed states (the ones save_ekf projects to 2D).
Prints the ranking and "[demo] RESULT: PASS|FAIL".
"""
import argparse
import os
import pickle
import sys
from glob import glob

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))
from lib import utils, misc  # noqa: E402
from lib.calib import project_points_fisheye  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--data_dir', required=True)
ap.add_argument('--reference', required=True, help="authors' released fte.pickle")
ap.add_argument('--start', type=int, default=70)
ap.add_argument('--end', type=int, default=170)
ap.add_argument('--thresh', type=float, default=0.5)
ap.add_argument('--methods', default='TRI SBA EKF FTE')
args = ap.parse_args()

markers = misc.get_markers()
k_arr, d_arr, r_arr, t_arr, cam_res, n_cams, scene_fpath = utils.find_scene_file(args.data_dir, verbose=False)
print(f'[eval] scene {scene_fpath}: {n_cams} cameras, resolution {cam_res}')
s0 = args.start - 1          # notebooks: start_frame -= 1 (0-based)
frames = np.arange(s0, args.end)

dlc_files = sorted(glob(os.path.join(args.data_dir, 'dlc', '*.h5')))
df = utils.load_dlc_points_as_df(dlc_files, verbose=False)
df = df[df['frame'].between(s0, args.end - 1) & (df['likelihood'] > args.thresh)]
meas = np.full((len(frames), n_cams, len(markers), 2), np.nan)
mi = {m: i for i, m in enumerate(markers)}
for f, c, m, x, y in df[['frame', 'camera', 'marker', 'x', 'y']].itertuples(index=False):
    if m in mi:
        meas[int(f) - s0, int(c), mi[m]] = (x, y)
print(f'[eval] DLC points with likelihood > {args.thresh}: {np.isfinite(meas[..., 0]).sum()}')


def load_positions(fpath, smoothed=False):
    with open(fpath, 'rb') as fh:
        d = pickle.load(fh)
    pos = np.asarray(d['smoothed_positions'] if smoothed else d['positions'], dtype=float)
    return pos, int(d.get('start_frame', s0))


def on_frames(pos, start):
    out = np.full((len(frames), len(markers), 3), np.nan)
    for j, f in enumerate(frames):
        k = f - start
        if 0 <= k < len(pos):
            out[j] = pos[k][:len(markers)]
    return out


def project(pos):
    out = np.full((len(frames), n_cams, len(markers), 2), np.nan)
    flat = pos.reshape(-1, 3)
    ok = np.isfinite(flat).all(1)
    for c in range(n_cams):
        p = np.full((len(flat), 2), np.nan)
        if ok.any():
            p[ok] = project_points_fisheye(flat[ok], k_arr[c], d_arr[c], r_arr[c], t_arr[c])
        out[:, c] = p.reshape(len(frames), len(markers), 2)
    return out


def rmse(a, b):
    e = np.linalg.norm(a - b, axis=-1)
    e = e[np.isfinite(e)]
    if not e.size:
        return np.nan, np.nan, 0, np.nan
    return np.sqrt(np.mean(e ** 2)), np.std(e) / np.sqrt(e.size), e.size, np.median(e)


ref_pos, ref_start = load_positions(args.reference)
ref = on_frames(ref_pos, ref_start)
ref2d = project(ref)
print(f'[eval] reference {args.reference}: start_frame {ref_start}, {len(ref_pos)} frames, '
      f'{np.isfinite(ref[..., 0]).any(1).sum()}/{len(frames)} frames overlap the evaluated range')

rows = {}
for name in ['REF'] + args.methods.split():
    if name == 'REF':
        pos = ref
    else:
        fpath = os.path.join(args.data_dir, name.lower(), f'{name.lower()}.pickle')
        if not os.path.exists(fpath):
            print(f'[eval] {name}: missing {fpath}')
            rows[name] = None
            continue
        p, st = load_positions(fpath, smoothed=(name == 'EKF'))
        pos = on_frames(p, st)
    p2d = project(pos)
    r_dlc = rmse(p2d, meas)
    r_ref = rmse(p2d, ref2d)
    e3 = np.linalg.norm(pos - ref, axis=-1)
    e3 = e3[np.isfinite(e3)]
    cover = np.isfinite(pos[..., 0]).mean()
    rows[name] = dict(dlc=r_dlc, ref=r_ref, mpjpe=e3.mean() if e3.size else np.nan, cover=cover)

print()
print(f"{'method':6s} {'coverage':>8s} {'RMSE vs DLC [px] (SEM, n) median':>38s} {'RMSE vs released FTE [px] (SEM, n) median':>46s} {'MPJPE vs rel. FTE [m]':>22s}")
for name, r in rows.items():
    if r is None:
        print(f'{name:6s} missing')
        continue
    label = 'relFTE' if name == 'REF' else name
    print(f"{label:6s} {r['cover']*100:7.1f}% {r['dlc'][0]:12.2f} ({r['dlc'][1]:.2f}, {r['dlc'][2]:5d}) {r['dlc'][3]:7.2f}"
          f" {r['ref'][0]:20.2f} ({r['ref'][1]:.2f}, {r['ref'][2]:5d}) {r['ref'][3]:7.2f} {r['mpjpe']:16.3f}")
print('[eval] relFTE = the authors\' released fte.pickle, for reference')

ok = [n for n in args.methods.split() if rows.get(n) is not None and np.isfinite(rows[n]['dlc'][0])]
rank_dlc = sorted(ok, key=lambda n: rows[n]['dlc'][0])
rank_ref = sorted(ok, key=lambda n: rows[n]['ref'][0])
print(f'[eval] ranking by RMSE vs DLC 2D (best first):       {" < ".join(rank_dlc)}')
print(f'[eval] ranking by RMSE vs released FTE (best first): {" < ".join(rank_ref)}')
print('[eval] paper Table V (RMSE px vs hand-checked GT, run / dive): TRI 28.24 / 76.35, EKF 3.40 / 39.40, FTE 2.76 / 38.44  -> FTE < EKF < TRI')

passed = len(ok) == len(args.methods.split())
if passed and {'TRI', 'EKF', 'FTE'} <= set(ok):
    paper_order = rows['FTE']['ref'][0] < rows['EKF']['ref'][0] < rows['TRI']['ref'][0]
    print(f'[eval] paper ordering FTE < EKF < TRI reproduced (vs released FTE): {paper_order}')
    passed = rows['FTE']['ref'][0] < rows['TRI']['ref'][0]
print(f'[demo] RESULT: {"PASS" if passed else "FAIL"}')
sys.exit(0 if passed else 1)
