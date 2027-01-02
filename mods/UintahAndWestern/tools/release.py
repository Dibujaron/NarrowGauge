"""Build the Uintah & Western's release zip: one mod to install, with Western Structures and Railroad Hotel inside it.

    python tools/release.py                    check, then write Documents/Railroader/Releases/UintahAndWestern-VERSION.zip
    python tools/release.py --label beta       ... UintahAndWestern-VERSION-beta.zip
    python tools/release.py --check            only check
    python tools/release.py --out FOLDER       write the zip there

Here and in ModDev the three stay separate mods, and the repository's Info.json requires the other two. In the zip, Western
Structures' definitions and model bundle and Railroad Hotel's DLL go into the U&W's own folder, and Info.json no longer asks
for them. The built packs are taken from the test copy's ModDev (Hostler's copies.py), so what is zipped is what was tried.
When one of them is released by itself, take it out of BUILT_IN: a player with both would have its models or code twice.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(MOD, "..", "Hostler", "tools"))
import copies  # noqa: E402

TOP = "UintahAndWestern"
BUILT_IN = ["WesternStructures", "RailroadHotel"]       # folders in ModDev

# Every file at the top of the mod folder is one or the other, so a new one can't be forgotten.
SHIP = {"0Harmony.dll", "0Harmony.LICENSE.txt", "climate.bin", "corridor.json", "Definitions.json", "desert.json", "fills.bin", "Info.json",
        "labels.json", "landforms.bin", "noroadbed.json", "railroad-hotel.json", "README.md", "teleports.json", "trees.bin", "UintahAndWestern.dll"}
SKIP = re.compile(r"^(\..*|nexus.*|playthrough.*|trace\..*|trim\.json|.*\.(csproj|user|pdb))$", re.I)
SHIP_FOLDERS = {"Data": r"Map\.json", "Terrain": r"Terrain\.json|tile_.*\.riff", "Tutorial": r".*\.rl"}
SKIP_FOLDERS = re.compile(r"^(\..*|bin|obj|build|src|tools|lore|reference|logo)$", re.I)


def read(path):
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def version(text):
    return [int(n) for n in re.findall(r"\d+", text)]


def own_files(problems):
    files = {}
    for name in sorted(os.listdir(MOD)):
        path = os.path.join(MOD, name)
        if os.path.isdir(path):
            if name in SHIP_FOLDERS:
                for f in sorted(os.listdir(path)):
                    if re.fullmatch(SHIP_FOLDERS[name], f):
                        files[f"{name}/{f}"] = path + os.sep + f
                    elif not f.endswith((".tmp", ".writing")):
                        problems.append(f"{name}/{f}: say in release.py whether it ships")
            elif not SKIP_FOLDERS.match(name):
                problems.append(f"{name}/: say in release.py whether it ships")
        elif name in SHIP:
            files[name] = path
        elif not SKIP.match(name):
            problems.append(f"{name}: say in release.py whether it ships")
    for name in SHIP - set(files):
        problems.append(f"{name} is missing")
    return files


def combine(files, problems):
    """Adds the built-in packs to files; returns the JSON files that change, by name."""
    info, defs = read(files["Info.json"]), read(files["Definitions.json"])
    needs = dict(d.split(" ", 1) if " " in d else (d, "") for d in info["dependencies"]["required"])
    ids = {o["identifier"] for o in defs["objects"]}
    names = []
    for folder in BUILT_IN:
        pack = os.path.join(copies.TEST_HOME, "ModDev", folder)
        if not os.path.exists(os.path.join(pack, "Info.json")):
            problems.append(f"{pack}: not built")
            continue
        theirs = read(os.path.join(pack, "Info.json"))
        wanted = needs.pop(theirs["identifier"], "")
        if version(theirs["version"]) < version(wanted):
            problems.append(f"{folder} {theirs['version']} is older than Info.json asks for ({wanted})")
        for dep in theirs.get("dependencies", {}).get("required", []):
            name, _, least = dep.partition(" ")
            if name not in needs or version(needs[name]) < version(least):
                needs[name] = least
        for root, _, found in os.walk(pack):
            for f in found:
                path = os.path.join(root, f)
                rel = os.path.relpath(path, pack).replace(os.sep, "/")
                if rel == "Info.json":
                    continue
                if rel == "Definitions.json":
                    for o in read(path)["objects"]:
                        if o["identifier"] in ids:
                            problems.append(f"{folder}: {o['identifier']} is defined twice")
                        ids.add(o["identifier"])
                        defs["objects"].append(o)
                    continue
                if rel == "LICENSE.txt":
                    rel = f"{folder}.LICENSE.txt"
                if rel in files:
                    if sha(files[rel]) != sha(path):
                        problems.append(f"{folder}: its {rel} differs from ours")
                    continue
                files[rel] = path
        info["assemblies"] += [a for a in theirs.get("assemblies", []) if a not in info["assemblies"]]
        names.append(f"{theirs['name']} {theirs['version']}")
        info["description"] = re.sub(r" ?Requires " + re.escape(theirs["name"]) + r"\b[^.]*\.", "", info["description"])
    info["dependencies"]["required"] = [f"{n} {v}".strip() for n, v in needs.items()]
    info["description"] += f" Includes {' and '.join(names)}."
    for a in info["assemblies"]:
        if a not in files:
            problems.append(f"Info.json names {a}, which isn't there")
    return info, defs, ids


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--label", default="")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", default=os.path.join(copies.MAIN_HOME, "Releases"))
    args = ap.parse_args()

    problems = []
    files = own_files(problems)
    if problems:
        sys.exit("\n".join(problems))
    info, defs, ids = combine(files, problems)
    with open(files["Data/Map.json"], encoding="utf-8") as f:
        used = set(re.findall(r'"(dibujaron/(?:ws|uw)-[^"]+)"', f.read()))
    missing = sorted(i for i in used - ids if i.startswith("dibujaron/ws-"))
    if missing:
        problems.append("the map uses models that aren't in the zip: " + ", ".join(missing))
    if problems:
        sys.exit("\n".join(problems))
    made = {"Info.json": info, "Definitions.json": defs}
    size = sum(os.path.getsize(p) for p in files.values())
    print(f"{info['name']} {info['version']}: {len(files)} files, {size / 1e9:.2f} GB, {len(defs['objects'])} definitions")
    print("assemblies:", ", ".join(info["assemblies"]))
    print("requires:", ", ".join(info["dependencies"]["required"]))
    print(info["description"][-260:])
    if args.check:
        return

    name = f"{TOP}-{info['version']}{'-' + args.label if args.label else ''}.zip"
    out = os.path.join(args.out, name)
    if os.path.exists(out):
        sys.exit(f"{out} is already there: raise the version in Info.json, or move it away")
    os.makedirs(args.out, exist_ok=True)
    start, part = time.time(), out + ".part"
    with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED, compresslevel=4) as z:
        for rel, path in sorted(files.items(), key=lambda f: (f[0].startswith("Terrain/"), f[0])):
            if rel in made:
                z.writestr(f"{TOP}/{rel}", json.dumps(made[rel], indent=2, ensure_ascii=False), compresslevel=4)
            else:
                z.write(path, f"{TOP}/{rel}")
    os.replace(part, out)
    print(f"{out}: {os.path.getsize(out) / 1e9:.2f} GB in {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
