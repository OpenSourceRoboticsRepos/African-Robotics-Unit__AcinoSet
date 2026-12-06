#!/bin/bash
# Download one public AcinoSet recording day (2019_03_09, ~1.34 GB zip, public Dropbox link from the
# README, no account) and extract only what the ICRA 2021 baselines need for one trial (~35 MB):
#   <data>/2019_03_09/extrinsic_calib/6_cam_scene_sba.json   (SBA-refined 6-camera fisheye calibration)
#   <data>/2019_03_09/lily/run/cam[1-6].mp4                   (videos: read for resolution/fps/#frames)
#   <data>/2019_03_09/lily/run/dlc/*.h5                       (released DeepLabCut 2D keypoints)
#   <data>/2019_03_09/lily/run/fte_pw/fte.pickle              (authors' released 3D result, reference)
# Usage: docker/fetch_data.sh <data> [animal/trial]    (default lily/run)
set -euo pipefail
DEST=${1:?usage: fetch_data.sh <data> [animal/trial]}
TRIAL=${2:-lily/run}
URL='https://www.dropbox.com/scl/fo/s5hvgihoqvkrieu8i9mtn/AApyWU6RmSa7XyF_mf76lo4/2019_03_09?rlkey=g19j1jwqv3cgsdvt9kh7nti6y&dl=1'
mkdir -p "$DEST/2019_03_09"
ZIP="$DEST/2019_03_09.zip"
if [ ! -s "$ZIP" ]; then
    echo "[fetch] downloading 2019_03_09.zip (~1.34 GB)"
    curl -fL --retry 3 -o "$ZIP.part" "$URL" && mv "$ZIP.part" "$ZIP"
fi
file -L "$ZIP" | grep -q 'Zip archive' || { echo "[fetch] not a zip (Dropbox error page?)"; exit 1; }
unzip -q -o "$ZIP" -d "$DEST/2019_03_09" 'extrinsic_calib/6_cam_scene*.json' \
    "$TRIAL/cam*.mp4" "$TRIAL/dlc/*.h5" "$TRIAL/fte_pw/fte.pickle" "$TRIAL/fte_pw/reconstruction_params.json"
echo "[fetch] extracted to $DEST/2019_03_09 ($(du -sh "$DEST/2019_03_09" | cut -f1)); the zip can be deleted"
