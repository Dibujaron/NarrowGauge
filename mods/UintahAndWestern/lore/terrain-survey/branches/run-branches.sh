#!/bin/sh
# Branch lines on game ground (2026-12-10; see RUN.md). From lore/terrain-survey:  sh branches/run-branches.sh [KEY ...]
# Each segment: branchseed.py (route.py town to town, fit.py) -> optimize.py. Upper segments start on the
# last tangent of the lower one, at the town where the ruling grade changes.
set -e
export UW_GROUND_CACHE=C:/Users/dibuj/dev/uw-ground-branches UW_TILES=C:/Users/dibuj/dev/uw-branch-tiles.json
export UW_DRAIN_BOX=-70000,-15000,55000,70000 UW_CREEKS="$(pwd -W)/creeks-branches;$(pwd -W)/creeks" PYTHONIOENCODING=utf-8
W=${W:-10}
seg() {   # key ruling start via [then]; XARGS: more route.py / optimize.py flags (directional ruling grades)
  # SEEDED="key ...": those keys' seeds are done (resume after a stop): straight to the optimizer
  echo " $SEEDED " | grep -q " $1 " ||   python -u branchseed.py "$1" --ruling "$2" --start="$3" --via="$4" ${5:+--then=$5} $XARGS $( [ -f branches/pass1/$1.json ] && echo --headings-from=branches/pass1/$1.json ) > "branches/$1-seed.log" 2>&1
  z=$(python -c "import json; s=json.load(open('branches/$1-seed.json')); print(s['start_z'], s['end_z'])")
  kp=$(python -c "import json; print(json.load(open('branches/$1-seed.json')).get('keep', ''))")   # town tangents
  python -u optimize.py --init "branches/$1-seed.json" --rail "branches/$1-route.json" --out "branches/$1" --ruling "$2" \
    --helpers none --keep "$kp" $XARGS --workers $W --start-z ${z% *} --end-z ${z#* } > "branches/$1.log" 2>&1
  tail -1 "branches/$1.log"
}
# where a segment ends: x, z, heading of its last tangent, rail
tail_of() { python -c "
import json, math; d=json.load(open('branches/$1.json')); x, z, r = d['x'], d['z'], d['rail']
print(f'{x[-1]:.1f},{z[-1]:.1f},{math.degrees(math.atan2(z[-1]-z[-5], x[-1]-x[-5])):.1f},{r[-1]:.1f}')"; }
want() { [ -z "$ARGS" ] || echo " $ARGS " | grep -q " $1 "; }
ARGS="$*"
# starts: the Myton track plan's ends (branchline.py), rail at the ground there. Mountain Home leaves
# north (95, not the plan's 170): on 170 the line looped round to go north (2026-12-10); the plan's lead turns with it
( want river && seg river 0.03 "-2668.2,-323.0,148.0,1562" "-28954,-3456;-55022,17782;-59697,23302" ) &
# Vernal to Dyer (2026-12-21): 4% for the empties climbing up-chainage only; the loads coming down
# (down-chainage) climb at most 3%, the main line's ruling grade (author: "once it's 3%, might as
# well be 3%"), and each m of rise is priced by the tons climbing it
VH="--ruling-up 0.04 --ruling-down 0.03 --rise-by-tons --tons 600,1300"
( want vernal-lo && seg vernal-lo 0.03 "1280.2,2985.4,54.0,1567" "6198,11668;17586,10402;45241,29013" "41953,60129" \
  && want vernal-hi && XARGS="$VH" seg vernal-hi 0.04 "$(tail_of vernal-lo)" "41953,60129" ) &
( want mtnhome-lo && seg mtnhome-lo 0.03 "-2933.4,2332.8,95.0,1578" "-13276,9291;-19052,18333;-27728,22747" "-36546,40771" \
  && want mtnhome-hi && seg mtnhome-hi 0.04 "$(tail_of mtnhome-lo)" "-36546,40771" ) &
wait
echo all done
