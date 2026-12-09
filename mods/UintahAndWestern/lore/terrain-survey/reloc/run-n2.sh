#!/bin/sh
# 2026-12-09, late: n3 / n35h again after two creek fixes (OPTIMIZER.md): the route search prices
# creek trestles and openings as the optimizer does, and no formation below a creek's bed within
# 25 m of its channel. Fast optimizer. Old lines kept as n3 / n35h.
set -e
FIT="--tol 25 --rmin 60 --rmax 300 --min-tangent 0 --wiggle 0 --vdev 0 --widen 0 --drop 0"
for g in 3 35; do
  python -u route.py --out reloc/r${g}b --ruling 0.0$g --end=-786,-2115,1571.3 > reloc/r${g}b.log 2>&1
  python -u fit.py reloc/r${g}b.json --out reloc/r${g}b-fit $FIT > reloc/r${g}b-fit.log 2>&1
  python -u seedsplice.py reloc/r${g}b-fit.json reloc/opth5.json reloc/r${g}b-seed.json
done
W=10
python -u optimize.py --init reloc/r3b-seed.json --rail reloc/r3b.json --out reloc/n3b --ruling 0.03 --helpers none --workers $W --keep '' > reloc/n3b.log 2>&1 &
python -u optimize.py --init reloc/r35b-seed.json --rail reloc/r35b.json --out reloc/n35hb --ruling 0.03 --gmax 0.035 --workers $W --keep '' > reloc/n35hb.log 2>&1 &
wait
echo all done
