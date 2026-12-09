#!/bin/sh
# 2026-12-09: n3b / n35hb resumed from their round-9 checkpoints (the terminal closed at round ~15
# and took every run with it). Copies of the
# checkpoints: reloc/n3b-ck1.json, reloc/n35hb-ck1.json.
W=11
python -u optimize.py --init reloc/n3b-ck1.json --rail reloc/n3b-ck1.json --out reloc/n3b --ruling 0.03 --helpers none --workers $W --keep '' > reloc/n3b.log 2>&1 &
python -u optimize.py --init reloc/n35hb-ck1.json --rail reloc/n35hb-ck1.json --out reloc/n35hb --ruling 0.03 --gmax 0.035 --workers $W --keep '' > reloc/n35hb.log 2>&1 &
wait
echo all done
