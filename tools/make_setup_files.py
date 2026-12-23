"""Pack what git doesn't hold, for tools/setup.py on another PC: the U&W's carved terrain tiles and the model packs
built with Unity, as installed on this PC. Writes build/setup-files/*.tar.xz and their checksums in tools/setup-files.json
(commit that one). The release holds each archive in parts of 100 MB (name.00, name.01, ...), so that a dropped connection
costs one part. --upload makes the parts and uploads the ones the release doesn't already have, trying again when the
connection drops; stopped halfway, run it again with --upload-only.

usage: python tools/make_setup_files.py [--upload | --upload-only]
Run it again after the terrain or a model pack changes. Needs xz (Git Bash has it). About a minute on 24 cores.
"""
import hashlib, json, os, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); OUT = os.path.join(ROOT, 'build', 'setup-files')
SUMS = os.path.join(ROOT, 'tools', 'setup-files.json'); PART = 100 << 20; REPO = 'Dibujaron/NarrowGauge'
DEV = os.environ.get('MODDEV') or os.path.join(os.path.expanduser('~'), 'Documents', 'Railroader', 'ModDev')
T = os.path.join(ROOT, 'mods', 'UintahAndWestern', 'Terrain')
BASH = r'C:\Program Files\Git\bin\bash.exe'


def upload():
    want = {}
    for name in json.load(open(SUMS)):
        with open(os.path.join(OUT, name), 'rb') as f:
            i = 0
            while b := f.read(PART):
                q = os.path.join(OUT, f'{name}.{i:02d}'); i += 1
                with open(q, 'wb') as g: g.write(b)
                want[os.path.basename(q)] = 'sha256:' + hashlib.sha256(b).hexdigest()
    gh = lambda *c: subprocess.run(['gh', *c, '-R', REPO], capture_output=True, text=True)
    for t in range(60):
        r = gh('release', 'view', 'setup-files', '--json', 'assets')
        if r.returncode: print('  ' + r.stderr.strip()); time.sleep(20); continue
        have = {x['name']: x['digest'] for x in json.loads(r.stdout)['assets'] if x['state'] == 'uploaded'}
        todo = [q for q in want if have.get(q) != want[q]]
        if not todo: break
        print(f'{len(want) - len(todo)} of {len(want)} parts up; next {todo[0]}', flush=True)
        r = gh('release', 'upload', 'setup-files', os.path.join(OUT, todo[0]), '--clobber')
        if r.returncode: print('  ' + r.stderr.strip(), flush=True); time.sleep(20)
    else: sys.exit('gave up; run again with --upload-only')
    for q in want: os.remove(os.path.join(OUT, q))
    print(f'all {len(want)} parts are on the release')


if '--upload-only' in sys.argv: upload(); sys.exit()
os.makedirs(OUT, exist_ok=True); sums = {}
for name, cwd, what in (('model-packs.tar.xz', DEV, 'WesternStructures IndustrialRailways WhitePassDiesels'), ('uw-terrain.tar.xz', T, '--files-from=-')):
    tiles = '\n'.join(sorted(f for f in os.listdir(T) if f.endswith('.riff')))
    p = os.path.join(OUT, name)
    subprocess.run([BASH, '-o', 'pipefail', '-c', f'tar -cf - {what} | xz -T0 -6 > "$(cygpath -u "$OUT")"'], cwd=cwd, input=tiles.encode(), check=True, env={**os.environ, 'OUT': p})
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while b := f.read(1 << 22): h.update(b)
    sums[name] = {'sha256': h.hexdigest(), 'parts': -(-os.path.getsize(p) // PART)}; print(f'{name}: {os.path.getsize(p) / 1e6:.0f} MB')
with open(SUMS, 'w', newline='\n') as f: json.dump(sums, f, indent=2); f.write('\n')
if '--upload' in sys.argv: upload()
