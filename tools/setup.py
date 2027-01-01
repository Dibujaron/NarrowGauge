"""Set up every mod in this repository on a PC, to play the Uintah & Western or work on it. See docs/setup.md.

It finds the game and the Railroader folder in Documents, builds the C# mods into ModDev, links ModDev/UintahAndWestern
to this clone, builds the three companion mods from their own repositories (cloned beside this one), and installs what
git doesn't hold (the terrain tiles and the built model packs) from the repository's "setup-files" release. Tiles
carved again since that release are in tools/tile-updates and replace the release's. Then it checks the result and lists what is still missing. Safe to run again: finished steps are skipped or redone the same.

Needs Windows (or a Mac with the game in a CrossOver bottle), git, the .NET SDK (8 or later) and Python 3.10 or later (standard library only).

usage: python tools/setup.py [--check] [--game DIR] [--home DIR] [--files DIR]
  --check   change nothing, only report
  --game    the game's folder, if Steam's library list doesn't lead to it
  --home    the Railroader data folder (default: Railroader in Documents)
  --files   a folder already holding the release's files (a USB stick, say) instead of downloading them
"""
import argparse, glob, hashlib, json, os, re, shutil, subprocess, sys, tarfile, time, urllib.request
WINDOWS = sys.platform == 'win32'
if WINDOWS: import ctypes.wintypes, winreg
CROSSOVER = os.path.expanduser('~/Library/Application Support/CrossOver/Bottles')   # macOS: the game runs in a bottle
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); MODS = os.path.join(ROOT, 'mods')
UW = os.path.join(MODS, 'UintahAndWestern')
RELEASE = 'https://github.com/Dibujaron/NarrowGauge/releases/download/setup-files/'
OWN = ['NarrowGauge', 'NarrowGaugeKitbash', 'NarrowGaugeBaseMap', 'Hostler']      # in this order: BaseMap builds against NarrowGauge
COMPANIONS = ['RailroadHotel', 'InteractiveFastForward', 'LongHoodForward']        # github.com/Dibujaron/<name>
PACKS = ['WesternStructures', 'IndustrialRailways', 'WhitePassDiesels']            # built with Unity; from the release
NEXUS = {'princeofpluto/waypointqueue': 'Waypoint Queue, https://www.nexusmods.com/railroader/mods/1029 (used by the author\'s save)',
         'crzbp/general-waybilling': 'General Waybilling, https://www.nexusmods.com/railroader/mods/2081 (used by the author\'s save)'}
ap = argparse.ArgumentParser(); ap.add_argument('--check', action='store_true')
for o in ('game', 'home', 'files'): ap.add_argument('--' + o, default='')
a = ap.parse_args()


def find_game():
    if not WINDOWS:      # a CrossOver bottle's default Steam library
        for g in sorted(glob.glob(os.path.join(CROSSOVER, '*', 'drive_c', 'Program Files (x86)', 'Steam', 'steamapps', 'common', 'Railroader'))):
            if os.path.exists(os.path.join(g, 'Railroader_Data', 'Managed', 'Railroader.dll')): return g
        return ''
    try: steam = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam'), 'SteamPath')[0]
    except OSError: return ''
    libs = [steam]; vdf = os.path.join(steam, 'steamapps', 'libraryfolders.vdf')
    if os.path.exists(vdf): libs += [p.replace('\\\\', '\\') for p in re.findall(r'"path"\s+"([^"]+)"', open(vdf, encoding='utf-8').read())]
    for lib in libs:
        g = os.path.join(lib, 'steamapps', 'common', 'Railroader')
        if os.path.exists(os.path.join(g, 'Railroader_Data', 'Managed', 'Railroader.dll')): return os.path.normpath(g)
    return ''


def documents():     # follows a Documents folder that OneDrive or the user has moved
    if not WINDOWS:      # the bottle's own Documents, beside the game's drive_c
        m = re.match(r'(.*?/drive_c)/', game + '/')
        return os.path.join(m.group(1), 'users', 'crossover', 'Documents') if m else os.path.expanduser('~/Documents')
    b = ctypes.create_unicode_buffer(ctypes.wintypes.MAX_PATH); ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, b); return b.value


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors='replace')
    if r.returncode: sys.exit(f'FAILED: {" ".join(cmd)}\n' + '\n'.join((r.stdout + r.stderr).splitlines()[-25:]))


