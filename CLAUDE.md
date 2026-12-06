# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

AcinoSet (ICRA 2021, "AcinoSet: A 3D Pose Estimation Dataset and Baseline Models for Cheetahs in the
Wild", African Robotics Unit, UCT). The dataset is multi-view (6 GoPro-style fisheye cameras, 90-120 fps)
video of free-running cheetahs, with camera calibrations, released DeepLabCut 2D keypoints for every
frame, and the 3D trajectories that FTE produced. The code reconstructs 3D poses from the 2D keypoints
with four baselines:

- **TRI**: pairwise fisheye triangulation (`lib.calib.triangulate_points_fisheye`, OpenCV).
- **SBA**: sparse bundle adjustment of the triangulated points (`lib.sba`, scipy `least_squares`).
- **EKF**: extended Kalman filter plus RTS smoother on a 25-parameter rigid-body cheetah model
  (constant-acceleration model, numerical Jacobians, 3-sigma outlier rejection).
- **FTE**: Full Trajectory Estimation. This is a pyomo NLP, solved with IPOPT, over the whole
  trajectory. It uses the same kinematic model, joint-limit constraints, a redescending reprojection
  cost weighted by DLC likelihood, and a model-slack cost.

No neural network is trained here. The DLC keypoints are released with the data.

**Important:** the repository HEAD (983e436, June 2022) contains the IROS 2022 follow-up work
(`src/build.py`, `src/calib/`, a human sequence in `data/`). It **deleted `src/lib/`**, which the ICRA 2021
notebooks import. The notebooks themselves (`src/TRI.ipynb`, `SBA.ipynb`, `EKF.ipynb`, `FTE.ipynb`) and
`all_optimizations.py` are byte-identical to the ICRA code release, commit 465c3b4 (2021-04-28). The
replication image restores `src/lib/` from that commit.

## Layout (ICRA 2021 part)

- `src/{TRI,SBA,EKF,FTE}.ipynb`: one baseline each. The parameter cell defaults to
  `../data/2019_03_09/lily/run`, frames 70..170 and `dlc_thresh=0.5`. Each notebook writes
  `<trial>/<method>/<method>.pickle` (`positions` (N,20,3), plus states for EKF/FTE, with `smoothed_*`
  for EKF) and per-camera reprojected 2D h5/csv files.
- `src/lib/` (missing at HEAD, from 465c3b4): `app.py` (high-level wrappers, `save_*`, video I/O),
  `utils.py` (scene json and DLC h5 loading; `find_scene_file` walks up to `<date>/extrinsic_calib/<n>_cam_scene_sba.json`,
  where n is the number of `cam*.mp4` files in the trial folder), `calib.py`, `sba.py`, `misc.py`
  (markers, pose parameters, forward kinematics), `plotting.py` (pyqtgraph viewer), `vid.py`.
- `src/all_optimizations.py`: a CLI that runs all methods. It is **broken** at both commits: `tri` is
  defined twice and `sba` is called with the wrong signature. Use the notebooks.
- `conda_envs/acinoset.yml`: unpinned, Anaconda `defaults` channel, python 3.7.9.
- `Dockerfile`, `docker/Dockerfile.acinoset*`, `run_acinoset.sh`: upstream images with no entrypoint.
  They use unpinned miniconda3, and `conda env create` fails now (PyQt5-sip sdist needs gcc; see the
  IROS 2022 replication of this same commit).
- `src/build.py`, `src/calib/`, `data/`, `skeletons/`: IROS 2022 code and data, not used here.

## Data

The data is on a public Dropbox folder (README links, no account). Each recording day is
downloadable as a zip, for example `2019_03_09.zip` (1.34 GB). `docker/fetch_data.sh <data>` downloads it and
extracts the ~35 MB needed for `lily/run`:
`extrinsic_calib/6_cam_scene_sba.json`, `lily/run/cam[1-6].mp4`, `lily/run/dlc/*.h5` (DLC
resnet152 shuffle1), and `lily/run/fte_pw/fte.pickle`. The last file is the authors' released 3D result
for frames 49..199, made with a later pairwise-DLC FTE and the MA86 solver. The 7,588 hand-labelled
2D ground-truth frames used for the paper's Table V are a separate download and are not used here.

## Docker (replication)

```bash
docker/fetch_data.sh <data>
docker build --progress=plain -f docker/Dockerfile.demo -t osrr/african-robotics-unit__acinoset_icra2021:demo .
docker run --rm --cpus=3 --name osrr_acinoset_icra -v <data>:/acinoset_data:ro -v $PWD/out:/out \
    osrr/african-robotics-unit__acinoset_icra2021:demo
```

- `docker/Dockerfile.demo`: a conda-forge env pinned to 2021/22 (py3.7.12, ipopt 3.14 with MUMPS,
  pyomo 6.4, numpy 1.21, pandas 1.3, opencv 4.5, pyqtgraph 0.11, nptyping 0.3.1). It adds `src/lib/`
  from the GitHub tarball of commit 465c3b4. `docker/Dockerfile.demo.dockerignore` keeps the 1.1 GB IROS
  `data/` out of the build context.
- `docker/demo/run_demo.sh`: copies the trial into `data/<date>/...`, runs each notebook through
  `docker/demo/run_notebook.py`, then `docker/demo/evaluate.py`. Environment variables: `TRIAL`,
  `START_FRAME`, `END_FRAME`, `DLC_THRESH`, `METHODS`.
- `run_notebook.py` runs the notebook code cells unmodified, in order, in one namespace. It skips
  `%` magics, overrides the parameter cell from the CLI, and no-ops the interactive pyqtgraph viewer
  and the labelled-video rendering (`--videos` re-enables the latter).
- `evaluate.py` computes reprojection RMSE vs DLC (likelihood > thresh), reprojection RMSE vs the
  released `fte.pickle` over all 6 cameras (the analogue of Table V), and MPJPE vs the released result.
  It prints the method ranking and `[demo] RESULT: PASS|FAIL`. PASS means all methods ran and FTE beats TRI.
- CPU only. FTE dominates the runtime. IPOPT stops at the notebook's `max_cpu_time=3600`, which counts
  CPU seconds summed over threads.
