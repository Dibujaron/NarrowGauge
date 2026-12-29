"""Rebuild the models listed in tools/models.txt with their shipped arguments, several Blenders at once.

python tools/rebuild_models.py OUTDIR [model ...]     (OUTDIR pack/Models replaces the shipped ones)
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLENDER = os.environ.get("BLENDER", r"C:\Users\dibuj\tools\blender-4.2\blender.exe")


def run(line, out):
    name, script, *a = line.split()
    a = [os.path.join(ROOT, "build", "heights", x[1:]) if x[0] == "@" else x for x in a]
    missing = [x for x in a if x.endswith(".npz") and not os.path.exists(x)]
    if missing:
        return name, f"SKIPPED, no {missing[0]}"
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "-t", "1", "--python-exit-code", "3", "--python",
                        os.path.join(ROOT, "blender", script + ".py"), "--", *a, "--fbx", os.path.join(out, name + ".fbx")],
                       capture_output=True, text=True, errors="replace")
    notes = [x for x in (r.stdout + r.stderr).splitlines() if "Error" in x or "CLEARANCE" in x]
    notes += [x for x in r.stdout.splitlines() if x.startswith("GRIME")]
    return name, "; ".join(([f"FAILED ({r.returncode})"] if r.returncode else []) + notes)


def main():
    out, only = os.path.abspath(sys.argv[1]), set(sys.argv[2:])
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(ROOT, "tools", "models.txt"), encoding="utf8") as f:
        lines = [x.strip() for x in f if x.strip() and x[0] != "#"]
    lines = [x for x in lines if not only or x.split()[0] in only]
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 4) // 2)) as pool:
        for name, note in pool.map(lambda x: run(x, out), lines):
            print(name, note or "ok")


if __name__ == "__main__":
    main()
