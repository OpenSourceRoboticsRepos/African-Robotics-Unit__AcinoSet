#!/bin/bash
# Headless ICRA 2021 AcinoSet baselines: runs the code of src/TRI.ipynb, SBA.ipynb, EKF.ipynb, FTE.ipynb
# (unmodified, via run_notebook.py) on one AcinoSet trial and compares the results (evaluate.py).
# Data: mount the output of docker/fetch_data.sh at /acinoset_data (read-only is fine).
set -o pipefail
TRIAL=${TRIAL:-2019_03_09/lily/run}
START_FRAME=${START_FRAME:-70}
END_FRAME=${END_FRAME:-170}
DLC_THRESH=${DLC_THRESH:-0.5}
METHODS=${METHODS:-"TRI SBA EKF FTE"}
SRC=/acinoset_data
DATE=${TRIAL%%/*}
cd /AcinoSet
if [ ! -d "$SRC/$TRIAL/dlc" ]; then
    echo "[demo] no data at $SRC/$TRIAL: run docker/fetch_data.sh <data> on the host and mount -v <data>:/acinoset_data:ro"
    echo "[demo] RESULT: FAIL"; exit 2
fi
# writable working copy in the layout the notebooks expect (../data/<date>/<animal>/<trial>, ../data/<date>/extrinsic_calib)
mkdir -p "data/$DATE/extrinsic_calib" "data/$TRIAL/dlc" /tmp/ref
cp "$SRC/$DATE"/extrinsic_calib/*.json "data/$DATE/extrinsic_calib/"
cp "$SRC/$TRIAL"/cam*.mp4 "data/$TRIAL/"
cp "$SRC/$TRIAL"/dlc/*.h5 "data/$TRIAL/dlc/"
cp "$SRC/$TRIAL/fte_pw/fte.pickle" /tmp/ref/fte.pickle
echo "[demo] trial $TRIAL, frames $START_FRAME..$END_FRAME, dlc_thresh $DLC_THRESH, methods: $METHODS"
echo "[demo] cpus visible: $(nproc), OMP_NUM_THREADS=${OMP_NUM_THREADS:-unset}"
cd src
for M in $METHODS; do
    echo "[demo] ===== $M ($M.ipynb) ====="
    T0=$(date +%s)
    python /AcinoSet/docker/demo/run_notebook.py "$M.ipynb" --trial "$TRIAL" \
        --start "$START_FRAME" --end "$END_FRAME" --thresh "$DLC_THRESH" 2>&1 | tee "/tmp/$M.log"
    RC=$?
    echo "[demo] $M exit code $RC after $(( $(date +%s) - T0 )) s"
done
grep -E "EXIT:|Number of Iterations" /tmp/FTE.log 2>/dev/null | sed 's/^/[demo] FTE IPOPT: /'
cd /AcinoSet
python docker/demo/evaluate.py --data_dir "data/$TRIAL" --reference /tmp/ref/fte.pickle \
    --start "$START_FRAME" --end "$END_FRAME" --thresh "$DLC_THRESH" --methods "$METHODS" 2>&1 | tee /tmp/eval.log
RES=$?
if [ -d /out ]; then
    cp -r "data/$TRIAL"/{tri,sba,ekf,fte} /out/ 2>/dev/null; cp /tmp/*.log /out/ 2>/dev/null
fi
exit $RES
