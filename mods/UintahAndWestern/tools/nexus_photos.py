"""Take the U&W Nexus page's photos again, all of them, with nobody at the controls.

    python tools/nexus_photos.py                    every shot in nexus_photos.json, then a contact sheet
    python tools/nexus_photos.py hero work          only these
    python tools/nexus_photos.py --list             the shots and what each shows
    python tools/nexus_photos.py --check            test the shot list against the map, without the game
    options: --out DIR   --new-railroad   --keep-open (leave the game running at the end)   --draft (1280x720 instead of 2560x1440)

It works in Hostler's test copy of the game (mods/Hostler/README.md), never in the player's own. It starts that copy if
it isn't running and makes a railroad of its own the first time (RAILROAD below): a new game on the map, so the cars are the
starting fleet itself, with its road numbers, paint and wear (src/Progression.cs). For each shot it loads that railroad afresh,
sets the time and weather, moves the cars named to the line as one train, loads or empties them, opens the throttle, gets the
train rolling, and presses the shutter when the engine reaches the mark. Nothing is saved afterwards.
--new-railroad starts that railroad again: do it after the starting fleet or the map's tracks change.
If another railroad is loaded, it stops rather than take the test copy from someone else.

The shot list explains its own settings (_settings in nexus_photos.json). Every position is measured from the track, so a
shot survives small changes to the line. Natural light only: no fill light, no brightening (author, 2026-12-30).
"""
import argparse, datetime, json, math, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HOSTLER = os.path.join(ROOT, '..', 'Hostler', 'tools')
MAP_ID, RAILROAD, MARK, NAME = 'dibujaron/uintah-and-western', 'uintah-western', 'UW', 'Uintah & Western'
PORT = 47250                 # RAILROAD is the file name the game makes of NAME, which the tenders are lettered with
sys.path.insert(0, HOSTLER)   # copies.py, for the test copy's folders
PAUSE = 0.06                 # s between looks at a moving train


class ShotError(Exception):
    pass


# ---- the line ----

class Line:
    """A line of the map as a polyline with distances, from the node ids' chainage (N-ml-xxxx-069180 is km 69.18)."""
    def __init__(self, graph, tag):
        N, S = graph['nodes'], graph['segments']
        found = [(int(m.group(1)), k) for k in S if (m := re.match(rf'S-{tag}-[^-]+-(\d+)$', k))]
        if not found:
            raise ShotError(f'no line "{tag}" on the map')
        self.pts, self.segs = [], []                        # (km, x, y, z); (id, km from, km to, a is first)
        km = lambda n: int(re.search(r'-(\d+)$', n).group(1)) / 1000 if re.match(rf'N-{tag}-[^-]+-\d+$', n) else None
        for _, k in sorted(found):
            a, b = S[k]['a'], S[k]['b']
            if km(a) is None or km(b) is None:
                continue
            first = km(a) <= km(b)
            lo, hi = (a, b) if first else (b, a)
            self.segs.append((k, km(lo), km(hi), first))
            self.pts += [(km(n), *N[n]['position']) for n in (lo, hi)]
        self.pts = sorted(set(self.pts))

    def at(self, km):
        """Position at a chainage, and the heading toward rising chainage."""
        p = self.pts
        i = max(1, min(len(p) - 1, next((j for j, q in enumerate(p) if q[0] >= km), len(p) - 1)))
        a, b = p[i - 1], p[i]
        t = (km - a[0]) / ((b[0] - a[0]) or 1)
        pos = tuple(a[j] + t * (b[j] - a[j]) for j in (1, 2, 3))
        c, d = p[max(0, i - 2)], p[min(len(p) - 1, i + 1)]  # heading over three segments: the curve, not one chord
        h = (d[1] - c[1], d[3] - c[3])
        n = math.hypot(*h)
        return pos, (h[0] / n, h[1] / n)

    def km_of(self, x, z, near, reach=1.5):
        """Chainage of the nearest point of the line within `reach` km of `near`."""
        best = (1e9, near)
        for a, b in zip(self.pts, self.pts[1:]):
            if b[0] < near - reach or a[0] > near + reach:
                continue
            dx, dz = b[1] - a[1], b[3] - a[3]
            t = max(0, min(1, ((x - a[1]) * dx + (z - a[3]) * dz) / ((dx * dx + dz * dz) or 1)))
            best = min(best, (math.hypot(a[1] + t * dx - x, a[3] + t * dz - z), a[0] + t * (b[0] - a[0])))
        return best[1]

    def location(self, km, end):
        """Hostler's location text for a chainage: SEGMENT|a or b|metres from that end."""
        for k, lo, hi, first in self.segs:
            if lo <= km <= hi:
                from_a = (km - lo if first else hi - km) * 1000
                return f'{k}|{end}|{from_a if end == "a" else (hi - lo) * 1000 - from_a:.2f}'
        raise ShotError(f'no track at km {km}')


