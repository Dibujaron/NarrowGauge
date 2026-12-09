"""Choose the ruling grade of each summit the way Wellington would (Economic Theory of the Location
of Railways, 1877, ch. on grades): build each summit at 3% and at 4%, and add to each the
capitalised cost of working the traffic over it. The cheaper sum wins, summit by summit.

usage: python wellington.py A3.json B4.json [more lines...]
       each a line from optimize.py (--ruling 0.03 or 0.04; ruling read from its params).

Build cost per summit comes from the line itself (cost.py's prices, the 3%-tier penalty left out:
that was the placeholder this replaces). The line is cut into two summits at the low point in
Nine Mile Canyon (Soldier Creek: Wellington to there; Gate Canyon: there to Myton).

Working cost. Ruling grade sets the tonnage of every train in the direction that climbs it:
trailing tons = TE / (20 lb/ton per % + 5 rolling) - engine and tender (lore/progression.md: a
Kn-35 takes ~410 t on 3%, ~280 t on 4%). A climb steeper than 3% is worked one of two ways,
whichever is cheaper:
  - more, shorter trains over the whole line in that direction, or
  - a helper engine on that climb (cut in at the foot, back light), plus its standing cost and a
    helper station.
Units: the price of digging 1 m3 of earth (~$0.30 in 1900), so a narrow-gauge train-km at
~$0.40 (Wellington's ~$1 per train-mile, less for a light 3 ft road) is ~1.3. Traffic is the T5
design traffic of lore/progression.md: westbound (toward Wellington) ~40 loaded ore cars a day at
~33 t; eastbound coal, merchandise and the empties, ~600 t. Capitalised at 6% (borrowed money).
All of these are rough and are printed with the result; change them on the command line.
"""
import argparse, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cost
from cost import Layout, PRICE

SPLIT = (-16561.1, -42948.6)     # Nine Mile Canyon low point (g21 km 61.45, rail 1764.9)
NAMES = ('Soldier Creek', 'Gate Canyon')

def rating(g, te, eng):
    return te / (20.0 * g * 100 + 5.0) - eng

