---
venue: ICRA
year: 2021
repo: African-Robotics-Unit__AcinoSet
url: https://github.com/African-Robotics-Unit/AcinoSet
commit: 983e436
paper: "AcinoSet: A 3D Pose Estimation Dataset and Baseline Models for Cheetahs in the Wild"
languages: Python, Jupyter Notebook, MATLAB (minor)
ros: none
upstream_docker: Dockerfile broken (unpinned continuumio/miniconda3 + Anaconda defaults; conda env create fails at the pip step, PyQt5-sip sdist needs gcc; see the IROS 2022 log of the same commit)
replication_files: CLAUDE.md, docker/Dockerfile.demo, docker/Dockerfile.demo.dockerignore, docker/fetch_data.sh, docker/demo/run_demo.sh, docker/demo/run_notebook.py, docker/demo/evaluate.py
base_image: condaforge/mambaforge:4.12.0-0
gpu_required: "no"
data: downloaded AcinoSet 2019_03_09.zip (1.34 GB public Dropbox, no account), 34 MB extracted for lily/run (6-cam SBA calibration, 6 videos, released DLC 2D h5, authors' released fte.pickle)
demo: runs the unmodified code of src/TRI, SBA, EKF and FTE.ipynb (with src/lib restored from the ICRA 2021 release commit 465c3b4) on AcinoSet trial 2019_03_09/lily/run frames 70-170 from the released DLC keypoints, then compares reprojection RMSE (6 cameras) and 3D error vs the authors' released FTE result and the DLC detections
run_command: docker/fetch_data.sh <data> && docker build --progress=plain -f docker/Dockerfile.demo -t osrr/african-robotics-unit__acinoset_icra2021:demo . && docker run --rm --cpus=3 --name osrr_acinoset_icra -v <data>:/acinoset_data:ro -v $PWD/out:/out osrr/african-robotics-unit__acinoset_icra2021:demo
result: success
result_detail: "lily/run 101 frames x 6 cams: all 4 baselines ran (TRI 2 s, SBA 104 s, EKF 5 s, FTE IPOPT optimal in 281 it / 575 s, 3 CPUs); reprojection RMSE vs authors' released FTE (px): TRI 53.1, SBA 48.0, EKF 28.3, FTE 6.4 (median 2.8 px, MPJPE 2.7 cm); paper ranking FTE < EKF < TRI (Table V) reproduced; RESULT: PASS"
fixes: restored src/lib (deleted at HEAD by the IROS 2022 rework) from the ICRA 2021 release commit 465c3b4 via GitHub tarball; conda-forge env pinned to 2021/22 instead of unpinned Anaconda env; headless runner executes notebook code cells (magics skipped, pyqtgraph viewer and labelled-video rendering no-op'd); found per-day Dropbox subfolder links to get one trial without the full dataset
image_size: 2.24 GB
build_minutes: ~5
work_minutes: ~40
date: "2026-12-06"
---

## Summary

AcinoSet is the ICRA 2021 cheetah dataset plus four 3D reconstruction baselines that work from DeepLabCut
2D keypoints: triangulation (TRI), sparse bundle adjustment (SBA), an EKF with RTS smoother, and Full
Trajectory Estimation (FTE, pyomo + IPOPT). The repository HEAD 983e436 is the IROS 2022 follow-up. It
deleted `src/lib/`, which the ICRA notebooks import, but the notebooks themselves are unchanged since the
ICRA code release (465c3b4, 2021-04-28). The replication image restores `src/lib/` from that commit.

The demo runs the four notebooks' code unmodified and headless on one public AcinoSet trial
(`2019_03_09/lily/run`, frames 70..170, `dlc_thresh` 0.5, the notebooks' own defaults). It uses the
released 2D detections, with no DLC inference or training. It then compares the results with the
authors' released 3D trajectory for that trial. All four baselines run, and FTE converges ("Optimal
Solution Found") in under 10 minutes on 3 CPU cores. The paper's ranking FTE < EKF < TRI is reproduced.

## Repository

- `src/TRI.ipynb`, `SBA.ipynb`, `EKF.ipynb`, `FTE.ipynb`: the ICRA baselines. Each writes
  `<trial>/<method>/<method>.pickle` and the per-camera reprojected 2D h5/csv files.
- `src/all_optimizations.py`: an all-in-one CLI. It is broken: `tri` is defined twice, `sba` is called
  with the wrong signature, and an undefined `points_2d_df` is used. It was not used.
- `src/lib/`: missing at HEAD. It exists at 465c3b4 (`app`, `utils`, `calib`, `sba`, `misc`, `plotting`, `vid`, ...).
- `src/build.py`, `src/calib/`, `data/` (1.1 GB human data), `skeletons/`: IROS 2022 material, not used here.
- `Dockerfile`, `docker/Dockerfile.acinoset(.cui)`: upstream, unpinned and broken (see the IROS 2022
  log of this commit: the conda pip step fails because PyQt5-sip needs gcc). It was not retried.

## Steps

1. Read the README, the notebooks and `all_optimizations.py` (18:14). The notebooks import `lib.*`, which
   is not in the checkout, and the clone is shallow. A blob-less clone of the upstream history showed that
   `src/lib/` existed until the IROS rework. A `git diff` between 465c3b4 and HEAD showed that
   `all_optimizations.py` and the four notebooks are identical, so 465c3b4 is the ICRA code and only
   `lib/` has to be restored.
2. Paper (arXiv 2103.13282), Table V: reprojection RMSE in pixels against 1000 hand-checked 3D GT points
   reprojected to the 6 cameras. Run pose: TRI 28.24, EKF 3.40, FTE 2.76. Dive pose: TRI 76.35,
   EKF 39.40, FTE 38.44. SBA is not in the table.
3. Data. The README's Dropbox folder (`/sh/kp5kmatbv5cdjx2/...`, now `/scl/fo/s5hvgihoqvkrieu8i9mtn/...`)
   only lists its contents through JavaScript, and `dl=1` on the root returns an HTML page because the
   folder is too large to zip. A public third-party script (GitHub `tediyankov/cheetah-motion`,
   `data/1.1_download_data.sh`) lists the per-day subfolder links with their secure hashes. For
   `2019_03_09`, `dl=1` gives a direct 1.34 GB zip (about 4 min). Only 34 MB of it are needed for
   `lily/run`: `extrinsic_calib/6_cam_scene_sba.json`, `cam1..6.mp4` (the notebooks read the video
   resolution, fps, frame count and camera count from them), `dlc/*.h5` (resnet152 shuffle1, the ICRA
   DLC model) and `fte_pw/fte.pickle`. The last file is the authors' released 3D result for frames
   49..199, produced later with pairwise DLC and the MA86 solver (`fte_pw/fte.log`). `docker/fetch_data.sh`
   does the download and the selective unzip.
4. Image: `docker/Dockerfile.demo` reuses the conda-forge environment of the IROS 2022 replication
   (python 3.7.12, ipopt 3.14 + MUMPS, pyomo 6.4, numpy 1.21, pandas 1.3, opencv 4.5, pyqtgraph 0.11,
   nptyping 0.3.1). That image had been removed, so this was a fresh build of about 5 min. It adds
   `src/lib` from `https://github.com/African-Robotics-Unit/AcinoSet/archive/465c3b4....tar.gz`. A
   per-Dockerfile `.dockerignore` keeps the IROS `data/` out of the context (940 kB). The build check
   prints `lib OK`.
5. Runner: `run_notebook.py` executes the code cells in one namespace. It drops `%autoreload` magics,
   re-applies the trial and frame parameters after the parameter cell, and replaces with no-ops the
   pyqtgraph 3D viewer (`plot_cheetah_reconstruction`, interactive) and `create_labeled_videos`
   (re-encodes the full videos; `--videos` re-enables it).
6. Quick run, TRI/SBA/EKF only (18:27, load average 7.7): all three ran and produced pickles. A frame
   offset check of the released FTE against the DLC detections gave the lowest median reprojection error
   (13.6 px) at shift 0, against 18.7 px and 19.8 px at shifts of -1 and +1. The start_frame
   conventions therefore match.
7. Full run (18:30 to 18:44, `--cpus=3`, `OMP_NUM_THREADS=3`, host load average 8 to 16 from other
   jobs): FTE builds a 48,460-variable NLP. IPOPT 3.14.12 with MUMPS and a limited-memory Hessian
   finished with "EXIT: Optimal Solution Found." after 281 iterations: 575 s of solve, 741 s for the
   whole notebook. The container used about 1.6 cores. Total wall time was 14.5 min.

## Result

```
[demo] TRI exit code 0 after 2 s
Optimization took 102.23 seconds          (SBA)
[demo] SBA exit code 0 after 104 s
Optimization took 2.73 seconds            (EKF)
Total number of variables............................:    48460
Number of Iterations....: 281
Optimization took 574.70 seconds          (FTE)
[demo] FTE IPOPT: EXIT: Optimal Solution Found.
[eval] scene data/2019_03_09/extrinsic_calib/6_cam_scene_sba.json: 6 cameras, resolution (2704, 1520)
[eval] DLC points with likelihood > 0.5: 7767
[eval] reference /tmp/ref/fte.pickle: start_frame 49, 151 frames, 101/101 frames overlap the evaluated range
method coverage       RMSE vs DLC [px] (SEM, n) median      RMSE vs released FTE [px] (SEM, n) median  MPJPE vs rel. FTE [m]
relFTE   100.0%        50.52 (0.52,  7767)   14.33                 0.00 (0.00, 12120)    0.00            0.000
TRI       90.4%        55.64 (0.62,  7543)    9.27                53.14 (0.46, 10956)   15.63            0.193
SBA       90.4%        53.43 (0.60,  7543)    8.04                47.99 (0.41, 10956)   14.39            0.187
EKF      100.0%        54.81 (0.54,  7767)   19.16                28.28 (0.20, 12120)   11.79            0.106
FTE      100.0%        50.39 (0.52,  7767)   13.92                 6.41 (0.04, 12120)    2.76            0.027
[eval] ranking by RMSE vs DLC 2D (best first):       FTE < SBA < EKF < TRI
[eval] ranking by RMSE vs released FTE (best first): FTE < EKF < SBA < TRI
[eval] paper Table V (RMSE px vs hand-checked GT, run / dive): TRI 28.24 / 76.35, EKF 3.40 / 39.40, FTE 2.76 / 38.44  -> FTE < EKF < TRI
[eval] paper ordering FTE < EKF < TRI reproduced (vs released FTE): True
[demo] RESULT: PASS
```

Comparison with the paper:

- **Ranking.** FTE < EKF < TRI is reproduced against the released 3D trajectory, which the README offers
  as 3D ground truth. SBA falls between EKF and TRI.
- **Magnitudes.** Our FTE is within 6.4 px RMSE (2.8 px median, 2.7 cm MPJPE) of the authors' released
  FTE. This is the same order as the paper's FTE "run" RMSE of 2.76 px, although the reference here is
  the authors' FTE and not the hand-checked GT. EKF (28 px) and TRI (53 px) are much further from the
  reference than the paper's run-pose values (3.4 px and 28 px), and closer to the dive-pose figures.
  This trial includes frames with low-likelihood or outlier detections, and the metric does not use the
  hand-labelled GT.
- **RMSE against the raw DLC detections.** Every method lands at 50 to 56 px, including the authors'
  released result (50.5 px), because a few gross DLC outliers dominate the RMSE. The medians show the
  expected pattern: TRI and SBA (8 to 9 px) fit the detections they triangulated, EKF has the largest
  bias (19 px), and FTE (13.9 px) matches the released FTE (14.3 px).

## How to reproduce

```bash
git clone -b osrr-replication-icra2021 https://github.com/OpenSourceRoboticsRepos/African-Robotics-Unit__AcinoSet.git
cd African-Robotics-Unit__AcinoSet
docker/fetch_data.sh <data>     # downloads 2019_03_09.zip (1.34 GB, public Dropbox) and extracts lily/run (34 MB)
docker build --progress=plain -f docker/Dockerfile.demo -t osrr/african-robotics-unit__acinoset_icra2021:demo .
docker run --rm --cpus=3 --name osrr_acinoset_icra -v <data>:/acinoset_data:ro -v $PWD/out:/out \
    osrr/african-robotics-unit__acinoset_icra2021:demo                       # ~15 min on 3 cores
# quick run without FTE, or another range/trial of the same day:
docker run --rm --cpus=3 --name osrr_acinoset_icra -e METHODS="TRI SBA EKF" -v <data>:/acinoset_data:ro \
    osrr/african-robotics-unit__acinoset_icra2021:demo
#   -e TRIAL=2019_03_09/lily/run -e START_FRAME=70 -e END_FRAME=170 -e DLC_THRESH=0.5
```

`out/` receives `tri/ sba/ ekf/ fte/` (pickles, .mat, per-camera reprojected h5/csv) and the logs of each notebook and of the evaluation.

## Limitations / notes

- The paper's Table V uses 1000 hand-checked 3D GT points per pose, for a "run" and a "dive" sequence
  that are not identified. The 7,588-frame 2D GT set is a separate Dropbox download. Here the reference
  is the authors' released `fte_pw/fte.pickle`, which a later FTE variant produced (pairwise DLC
  `dlc_pw`, MA86 solver, frames 49..199). The absolute numbers therefore measure agreement with the
  authors' own FTE, not with human GT, and they favour FTE by construction. The ranking among TRI, SBA
  and EKF does not depend on that.
- Linear solver: MUMPS here, MA86 in the paper. MA86 is HSL and needs a licence. IPOPT converged to the
  tolerance well inside the notebook's 3600 CPU-s cap. Runs are CPU only. The GPU was down, but none is
  needed.
- Only one trial (`lily/run`) was run. `fetch_data.sh` accepts another animal/trial of `2019_03_09`, for
  example `jules/flick1`. Other days need their own Dropbox subfolder link (see
  `tediyankov/cheetah-motion/data/1.1_download_data.sh`).
- Labelled-video rendering and the interactive 3D viewer were disabled. They are output and
  visualisation only.
- `all_optimizations.py` is broken upstream and was not run. Calibration (`calib_with_gui.ipynb`, MATLAB
  checkerboard script) and DLC were not run, as instructed.
- TRI and SBA leave 9.6% of the marker-frames NaN, where fewer than 2 cameras had likelihood > 0.5. The
  metrics ignore those entries.
- Logs are in `/data/ecervera/replication_scratch/African-Robotics-Unit__AcinoSet_icra2021/`
  (`build_demo.log`, `run_quick.log`, `run_demo.log`, `out/`). The downloaded zip is in `dl/` and the
  extracted data in `data/`.