class Spot:
    """Straight track anywhere, such as at a platform, used as a line: km 0 is the point given, rising the way the train faces."""
    def __init__(self, graph, x, z, facing):
        self.graph, h = graph, math.radians(facing)
        self.dir = math.sin(h), math.cos(h)
        self.x, self.z = x, z
        self.x, self.y, self.z = self._near(0)[1]

    def _near(self, m):
        x, z = self.x + self.dir[0] * m, self.z + self.dir[1] * m
        best = (1e9,)
        for k, seg in self.graph['segments'].items():
            a, b = (self.graph['nodes'][seg[e]]['position'] for e in 'ab')
            if min(abs(a[0] - x), abs(b[0] - x)) > 300 or min(abs(a[2] - z), abs(b[2] - z)) > 300:
                continue
            dx, dz = b[0] - a[0], b[2] - a[2]
            t = max(0, min(1, ((x - a[0]) * dx + (z - a[2]) * dz) / ((dx * dx + dz * dz) or 1)))
            q = [u + t * (v - u) for u, v in zip(a, b)]
            best = min(best, (math.hypot(q[0] - x, q[2] - z), q, k, t * math.hypot(dx, dz), math.hypot(dx, dz)))
        if best[0] > 3:
            raise ShotError(f'no track within 3 m of {x:.0f}, {z:.0f}')
        return best

    def at(self, km):
        return (self.x + self.dir[0] * km * 1000, self.y, self.z + self.dir[1] * km * 1000), self.dir

    def km_of(self, x, z, near=0, reach=0):
        return ((x - self.x) * self.dir[0] + (z - self.z) * self.dir[1]) / 1000

    def location(self, km, end):
        _, _, k, along, length = self._near(km * 1000)
        return f'{k}|{end}|{along if end == "a" else length - along:.2f}'


class Ground:
    """Heights from the map's tiles; None where there is no tile."""
    def __init__(self):
        sys.path.insert(0, HERE)
        import rrterrain, terrain_paths
        self.t = rrterrain.Terrain(terrain_paths.LIVE)

    def __call__(self, x, z):
        try:
            return float(self.t.height(x, z))
        except (OSError, KeyError, AssertionError):
            return None


def camera_for(shot, line, ground):
    """The camera and its target in game coordinates, lifted clear of the ground, and how much ground hides the train."""
    d = 1 if shot.get('toward', 'up') == 'up' else -1
    (x, y, z), (hx, hz) = line.at(shot['km'])
    hx, hz = hx * d, hz * d
    place = lambda v: (x + hx * v[0] + hz * v[1], y + v[2], z + hz * v[0] - hx * v[1])
    pos, look = place(shot['camera']), place(shot['look'])
    g = ground(pos[0], pos[2])
    if g is None:
        raise ShotError('the camera is off the edge of the ground')
    if pos[1] < g + 2:
        pos = (pos[0], g + 2, pos[2])
    hidden, n, back = 0, 0, shot.get('visible', 80)          # the last `visible` metres of the train should be in sight
    for m in range(0, back + 1, 5):
        (tx, ty, tz), _ = line.at(shot['km'] - d * m / 1000)
        n += 1
        for i in range(1, 60):
            f = i / 60
            q = [a + f * (b - a) for a, b in zip(pos, (tx, ty + 1, tz))]                 # 1 m over the rail: the running gear counts
            h = ground(q[0], q[2])
            if h is not None and h > q[1] and f < .97:
                hidden += 1
                break
    return pos, look, hidden / n


