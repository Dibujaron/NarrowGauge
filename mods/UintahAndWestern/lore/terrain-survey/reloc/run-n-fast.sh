#!/bin/sh
# 2026-12-09: the three lines of run-n.sh restarted from their checkpoints with the faster optimizer
# (banded DP, one helper mode where there can be none, before-move cache, don't-look bits, overlap
# on the moves' own stretches). n4h carries the player workload of a helper district (--helper-play).
W=7
python -u optimize.py --init reloc/n3-slow.json --rail reloc/n3-slow.json --out reloc/n3 --ruling 0.03 --helpers none --workers $W --keep '' --steps 25,12 > reloc/n3.log 2>&1 &
python -u optimize.py --init reloc/n35h-slow.json --rail reloc/n35h-slow.json --out reloc/n35h --ruling 0.03 --gmax 0.035 --workers $W --keep '' > reloc/n35h.log 2>&1 &
python -u optimize.py --init reloc/n4h-slow.json --rail reloc/n4h-slow.json --out reloc/n4h --ruling 0.03 --gmax 0.04 --helper-play 1000000 --workers $W --keep '' > reloc/n4h.log 2>&1 &
wait
echo all done
