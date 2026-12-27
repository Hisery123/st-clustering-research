#!/usr/bin/env bash
# One command to finish everything after an interruption. Finished runs are skipped.
cd "$(dirname "$0")"; P=D:/tools/venv_official/Scripts/python; O=D:/dl_eff/off; D=D:/dl_eff/abca
z(){ for i in $2; do printf "Zhuang-ABCA-$1.0$i,"; done | sed 's/,$//'; }
S=$(z 2 "17 36 55"),$(z 3 "12 19 22"); Q='{"spatialleiden":[{"ratio":4,"knn":30}]}'
W='{"lmsd":[{"axes":"pca","self_block":true,"steps":[]},{"axes":"pca","self_block":true},{"seed":1},{"seed":2},{"seed":3},{"seed":4}]}'
( $P queue_official.py --data $D/m2.npz --out $O/ab2 --methods lmsd --which "$W" --sections $(z 2 "04 10 17 22 30 36 44 49 55 61"); $P queue_official.py --data $D/m3.npz --out $O/ab3 --methods lmsd --which "$W" --sections $(z 3 "01 04 06 09 12 16 19 22"); $P queue_official.py --limit 5400 --data $D/thin0.5.npz --out $O/thin0.5 --methods spatialleiden --which "$Q" --sections $S ) &
( for f in 0.25 0.1; do $P queue_official.py --limit 5400 --data $D/thin$f.npz --out $O/thin$f --methods spatialleiden --which "$Q" --sections $S; done ) &
wait; echo "ACCURACY DONE $(date)"; sleep 10; bash timing_queue.sh; echo "ALL DONE $(date)"