def sightline(shot, line, pos):
    """Circles over the ground between the camera and the train, for Hostler to hide the trees in (this session only)."""
    radius = shot.get('cut_radius', 6)
    step = radius * 1.3                                     # circles this far apart leave no gaps; many more make the game slow to close
    d, out = 1 if shot.get('toward', 'up') == 'up' else -1, {}
    for m in range(-10, shot.get('visible', 80) + 11, 5):
        (x, _, z), _ = line.at(shot['km'] - d * m / 1000)
        n = max(1, int(math.hypot(x - pos[0], z - pos[2]) / 5))
        for i in range(n):
            q = [a + i / n * (b - a) for a, b in ((pos[0], x), (pos[2], z))]
            out.setdefault((round(q[0] / step), round(q[1] / step)), [round(v / step) * step for v in q])
    return ';'.join('%.1f,%.1f,%.1f' % (*q, radius) for q in out.values())


# ---- the game ----

def call(endpoint, timeout=60, **query):
    url = f'http://127.0.0.1:{PORT}{endpoint}?' + urllib.parse.urlencode(query)
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise ShotError(endpoint + ': ' + e.read().decode(errors='replace')[:300]) from None


def say(command):
    out = (call('/console', cmd=command).get('output') or '')
    if re.search(r'error|not available|not found|unknown', out, re.I):
        raise ShotError(f'{command}: {out.strip()[:200]}')
    return out


def close_windows():
    try:
        call('/close', all=1)
    except ShotError:
        pass                                                # none open


def up():
    try:
        return call('/status', timeout=5)
    except (OSError, ShotError):
        return None


def tool(name, *args):
    return subprocess.run([sys.executable, os.path.join(HOSTLER, name), *args], capture_output=True, text=True, errors='replace')


def open_game(fresh):
    """The test copy with our own railroad loaded. True if we started it."""
    started = False
    saves = None
    st = up()
    if not st:
        print('starting the test copy', flush=True)
        r = tool('launch.py')
        if r.returncode:
            sys.exit('launch.py failed:\n' + (r.stdout + r.stderr)[-1500:])
        started = True
        for _ in range(90):
            st = up()
            if st:
                break
            time.sleep(2)
        else:
            sys.exit('the test copy started but Hostler does not answer')
    elif st['inGame']:
        if (st.get('session') or {}).get('railroadName') != NAME:
            sys.exit('The test copy has another railroad loaded, so someone may be using it. Close it, or go to its main menu, first.')
    for _ in range(60):                                     # the menu takes a moment to know its saves
        try:
            saves = call('/saves')
            break
        except ShotError:
            time.sleep(1)
    have = any(s['railroad'] == RAILROAD for s in saves or [])
    if have and fresh:
        import copies
        if (up() or {}).get('inGame'):
            sys.exit('--new-railroad needs the test copy at its main menu, or closed')
        os.rename(*(os.path.join(copies.TEST_HOME, 'Saves', RAILROAD + x) for x in ('.railroad', datetime.datetime.now().strftime('-old-%Y%m%d-%H%M%S'))))
        have = False
    if not have:
        print('making the railroad', RAILROAD, flush=True)
        for attempt in range(10):
            try:
                call('/new', timeout=900, map=MAP_ID, name=NAME, mark=MARK)
                break
            except ShotError as e:
                if 'main menu' not in str(e) or attempt == 9 or up()['inGame']:
                    raise
                time.sleep(2)
        prepare()
        call('/console', cmd='/savegame')
        time.sleep(5)
    close_windows()
    return started


