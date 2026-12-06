# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

This is the code for the IROS 2022 paper "Improving 3D Markerless Pose Estimation of Animals in the
Wild using Low-Cost Cameras" (African Robotics Unit, UCT). It is a fork of AcinoSet (ICRA 2021). The
README still describes the original AcinoSet. The repo was reworked for a low-cost setup: GoPro-style
fisheye cameras, some of them on rotating (panning) mounts with encoders. It also adds a generic
skeleton builder (`skeletons/*.pickle`) and a Tk GUI. The core method is **Full Trajectory Estimation (FTE)**.
FTE is a pyomo nonlinear program that IPOPT solves. It fits a kinematic skeleton (root xyz plus Euler
angles per joint, constant-acceleration model) to the DeepLabCut 2D keypoints of all cameras at once.
The cost is an L1 reprojection term weighted by DLC likelihood, plus a model-slack term. No network is
trained here: the 2D keypoints are precomputed DLC outputs.

## Layout

- `src/build.py`: **the runnable FTE pipeline** (`python build.py --top_dir <repo root>`). It loads
  `skeletons/new_human.pickle` (links, dofs, rest positions, markers) and builds symbolic forward kinematics
  with sympy (lambdified into pyomo expressions). It loads `data/4_cam_scene_static_sba.json`
  (despite the name, a 2-camera fisheye scene: K, D, R, t) and `data/*.h5` (DLC outputs of Cam3/Cam4,
  ~6.2k frames). It triangulates the forehead to initialise the root by linear regression, then
  optimises frames 60..159 (N=100, h=1/120 s) with IPOPT (MUMPS, limited-memory Hessian, tol 0.1).
  It writes `data/results/traj_results.pickle` (`positions` (100,15,3), `x/dx/ddx` (100,48)).
  The IPOPT path is hard-coded to `/opt/anaconda3/pkgs/ipopt-3.12.13-hfed70e2_1/bin/ipopt`, and the
  solver log goes to `<top_dir>/logs/`.
- `src/calib/`: calibration library (`calib.py`: pinhole/fisheye intrinsics, pairwise extrinsics,
  triangulation, bundle adjustment; `utils.py`: json scene/points I/O, DLC h5 to long dataframe;
  `plotting.py`: pyqtgraph-OpenGL scene viewer; `extract.py`: OpenCV manual point labelling; `app.py`:
  wrappers used by the notebooks).
- `src/pan_compensation.py`: rotates points about the vertical axis by the encoder angle
  (102000 counts/rev), which handles the panning cameras.
- `src/gui.py`: Tk GUI to build skeletons, run `build.py` and animate results. It uses
  `analyse.py` and `make_anim.py`, which contain Windows/macOS absolute paths of the authors.
- `src/*.ipynb` (TRI/SBA/EKF/FTE/calib_with_gui) and `src/all_optimizations.py`: the original AcinoSet
  cheetah pipeline. They import `lib.*`, which **no longer exists** in this repo, so they do not run as-is.
- `src/testing.py`, `src/analyse.py`: evaluation scripts with hard-coded `C://Users//...` paths.
- `data/`: bundled sample (~1.1 GB): DLC h5/csv for 2 cameras, calibration jsons and frames for several
  sessions (`sportCentreNaoya_Ex*`, `thursday_*`, `sunday_amelia`), and the authors' result
  `data/results/traj_results.pickle`.
- `conda_envs/acinoset.yml`: python 3.7.9, ipopt, pyomo, sympy, opencv, pyqtgraph 0.11, nptyping 0.3.1.

## Build / run (native)

```bash
conda env create -f conda_envs/acinoset.yml && conda activate acinoset
mkdir -p logs && cd src && python build.py --top_dir ..   # needs ipopt at the hard-coded path (edit or symlink)
```

## Docker

- `Dockerfile` (upstream, untouched; also `docker/Dockerfile.acinoset*`, `run_acinoset.sh`): unpinned
  `continuumio/miniconda3` with the Anaconda `defaults` channel, no demo entrypoint.
- `docker/Dockerfile.demo` (replication): `condaforge/mambaforge:4.12.0-0`, a conda-forge-only env pinned
  to mid-2022 (python 3.7.12, ipopt 3.14, pyomo 6.4, numpy 1.21, pandas 1.3), with ipopt symlinked to the
  path that `build.py` hard-codes. It runs headless (`QT_QPA_PLATFORM=offscreen`, `MPLBACKEND=Agg`).
- `docker/demo/run_demo.sh` (default CMD): runs `src/build.py` unmodified, then
  `docker/demo/check_result.py`. That script checks the IPOPT exit status and output shape. It computes
  the reprojection error against the DLC detections and the distance to the bundled authors' result,
  and prints `[demo] RESULT: PASS|FAIL`.

```bash
docker build --progress=plain -f docker/Dockerfile.demo -t osrr/african-robotics-unit__acinoset:demo .
docker run --rm --name osrr_acinoset osrr/african-robotics-unit__acinoset:demo
docker run --rm --name osrr_acinoset -v $PWD/out:/out osrr/african-robotics-unit__acinoset:demo  # copy results out
```

CPU only; no GPU is needed.

<!-- osrr-prebuilt-image -->
- Prebuilt image (instead of building): the fork's GitHub Actions workflow (`.github/workflows/osrr-docker.yml`)
  builds this Dockerfile on every push to `osrr-replication` and publishes it as a public package (linux/amd64):
  `docker pull ghcr.io/opensourceroboticsrepos/african-robotics-unit__acinoset:demo`
  `docker tag ghcr.io/opensourceroboticsrepos/african-robotics-unit__acinoset:demo osrr/african-robotics-unit__acinoset:demo`
  then use the same `docker run` command as above. The demo itself still runs locally (data/GPU as noted above).
