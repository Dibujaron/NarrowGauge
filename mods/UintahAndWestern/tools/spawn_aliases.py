"""One-word /tp names (punchlist 38, author 2026-12-14: "/tp myton works, /tp wells doesn't").

/tp <name> jumps to a map spawn whose name matches exactly, case ignored (decompile UI.Console.Commands.TeleportCommand,
SpawnPointFor); /tp alone lists them. places_to_map.py writes the towns' spawns (hyphenated: minnie-maud, fort-duchesne)
and the line's km markers; this adds
- aliases: a one-word name standing where an existing spawn stands (minniemaud and minnie for minnie-maud);
- sites that have no spawn: the industries and works off the towns, each on one of its tracks (a segment's middle,
  1 m over the rail, facing along it).
Its keys are listed here, so a rerun replaces exactly them and places_to_map.py keeps them (it keeps keys it doesn't own).

usage (from the mod folder): python tools/spawn_aliases.py [--write]
"""
import argparse, json, math, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
MP = os.path.join(ROOT, 'Data', 'Map.json')
M = json.load(open(MP, encoding='utf-8'))
N, S, SP = M['graph']['nodes'], M['graph']['segments'], M['spawns']

ALIASES = {   # alias: existing spawn
    'minnie': 'minnie-maud', 'minniemaud': 'minnie-maud', 'fortduchesne': 'fort-duchesne', 'duchesne': 'fort-duchesne',
    'fort': 'fort-duchesne', 'mountainhome': 'mountain-home', 'moonlake': 'moon-lake', 'lakefork': 'lake-fork-jct',
    'soldier': 'soldier-summit', 'soldiersummit': 'soldier-summit', 'gate': 'gate-canyon-summit', 'gatesummit': 'gate-canyon-summit',
}
SITES = {     # name: (segment, what)
    'wellsdraw': ('S-sd-wells-draw-1c45-008', 'Wells Draw shearing pens'),
    'wells': ('S-sd-wells-draw-1c45-008', 'Wells Draw shearing pens'),
    'smelter': ('S-yd-sm-6714-0046', 'Mount Royal smelter, the ore trestle'),
    'slag': ('S-yd-sm-377b-0085', 'the slag bank, a tipping track'),
    'ewing': ('S-yd-we-f80f-0408', 'Ewing Locomotive Works'),
    'pit': ('S-yd-nm-9183-0024', 'Nine Mile gravel pit'),
    'ninemile': ('S-yd-nm-9183-0024', 'Nine Mile gravel pit'),
    'gravelpit': ('S-yd-nm-9183-0024', 'Nine Mile gravel pit'),
    'ninemileyard': ('S-yd-ny-4c28-0005', 'Nine Mile Yard'),
    'helperbase': ('S-yd-hm-f964-0006', 'Minnie Maud helper base'),
    'coalmine': ('S-yd-cm-0c66-0017', 'Tavaputs No. 2, the Soldier Creek coal mine'),
    'tavaputs': ('S-yd-cm-0c66-0017', 'Tavaputs No. 2, the Soldier Creek coal mine'),
    'mine': ('S-yd-dm-4ab7-0002', 'the Dyer mine line, by the mill'),
    'tiecamp': ('S-sd-gf-tiecamp-2945-004', 'Grasshopper Flat tie camp'),
    'pens': ('S-sd-mm-pens-0534-001', 'Minnie Maud stock pens'),
}

# sites whose track segment is gone (renumbered by a yard re-lay), kept where they stand in the map: name: (position, yaw, what).
# docks stood on S-yd-we-f4c0-0330; it is now about 5 m from the middle of S-yd-we-992a-0447, on the same track.
FIXED = {
    'docks': ([-56816.467, 1647.736, -72665.207], 289.1, 'Wellington transfer docks, the general dock'),
}

out, missing = {}, []
for k, src in ALIASES.items():
    if src in SP: out[k] = {kk: vv for kk, vv in SP[src].items() if kk != 'priority'}
    else: missing.append(f'{k} -> spawn {src}')
for k, (sid, what) in SITES.items():
    s = S.get(sid)
    if not s: missing.append(f'{k} -> segment {sid}'); continue
    pa, pb = N[s['a']]['position'], N[s['b']]['position']
    mid = [(pa[i] + pb[i]) / 2 for i in range(3)]
    yaw = math.degrees(math.atan2(pb[0] - pa[0], pb[2] - pa[2])) % 360
    out[k] = {'position': [round(mid[0], 3), round(mid[1] + 1.0, 3), round(mid[2], 3)], 'rotation': [0.0, round(yaw, 1), 0.0]}
for k, (pos, yaw, what) in FIXED.items(): out[k] = {'position': list(pos), 'rotation': [0.0, yaw, 0.0]}
OWN = set(ALIASES) | set(SITES) | set(FIXED)
clash = [k for k in out if k in SP and k not in OWN]
print(f'{len(out)} spawns: ' + ' '.join(sorted(out)))
for m in missing: print('  MISSING', m)
new = {k: out[k] if k in OWN else v for k, v in SP.items() if k not in OWN or k in out}   # in the map's order: a re-run leaves it as it was
for k, v in out.items(): new.setdefault(k, v)
changed = sorted(k for k in set(SP) | set(new) if SP.get(k) != new.get(k))
print(f'{len(changed)} spawns would change' + (': ' + ' '.join(changed) if changed else ' (the map matches)'))
if a.write:
    M['spawns'] = new
    import mapio; mapio.dump(M, MP)
    print(f'wrote {MP}: {len(M["spawns"])} spawns in all')