def prepare():
    """What a new railroad needs before its cars can be moved; does nothing to one that has it."""
    close_windows()
    say('/mode sandbox permanent')                          # moving and loading cars are sandbox only
    close_windows()


def numbers(text):
    """"601-604, 51" as ["601", "602", "603", "604", "51"]."""
    out = []
    for part in str(text).replace(' ', '').split(','):
        m = re.match(r'^(\d+)-(\d+)$', part)
        out += [str(n) for n in range(int(m[1]), int(m[2]) + 1)] if m else [part]
    return out


def train_of(shot, extra):
    """The road numbers in a shot's train, front to rear. A leading - turns the car round."""
    out = [n for item in shot['train'] for n in (numbers(item) if not str(item).startswith('-') else [item])]
    plain = [n.lstrip('-') for n in out]
    if len(set(plain)) != len(plain):
        raise ShotError('a car is in the train twice')
    return out


def on_railroad():
    """Road number -> car, for the railroad's own cars."""
    return {c['name'][len(MARK) + 1:]: c for c in call('/cars', limit=2000) if c['name'].startswith(MARK + ' ')}


def place_train(wanted, extra, line, km, d):
    """The cars, by number, on the line as one train with its front at km, facing the way it will run."""
    have = on_railroad()
    plain = [n.lstrip('-') for n in wanted]
    missing = [n for n in plain if n not in have]
    if bad := [n for n in missing if n not in extra]:
        raise ShotError(f'no car numbered {", ".join(bad)}; the railroad has {", ".join(sorted(have))}')
    why = []
    for end in 'ab':                                        # a location has a direction; one end of the segment gives ours
        loc = line.location(km, end)
        try:
            if missing:                                     # cars the starting fleet hasn't got: made here, then coupled in
                call('/spawn', **{'def': ','.join(extra[n]['def'] for n in missing), 'num': ','.join(missing), 'loc': loc})
                have, missing = on_railroad(), []
            ids = []
            for n in wanted:
                car = have[n.lstrip('-')]
                ids.append(('-' if n.startswith('-') else '') + car['id'])
                if (tender := have.get(n.lstrip('-') + 'T')):
                    ids.append(tender['id'])
            cars = call('/place', cars=','.join(ids), loc=loc)['cars']
        except ShotError as e:
            why.append(str(e))
            continue
        front, rear = (line.km_of(c['position'][0], c['position'][2], km) for c in (cars[0], cars[-1]))
        if (front - rear) * d > 0:
            return cars
        why.append('it faced the other way')
    raise ShotError('could not place the train: ' + ' / '.join(why))


def dress(shot, extra, have):
    """Paint and wear for the added cars (the fleet has its own), and the loads the shot asks for."""
    for n in (n.lstrip('-') for n in train_of(shot, extra)):
        if n in extra:
            say(f'/set {have[n]["id"]} _condition {extra[n].get("condition", .8)}')
            if extra[n].get('paint'):
                say(f"/set {have[n]['id']} style '{json.dumps({'id': extra[n]['paint']})}'")
    for cars, load in shot.get('load', {}).items():
        for n in numbers(cars):
            say(f'/setload {have[n]["id"]} {load}' + ('' if load == 'empty' else ' 100%'))


def select(car):
    call('/open', link='car:' + car)
    call('/click', label='Select')
    close_windows()


