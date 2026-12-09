#!/bin/sh
# 2026-12-09 evening: new main lines under the sidehill/cliff prices (OPTIMIZER.md, "Sidehill and cliff
# work"), from fresh global routes on the full 2.5 km corridor. Termini from opth5; the route ends where
# its fixed Myton tangent begins (the PI at -786,-2115; rail 1571.3 there on opth5).
#   n3   3% throughout, no helpers            (seed: route r3)
#   n35h 3% ruling, helper districts to 3.5%  (seed: route r35)
#   n4h  3% ruling, helper districts to 4%    (seed: route r35; r4 fitted was over 4% on its tight curves)
# Nothing kept by km (--keep ''): the old S-curve set piece is not kept (author, 2026-12-09: "nice but we can do better").
# usage (from lore/terrain-survey): sh reloc/run-n.sh
set -e
FIT="--tol 25 --rmin 60 --rmax 300 --min-tangent 0 --wiggle 0 --vdev 0 --widen 0 --drop 0"
for g in 3 35 4; do
  python -u route.py --out reloc/r$g --ruling 0.0$g --end=-786,-2115,1571.3 > reloc/r$g.log 2>&1
  python -u fit.py reloc/r$g.json --out reloc/r$g-fit $FIT > reloc/r$g-fit.log 2>&1
  python -u seedsplice.py reloc/r$g-fit.json reloc/opth5.json reloc/r$g-seed.json
done
W=7
python -u optimize.py --init reloc/r3-seed.json --rail reloc/r3.json --out reloc/n3 --ruling 0.03 --helpers none --workers $W --keep '' > reloc/n3.log 2>&1 &
python -u optimize.py --init reloc/r35-seed.json --rail reloc/r35.json --out reloc/n35h --ruling 0.03 --gmax 0.035 --workers $W --keep '' > reloc/n35h.log 2>&1 &
python -u optimize.py --init reloc/r35-seed.json --rail reloc/r35.json --out reloc/n4h --ruling 0.03 --gmax 0.04 --workers $W --keep '' > reloc/n4h.log 2>&1 &
wait
echo all done
