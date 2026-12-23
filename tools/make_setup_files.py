"""Pack what git doesn't hold, for tools/setup.py on another PC: the U&W's carved terrain tiles and the model packs
built with Unity, as installed on this PC. Writes build/setup-files/*.tar.xz and their checksums in tools/setup-files.json
(commit that one). Then upload both archives, replacing the release's old ones:

  gh release upload setup-files build/setup-files/uw-terrain.tar.xz build/setup-files/model-packs.tar.xz --clobber

Run it again after the terrain or a model pack changes. Needs xz (Git Bash has it). About a minute on 24 cores.
"""
import hashlib, json, os, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); OUT = os.path.join(ROOT, 'build', 'setup-files')
DEV = os.environ.get('MODDEV') or os.path.join(os.path.expanduser('~'), 'Documents', 'Railroader', 'ModDev')
T = os.path.join(ROOT, 'mods', 'UintahAndWestern', 'Terrain')
BASH = r'C:\Program Files\Git\bin\bash.exe'
os.makedirs(OUT, exist_ok=True); sums = {}
for name, cwd, what in (('model-packs.tar.xz', DEV, 'WesternStructures IndustrialRailways WhitePassDiesels'), ('uw-terrain.tar.xz', T, '--files-from=-')):
    tiles = '\n'.join(sorted(f for f in os.listdir(T) if f.endswith('.riff')))
    p = os.path.join(OUT, name)
    subprocess.run([BASH, '-o', 'pipefail', '-c', f'tar -cf - {what} | xz -T0 -6 > "$(cygpath -u "$OUT")"'], cwd=cwd, input=tiles.encode(), check=True, env={**os.environ, 'OUT': p})
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while b := f.read(1 << 22): h.update(b)
    sums[name] = h.hexdigest(); print(f'{name}: {os.path.getsize(p) / 1e6:.0f} MB')
json.dump(sums, open(os.path.join(ROOT, 'tools', 'setup-files.json'), 'w', newline='\n'), indent=2)