def roll(shot, cars, line, d):
    """Get the train running and return when the engine's front is at the mark."""
    turned = {MARK + ' ' + str(n)[1:] for n in shot['train'] if str(n).startswith('-')}
    backward = {c['id'] for c in cars if c['name'] in turned}   # these pull the train's way in reverse
    engines = [c['id'] for c in cars if re.search(r'/(ls-|wpy-)', c['definition'])]
    if not engines or engines[0] != cars[0]['id']:
        raise ShotError('the train needs its engine in front')
    for c in cars:
        call('/console', cmd=f'/set {c["id"]} handbrake 0')
    mph, mark = shot.get('mph', 12), shot['km']
    for e in engines:
        for key, v in (('locoBrake', 0), ('trainBrake', 0), ('reverser', shot.get('reverser', .6) * (-1 if e in backward else 1)), ('throttle', shot.get('throttle', .6)),
                       ('headlight', 1 if shot.get('headlight') else 0)):
            say(f'/set {e} {key} {v}')
    select(engines[0])
    half = cars[0]['length'] / 2000
    front = lambda: (lambda p: line.km_of(p[0], p[2], mark) + d * half)(call('/car', id=engines[0], limit=1)['car']['position'])
    start, sign, last, pushed = front(), 1, time.time(), 0
    say(f'/speed {mph}')
    time.sleep(.5)
    if (front() - start) * d < 0:                           # which sign runs forward depends on how the engine stands
        sign = -1
    limit = time.time() + shot.get('run', 120) / (mph * .447) * 2.5 + 20
    was, at = front(), time.time()
    while True:
        now, t = front(), time.time()
        left = (mark - now) * d * 1000
        speed = (now - was) * d * 1000 / max(t - at, 1e-3)
        was, at = now, t
        if left <= max(speed, 0) * .1:
            return speed / .447, left
        if t - last > 1.0 and abs(speed / .447 - mph) > 1.5:  # brakes still releasing, or a grade: hold the speed asked for
            say(f'/speed {sign * mph}')
            last, pushed = t, pushed + 1
        if t > limit:
            raise ShotError(f'the train did not reach the mark: {left:.0f} m short at {speed / .447:.1f} mph')
        time.sleep(PAUSE)


def take(shot, extra, lines, ground, out, scale):
    line, d = lines(shot['line']), 1 if shot.get('toward', 'up') == 'up' else -1
    pos, look, _ = camera_for(shot, line, ground)
    fmt = lambda v: '%.2f,%.2f,%.2f' % tuple(v)
    aim = lambda: call('/camera', pos=fmt(pos), look=fmt(look), fov=shot.get('fov', 40))
    call('/load', timeout=900, railroad=RAILROAD)           # the fleet back where it starts, and nothing left of the last shot
    prepare()
    sky = call('/light', time=shot['time'], weather=shot.get('weather', 'clear'))
    if shot.get('weather', 'clear').lower() not in json.dumps(sky.get('weathers')).lower():   # the game takes a wrong name silently
        raise ShotError(f'no weather called {shot["weather"]}: {sky.get("weathers")}')
    if shot.get('cut_trees'):
        call('/cuttrees', clear=1, at=sightline(shot, line, pos))
    aim()                                                   # first, so the ground and the town load while the train is made up
    began = time.time()
    path = os.path.join(out, shot['name'] + '.png')
    run = shot.get('run', 120)
    for other in shot.get('standing', []):                  # trains that only stand there
        l2, d2 = lines(other['line']), 1 if other.get('toward', 'up') == 'up' else -1
        place_train(train_of(other, extra), extra, l2, other['km'], d2)
        dress(other, extra, on_railroad())
    train = place_train(train_of(shot, extra), extra, line, shot['km'] - d * run / 1000, d)
    dress(shot, extra, on_railroad())
    time.sleep(max(0, shot.get('settle', 12) - (time.time() - began)))
    call('/light', time=shot['time'], weather=shot.get('weather', 'clear'))   # the clock ran on meanwhile
    aim()
    mph, off = roll(shot, train, line, d) if run else (0, 0)
    r = call('/screenshot', path=path.replace('\\', '/'), settle=0, scale=scale)
    if r.get('windows'):
        print('   note: windows were open (not in the picture):', ', '.join(r['windows']))
    return path, f'{mph:.0f} mph, {off:+.1f} m from the mark'