def build(folder, out):
    projects = [os.path.join(d, f) for d, _, fs in os.walk(folder) for f in fs if f.endswith('.csproj')]
    if len(projects) != 1: sys.exit(f'{folder}: expected one .csproj, found {projects}')
    run(['dotnet', 'build', projects[0], '-c', 'Release', f'-p:RrInstallDir={game}', f'-p:ModOutputDir={out}'])


def download(name, p):
    for wait in (5, 15, 30, 60, 120, 0):
        try: urllib.request.urlretrieve(RELEASE + name, p + '.part'); os.replace(p + '.part', p); return
        except OSError as e:      # URLError, a timeout, a dropped connection, a short file
            if not wait: sys.exit(f'{name}: {e}. Run the script again: it goes on from the parts it has.')
            print(f'  {name}: {e}; trying again in {wait} s'); time.sleep(wait)


def fetch(name, spec):
    """The release file's path, downloaded in its parts (name.00, name.01, ...) if need be, joined and checked."""
    sha, n = spec['sha256'], spec['parts']
    folder = a.files or os.path.join(ROOT, 'build', 'setup-files'); p = os.path.join(folder, name)
    if not os.path.exists(p):
        if a.files: sys.exit(f'{p} is not there')
        os.makedirs(folder, exist_ok=True); parts = [f'{p}.{i:02d}' for i in range(n)]
        for i, q in enumerate(parts):
            if not os.path.exists(q): print(f'  downloading {name}, part {i + 1} of {n}'); download(os.path.basename(q), q)
        with open(p + '.join', 'wb') as f:
            for q in parts:
                with open(q, 'rb') as g: shutil.copyfileobj(g, f, 1 << 22)
        os.replace(p + '.join', p)
        for q in parts: os.remove(q)
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while b := f.read(1 << 22): h.update(b)
    if h.hexdigest() != sha: sys.exit(f'{p}: wrong checksum. Delete it and run again; if it comes back, the release and tools/setup-files.json do not match.')
    return p


def unpack(name, spec, dest):
    with tarfile.open(fetch(name, spec)) as t: t.extractall(dest, filter='data')


def tiles_missing():
    T = os.path.join(UW, 'Terrain'); have = set(os.listdir(T))
    tiles = [(t['x'], t['y']) for t in json.load(open(os.path.join(T, 'Terrain.json')))['tiles']]
    name = lambda v: f'-{-v:03d}' if v < 0 else f'{v:03d}'
    return [t for t in tiles if f'tile_{name(t[0])}_{name(t[1])}.riff' not in have]


def tile_updates(write):
    """Put tools/tile-updates over the release's copies of those tiles; [(tile, state)]. A tile that is neither the
    release's nor the update was carved on this PC, so it is left alone."""
    U = os.path.join(ROOT, 'tools', 'tile-updates'); out = []
    for t, u in json.load(open(os.path.join(U, 'updates.json'))).items():
        p = os.path.join(UW, 'Terrain', t)
        if not os.path.exists(p): continue      # tiles_missing() reports it
        with open(p, 'rb') as f: have = hashlib.sha256(f.read()).hexdigest()
        if have == u['replaces'] and write:
            shutil.copyfile(os.path.join(U, t), p + '.part'); os.replace(p + '.part', p); have = u['sha256']; print(f'terrain: {t} updated')
        out.append((t, 'ok' if have == u['sha256'] else 'old' if have == u['replaces'] else 'own'))
    return out


game = a.game or find_game()
if not os.path.exists(os.path.join(game, 'Railroader_Data', 'Managed', 'Railroader.Modding.dll')):
    sys.exit(f'Railroader 0.6.3 or later not found ({game or "no Steam library has it"}): install it, or give --game')