def breakdown(f):
    """Per-station build and running cost (cost.py's prices, no penalty above the ruling grade),
    and per-station compensated grade."""
    x, z = np.array(f['x']), np.array(f['z']); e = np.array(f['rail']); g0 = np.array(f['ground'])
    st = np.array(f['state']); s = np.array(f['km']) * 1e3; ds = np.r_[np.diff(s), 0]
    wt = np.r_[np.diff(s) / 2, 0] + np.r_[0, np.diff(s) / 2]
    p = f.get('price', PRICE)
    ce, cr, fl = np.array(f['cut_e']), np.array(f['cut_r']), np.array(f['fill'])
    c = ce * p['earth'] + cr * p['rock'] + fl * p['place']
    blk = (s // 1000).astype(int)
    cb, fb = np.bincount(blk, ce + cr), np.bincount(blk, fl); nper = np.bincount(blk)
    c += (p['borrow'] * np.maximum(fb - cb, 0) + p['waste'] * np.maximum(cb - fb, 0))[blk] / nper[blk]
    h = e - g0
    c += np.where(st == 1, (p['trestle'] + p['trestle_h'] * h + p.get('trestle_h2', 0) * h * h) * wt, 0) + np.where(st == 2, p['tunnel'] * wt, 0)
    c += np.diff(np.r_[0, st == 1].astype(int)).clip(0) * p['bridge'] + np.diff(np.r_[0, st == 2].astype(int)).clip(0) * p['portals']
    de = np.r_[np.diff(e), 0]; gr = np.abs(de) / np.maximum(ds, 1e-9)
    c += p['rise'] * np.abs(de) + p['steep'][0][1] * ds * (gr > p['steep'][0][0] + 1e-4)
    c += p['track'] * wt
    WF = cost.Washes(cost.Ground()); hand, A, dch = WF.flood(x, z)
    inpl = (hand <= p['flood_h']) & (A >= p['stream_area']) & (dch <= 400)
    c += wt * np.where(inpl, p['stream'] * (1 + np.log10(np.maximum(A, 1e-9) / p['stream_area'])) * (1 - np.clip(hand, 0, None) / (p['flood_h'] + 1)), 0)
    # curves: each PI's cost at the station nearest its curve's middle
    PI = np.array(f['pi']); lay = Layout(PI[:, :2], PI[:, 2]); s0 = float(np.hypot(x[0] - PI[0, 0], z[0] - PI[0, 1]))
    for i in range(1, lay.n - 1):
        k = min(len(s) - 1, max(0, int(np.searchsorted(s, (lay.BC[i] + lay.EC[i]) / 2 - s0))))
        c[k] += cost.curve_cost(lay, i, i)
    kap = 1 / np.array(f['radius']); comp = 0.00035 * 1746.4 * kap
    gc = np.r_[np.diff(e) / np.maximum(np.diff(s), 1e-9), 0]
    up = np.where(gc > 0, gc + comp, 0); dn = np.where(gc < 0, -gc + comp, 0)    # eastbound / westbound climbing
    return s, e, c, up, dn

def summits(f):
    s, e, c, up, dn = breakdown(f)
    k = int(np.argmin(np.hypot(np.array(f['x']) - SPLIT[0], np.array(f['z']) - SPLIT[1])))
    out = []
    for name, sl in zip(NAMES, (slice(0, k), slice(k, len(s)))):
        ee = e[sl]; top = int(np.argmax(ee)); ss = s[sl]
        out.append(dict(name=name, build=float(c[sl].sum()), km=(ss[0] / 1e3, ss[-1] / 1e3), top=ss[top] / 1e3,
                        up=float(up[sl].max()), dn=float(dn[sl].max()),
                        # climb lengths each way: eastbound from the foot to the top, westbound from the far foot back up
                        L_up=float(ss[top] - ss[0]), L_dn=float(ss[-1] - ss[top]),
                        over3=float(np.sum(np.maximum(up[sl], dn[sl]) > 0.0301) * 25.0)))
    return out, float(s[-1] - s[0])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('lines', nargs='+')
    ap.add_argument('--west-t', type=float, default=1300.0, help='westbound tons a day (loaded ore)')
    ap.add_argument('--east-t', type=float, default=600.0, help='eastbound tons a day (coal, merchandise, empties)')
    ap.add_argument('--te', type=float, default=35000.0); ap.add_argument('--eng', type=float, default=130.0)
    ap.add_argument('--train-km', type=float, default=1.3, help='cost of a train-km (units: 1 m3 of earth dug)')
    ap.add_argument('--helper-km', type=float, default=0.8, help='cost of a helper engine-km')
    ap.add_argument('--helper-day', type=float, default=30.0, help='helper engine and crew standing by, per day')
    ap.add_argument('--helper-station', type=float, default=30000.0, help='siding, water and wye at the foot')
    ap.add_argument('--rate', type=float, default=0.06, help='capitalisation rate')
    a = ap.parse_args()
    cap = 365.0 / a.rate
    lines = []
    for fn in a.lines:
        f = json.load(open(fn)); r = f.get('params', {}).get('ruling') or f['price']['steep'][-1][0]
        sm, L = summits(f); lines.append((fn, r, sm, L))
        print(f'{fn}: ruling {r * 100:.0f}%, {L / 1e3:.1f} km')
        for q in sm:
            print(f'  {q["name"]:14s} km {q["km"][0]:5.1f}-{q["km"][1]:5.1f} top {q["top"]:5.1f}: build {q["build"] / 1e6:6.2f} M; '
                  f'steepest climbing east {q["up"] * 100:.2f}%, west {q["dn"] * 100:.2f}% (compensated); {q["over3"]:.0f} m over 3%')

    # every combination of a line per summit; the working cost couples them through each direction's ruling grade
    print(f'\nworking cost: west {a.west_t:.0f} t/day, east {a.east_t:.0f} t/day, TE {a.te:.0f} lb, engine {a.eng:.0f} t; '
          f'train-km {a.train_km}, helper-km {a.helper_km}, helper standing {a.helper_day}/day, station {a.helper_station:,.0f}; capitalised at {a.rate * 100:.0f}%')
    base = 0.03
    res = []
    for i in range(len(lines)):
        for j in range(len(lines)):
            (fa, ra, sa, La), (fb, rb, sb, Lb) = lines[i], lines[j]
            q = (sa[0], sb[1]); build = q[0]['build'] + q[1]['build']; L = (q[0]['km'][1] - q[0]['km'][0] + q[1]['km'][1] - q[1]['km'][0]) * 1e3
            work = 0.0; how = []
            for d, tons, key, Lk in (('east', a.east_t, 'up', 'L_up'), ('west', a.west_t, 'dn', 'L_dn')):
                g = [max(base, x[key]) for x in q]
                n0 = tons / rating(base, a.te, a.eng)
                more = (tons / rating(max(g), a.te, a.eng) - n0) * L / 1e3 * a.train_km * cap
                helpers = sum(n0 * 2 * x[Lk] / 1e3 * a.helper_km * cap + a.helper_day * cap + a.helper_station
                              for x, gg in zip(q, g) if gg > base + 0.002)
                w = min(more, helpers); work += w
                if w > 0: how.append(f'{d} {"helpers" if helpers <= more else "more trains"} {w / 1e6:.2f} M')
            res.append((build + work, build, work, f'{q[0]["name"]} from {os.path.basename(fa)}, {q[1]["name"]} from {os.path.basename(fb)}', how))
    for tot, build, work, what, how in sorted(res):
        print(f'  {tot / 1e6:6.2f} M = build {build / 1e6:6.2f} + working {work / 1e6:5.2f}  {what}; {", ".join(how) or "no climb over 3%"}')

if __name__ == '__main__':
    main()