def sheet(files, path):
    from PIL import Image, ImageDraw
    w, h, cols = 960, 540, 2
    page = Image.new('RGB', (w * cols, h * ((len(files) + cols - 1) // cols)))
    for i, f in enumerate(files):
        x = Image.open(f).convert('RGB').resize((w, h))
        ImageDraw.Draw(x).text((10, 6), os.path.basename(f)[:-4], fill=(255, 255, 0), font_size=22)
        page.paste(x, (w * (i % cols), h * (i // cols)))
    page.save(path, quality=90)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('shots', nargs='*')
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--new-railroad', action='store_true')
    ap.add_argument('--draft', action='store_true')
    ap.add_argument('--keep-open', action='store_true')
    ap.add_argument('--out', default=None)
    ap.add_argument('--file', default=os.path.join(HERE, 'nexus_photos.json'))
    a = ap.parse_args()
    with open(a.file, encoding='utf-8') as f:
        book = json.load(f)
    extra = book['added_stock']
    names = [s['name'] for s in book['shots']]
    if bad := [n for n in a.shots if n not in names]:
        sys.exit(f'no shot called {", ".join(bad)}; there are: {", ".join(names)}')
    shots = [s for s in book['shots'] if (s['name'] in a.shots if a.shots else not s.get('spare'))]
    if a.list:
        for s in book['shots']:
            print(f"{s['name']:16} {s['line'] if isinstance(s['line'], str) else 'at'} km {s['km']:<8} {s['time']}  {s['shows']}" + ('  (spare)' if s.get('spare') else ''))
        return
    with open(os.path.join(ROOT, 'Data', 'Map.json'), encoding='utf-8') as f:
        graph = json.load(f)['graph']
    made = {}
    lines = lambda tag: made.get(str(tag)) or made.setdefault(str(tag), Spot(graph, *tag) if isinstance(tag, list) else Line(graph, tag))
    ground, wrong = Ground(), 0
    for s in shots:
        try:
            pos, _, hidden = camera_for(s, lines(s['line']), ground)
            train_of(s, extra)
            lines(s['line']).location(s['km'], 'a')
            if a.check:
                print(f"{s['name']:16} camera {pos[0]:.0f}, {pos[1]:.0f}, {pos[2]:.0f}; ground hides {hidden:.0%} of the train")
            elif hidden > .3:
                print(f"{s['name']}: the ground may hide {hidden:.0%} of the train")
        except ShotError as e:
            wrong += 1
            print(f"{s['name']}: {e}")
    if a.check or wrong:
        return 1 if wrong else 0
    out = os.path.abspath(a.out or os.path.join(os.path.expanduser('~'), 'Pictures', 'Screenshots', 'U&W Nexus',
                                                'auto-' + datetime.datetime.now().strftime('%Y-%m-%d-%H%M')))
    os.makedirs(out, exist_ok=True)
    started, done, failed = open_game(a.new_railroad), [], []
    try:
        for s in shots:
            for attempt in (1, 2):
                try:
                    path, note = take(s, extra, lines, ground, out, 1 if a.draft else 2)
                    done.append(path)
                    print(f"{s['name']}: {note}", flush=True)
                    break
                except ShotError as e:
                    print(f"{s['name']}: {'trying again' if attempt == 1 else 'FAILED'}: {e}", flush=True)
                    if attempt == 2:
                        failed.append(s['name'])
        if done:
            sheet(done, os.path.join(out, 'contact-sheet.jpg'))
    finally:
        if started and not a.keep_open:
            try:
                call('/quit')
            except (OSError, ShotError):
                pass
            tool('game_status.py', '--wait', 'closed', '--timeout', '180')
    print(f'{len(done)} photos in {out}' + (f'; FAILED: {", ".join(failed)}' if failed else ''))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