home = os.path.abspath(a.home or os.path.join(documents(), 'Railroader')); dev = os.path.join(home, 'ModDev')
print(f'game {game}\ndata {home}')
files = json.load(open(os.path.join(ROOT, 'tools', 'setup-files.json')))
if not a.check:
    for t in ('git', 'dotnet'):
        if not shutil.which(t): sys.exit(f'{t} is not installed (docs/setup.md, What you need)')
    procs = subprocess.run(['tasklist'] if WINDOWS else ['ps', '-axo', 'command'], capture_output=True, text=True, errors='replace').stdout
    if 'railroader.exe' in procs.lower():
        sys.exit('Railroader is running: close it first (changing a mod under a running game crashes it)')
    os.makedirs(dev, exist_ok=True)
    link = os.path.join(dev, 'UintahAndWestern')
    if not os.path.exists(link):
        if WINDOWS: run(['cmd', '/c', 'mklink', '/J', link, UW])
        else: os.symlink(UW, link)      # Wine follows Unix symlinks
        print('linked ModDev/UintahAndWestern to this clone')
    elif os.path.exists(os.path.join(home, '.promoted', 'UintahAndWestern.json')): print('ModDev/UintahAndWestern is a copy made by mods/Hostler/tools/copies.py promote: left alone')
    elif not os.path.samefile(link, UW): sys.exit(f'{link} exists and is not this clone: look at what it holds, move it away, and run again')
    for m in OWN: print(f'building {m}'); build(os.path.join(MODS, m), os.path.join(dev, m))
    print('building UintahAndWestern'); build(UW, UW)
    for m in COMPANIONS:
        src = os.path.join(os.path.dirname(ROOT), m)
        if not os.path.exists(src): run(['git', 'clone', f'https://github.com/Dibujaron/{m}.git', src])
        print(f'building {m}'); build(src, os.path.join(dev, m))
    if all(os.path.exists(os.path.join(dev, p, 'Bundle')) for p in PACKS): print('model packs: already installed')
    else: print('model packs'); unpack('model-packs.tar.xz', files['model-packs.tar.xz'], dev)
    if tiles_missing(): print('terrain (a few minutes)'); unpack('uw-terrain.tar.xz', files['uw-terrain.tar.xz'], os.path.join(UW, 'Terrain'))
    else: print('terrain: already there')
    tile_updates(True)

print('\ncheck'); found, bad = {}, 0
for folder in (os.path.join(home, 'Mods'), dev):
    for m in (os.listdir(folder) if os.path.isdir(folder) else []):
        p = os.path.join(folder, m, 'Info.json')
        if os.path.exists(p): i = json.load(open(p, encoding='utf-8-sig')); found[i['identifier']] = (i, os.path.join(folder, m))
for i, (info, where) in sorted(found.items()):
    for dll in info.get('assemblies', []):
        if not os.path.exists(os.path.join(where, dll)): print(f'  MISSING {i}: {dll} is not in {where}'); bad += 1
for m, d in [(m, os.path.join(MODS, m, 'Info.json')) for m in OWN + ['UintahAndWestern']] + [(m, os.path.join(MODS, m, 'pack', 'Info.json')) for m in PACKS]:
    i = json.load(open(d, encoding='utf-8-sig'))['identifier']
    if i in found: print(f'  ok      {i} {found[i][0]["version"]}')
    else: print(f'  MISSING {i} ({m})'); bad += 1
for m in COMPANIONS:
    if os.path.exists(os.path.join(dev, m, 'Info.json')): print(f'  ok      {m}')
    else: print(f'  MISSING {m}'); bad += 1
for i, what in NEXUS.items():
    if i in found: print(f'  ok      {i} {found[i][0]["version"]}')
    else: print(f'  MISSING {i}: install by hand from Nexus into Mods: {what}'); bad += 1
n = len(tiles_missing()); bad += bool(n); print(f'  {"MISSING" if n else "ok     "} terrain' + (f': {n} tiles' if n else ''))
for t, state in tile_updates(False):
    if state == 'old': print(f'  OLD     {t}: run this script without --check to update it'); bad += 1
    if state == 'own': print(f'  note    {t} was carved on this PC and is left alone (docs/setup.md, Bringing a PC up to date)')
print('all there' if not bad else f'{bad} missing'); sys.exit(1 if bad else 0)
