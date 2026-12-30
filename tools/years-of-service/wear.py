"""Add wear maps for the mod Years of Service (Casper, nexusmods.com/railroader/mods/2790) to a built pack.

    python tools/years-of-service/wear.py WhitePassDiesels [PACKDIR]
    python tools/years-of-service/wear.py IndustrialRailways [PACKDIR]

PACKDIR is a built pack (Info.json, Definitions.json, Bundle); default ModDev/<name>. Writes
PACKDIR/years-of-service.json and PACKDIR/wear/*.wear. Years of Service looks for that file in every
installed pack, so our cars age when a player has it and nothing changes when they don't: no
dependency either way. Run it after every Unity build (the ADK mirror drops the files).

The maps come from the Years of Service Modder Kit (free for making add-ons, the maps are ours to share;
the kit itself is not, so it isn't in this repo). Unzip it to ~/tools/years-of-service-kit or point
YOS_KIT at the exe. Without it this script says so and leaves the pack without wear maps.

Years of Service finds a car's maps by model asset, then by the NAME of the material's
_MetallicGlossMap texture, then by material name. Hence the two tables below.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HOME = os.path.expanduser("~")
KIT = os.environ.get("YOS_KIT", os.path.join(HOME, "tools", "years-of-service-kit", "YearsOfServiceModderKit.exe"))
MODDEV = os.path.join(HOME, "Documents", "Railroader", "ModDev")
IR_GAUGES = ["sg", "3ft", "2ft", "metre", "cape", "800mm", "2ft6in", "2ft3in", "600mm"]

PORTER = {
    # cab trim, beams and the wooden pilot are timber (the iron pilot shares that texture);
    # brass doesn't rust; the plain mask is coal, rope, lamp glass and the cab's inside
    "woodMaterials": ["porter-trim", "porter-beam", "porter-pilot"],
    "skipSheets": "brass|dielectric",
}

PACKS = {
    "WhitePassDiesels": {
        "bakes": {"wpy-shovelnose": ({}, ["wpy-shovelnose"]), "wpy-dl535e": ({}, ["wpy-dl535e"])},
        # Customize > Weathering swaps the body's albedo and mask (tools/definitions.py WEATHERING_SCRIPT).
        # Same UVs, so the weathered look takes the clean one's map: Years of Service then ages the car
        # on top of our road dirt instead of leaving a weathered body out.
        "aliases": {"mgs_wpy-shovelnose-clean": ["mgs_wpy-shovelnose-weathered"],
                    "mgs_wpy-dl535e-clean": ["mgs_wpy-dl535e-weathered"]},
        "never": ["Interior", "Lamp", "Marker", "Cab Interior", "Cab Equipment", "Cab Floor", "Cab Seat"],
    },
    "IndustrialRailways": {
        # textures are baked on 3 ft and every gauge has the same UVs: one bake serves all nine
        "bakes": {f"{m}-3ft": (t, [f"{m}-{g}" for g in IR_GAUGES])
                  for m, t in (("ir-porter", PORTER), ("ir-porter042", PORTER), ("ir-minecar", {}))},
        "aliases": {},
        "never": [],
    },
}


def materials(path):
    """Size and material names from a .wear header (the kit's own layout, format 1)."""
    with open(path, "rb") as f:
        d = f.read(8192)
    if int.from_bytes(d[:4], "little") != 827543385:
        raise SystemExit(f"{path}: not a wear map")
    names, p = [], 8
    for _ in range(d[7]):
        n = d[p]
        names.append(d[p + 1:p + 1 + n].decode())
        p += 1 + n
    return int.from_bytes(d[4:6], "little"), names


def bake(pack, model, tuning, work):
    settings = os.path.join(work, model + ".json")
    with open(settings, "w", encoding="utf-8") as f:
        json.dump({"format": 1, "models": {model: tuning}}, f)
    out = os.path.join(work, model)
    r = subprocess.run([KIT, f"packdir={pack}", f"model={model}", f"settings={settings}", f"maps={out}", "stages=1"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    notes = [l for l in r.stdout.splitlines() if l.startswith(("SETTINGS", "CANNOT", "FAILED"))]
    if r.returncode or not glob.glob(out + "/*.wear"):
        raise SystemExit(f"{model}: the kit failed ({r.returncode})\n" + "\n".join(notes or r.stdout.splitlines()[-5:]))
    for l in notes:
        print(f"  {model}: {l}")
    return out


def main():
    name = sys.argv[1]
    conf = PACKS[name]
    pack = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(MODDEV, name))
    if not os.path.exists(KIT):
        print(f"NO WEAR MAPS: the Years of Service Modder Kit is not at {KIT}")
        return
    with open(os.path.join(pack, "Info.json"), encoding="utf-8-sig") as f:
        pack_id = json.load(f)["identifier"]
    wear = os.path.join(pack, "wear")
    models, total = [], 0
    with tempfile.TemporaryDirectory() as work:
        with ThreadPoolExecutor(3) as pool:
            jobs = {m: pool.submit(bake, pack, m, t, work) for m, (t, _) in conf["bakes"].items()}
            baked = {m: j.result() for m, j in jobs.items()}
        shutil.rmtree(wear, ignore_errors=True)
        os.makedirs(wear)
        for model, (_, targets) in conf["bakes"].items():
            sheets = {}
            for src in sorted(glob.glob(baked[model] + "/*.wear")):
                sheet = os.path.splitext(os.path.basename(src))[0]
                file = f"{model}.{sheet}.wear"
                shutil.copyfile(src, os.path.join(wear, file))
                total += os.path.getsize(src)
                size, mats = materials(src)
                # the list's order is the map's own: blank a name rather than drop it
                mats = ["" if m in conf["never"] else m for m in mats]
                for s in [sheet] + conf["aliases"].get(sheet, []):
                    sheets[s] = {"file": f"wear/{file}", "size": size, "materials": mats}
            models += [{"model": f"{pack_id}/{t}", "sheets": sheets} for t in targets]
    with open(os.path.join(pack, "years-of-service.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"format": 1, "models": models}, f, indent=1)
        f.write("\n")
    print(f"wear maps for Years of Service: {len(models)} models from {len(conf['bakes'])} bakes, {total / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
