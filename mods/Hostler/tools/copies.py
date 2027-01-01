"""Two copies of the game on one PC: the player's own (main) and a second one for testing (test). Everything in this folder
works on the test copy unless told otherwise, so the main one can be played while mods are built and tried.

Both run from the same install. The test copy has its own home folder (the game's -homedir option) with its own Mods, ModDev,
saves, preferences and log. The home is, in this order: the RR_TEST_HOME variable, the path in tools/home.user (not in git),
or Documents/RailroaderTest.

    python copies.py                       both homes, and which copies are running
    python copies.py setup                 make the test home from the main one (never overwrites what it already holds)
    python copies.py moddev [--main]       the ModDev folder to build into
    python copies.py using FOLDER          "closed" when no running copy has FOLDER in its home, else which copy does
    python copies.py promote [PACK ...]    copy packs from the test home's ModDev to the main one's, with the main game closed
                                           (no names: list the packs that differ). --wait waits for it to close. --force
                                           also replaces files changed in the main home since the last promotion

Promote copies a pack linked to a repository folder (UintahAndWestern) without its sources. Files it replaces go to
.promote-old in the main home until that pack's next promotion.
"""
import argparse
import csv
import ctypes
import ctypes.wintypes as wt
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import winreg

HERE = os.path.dirname(os.path.abspath(__file__))
MODS = os.path.dirname(os.path.dirname(HERE))
MAIN, TEST = "main", "test"
MAIN_HOME = os.path.join(os.path.expanduser("~"), "Documents", "Railroader")
MAIN_LOG = os.path.join(os.path.expanduser("~"), "AppData", "LocalLow", "Giraffe Lab LLC", "Railroader", "Player.log")
SIZE = (1280, 720)      # the test copy's window

# A linked pack is a source folder: these stay out of a promotion.
NOT_PAYLOAD = re.compile(r"^(bin|obj|build|src|tools|lore|reference|logo|\.vs)(/|$)|^(nexus|playthrough|trace\.)[^/]*$"
                         r"|^[^/]*\.(csproj|user)$|(^|/)__pycache__(/|$)", re.I)


def _test_home():
    path = os.environ.get("RR_TEST_HOME")
    user = os.path.join(HERE, "home.user")
    if not path and os.path.exists(user):
        with open(user, encoding="utf-8-sig") as f:
            path = f.read().strip()
    return os.path.normpath(path or os.path.join(os.path.expanduser("~"), "Documents", "RailroaderTest"))


TEST_HOME = _test_home()
HOMES = {MAIN: MAIN_HOME, TEST: TEST_HOME}
LOGS = {MAIN: MAIN_LOG, TEST: os.path.join(TEST_HOME, "Player.log")}


# ---- processes ----

def command_line(pid):
    """A process's command line, or None when Windows won't say."""
    k32, nt = ctypes.WinDLL("kernel32"), ctypes.WinDLL("ntdll")
    k32.OpenProcess.restype = wt.HANDLE
    h = k32.OpenProcess(0x1000, False, pid)      # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return None
    try:
        buf, size = ctypes.create_string_buffer(1 << 16), wt.ULONG()
        if nt.NtQueryInformationProcess(wt.HANDLE(h), 60, buf, len(buf), ctypes.byref(size)):
            return None

        class UnicodeString(ctypes.Structure):
            _fields_ = [("Length", wt.USHORT), ("MaximumLength", wt.USHORT), ("Buffer", ctypes.c_void_p)]
        s = UnicodeString.from_buffer(buf)
        return ctypes.wstring_at(s.Buffer, s.Length // 2)
    finally:
        k32.CloseHandle(wt.HANDLE(h))


def home_of(line):
    """The home folder a command line gives the game; None when the line can't be read."""
    if not line:
        return None
    m = re.search(r'\s"?-homedir"?\s+(?:"([^"]*)"|(\S+))', line, re.I)
    return os.path.normpath(m.group(1) or m.group(2)) if m else MAIN_HOME


def same(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def running():
    """[(pid, home)] for every running game; home is None if it couldn't be told."""
    r = subprocess.run(["tasklist", "/FO", "CSV", "/NH", "/FI", "IMAGENAME eq Railroader.exe"],
                       capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        raise SystemExit("tasklist failed: " + r.stderr.strip())
    pids = [int(row[1]) for row in csv.reader(io.StringIO(r.stdout)) if len(row) > 1 and row[0].lower() == "railroader.exe"]
    return [(p, home_of(command_line(p))) for p in pids]


def pid_of(copy):
    """The pid of that copy, or None. A game whose home can't be told counts as both: the careful answer."""
    for pid, home in running():
        if home is None or same(home, HOMES[copy]):
            return pid
    return None


def using(folder):
    """Which running copies have this folder in their home, as text; '' for none."""
    folder = os.path.normcase(os.path.abspath(folder)) + os.sep
    out = []
    for pid, home in running():
        if home is None or folder.startswith(os.path.normcase(os.path.abspath(home)) + os.sep):
            out.append(f"{next((c for c in HOMES if home and same(HOMES[c], home)), 'unknown')} copy (pid {pid})")
    return ", ".join(out)


# ---- preferences ----

def read_json(path):
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def write_json(path, data):
    with open(path + ".part", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    os.replace(path + ".part", path)


def installed_versions(home):
    """identifier -> version from Info.json in Mods, then ModDev (ModDev replaces Mods, as in the game)."""
    found = {}
    for folder in ("Mods", "ModDev"):
        root = os.path.join(home, folder)
        for name in sorted(os.listdir(root)) if os.path.isdir(root) else []:
            try:
                data = read_json(os.path.join(root, name, "Info.json"))
            except (OSError, ValueError):
                continue
            if data.get("identifier") and data.get("version"):
                found[data["identifier"]] = data["version"]
    return found


def sync_prefs(home):
    """Record the installed versions in Preferences.json, or the game stops at a "Mods Not Available" dialog before any mod loads."""
    path = os.path.join(home, "Preferences.json")
    prefs, installed, changes = read_json(path), installed_versions(home), []
    for key in ("mods", "clientMods"):
        for entry in prefs.get(key) or []:
            want = installed.get(entry.get("identifier"))
            if want and entry.get("enabled") and entry.get("version") != want:
                changes.append(f"{entry['identifier']} {entry.get('version')} -> {want}")
                entry["version"] = want
    if not changes:
        print("Preferences.json: recorded versions match")
        return
    shutil.copy2(path, path + ".hostler-bak")
    write_json(path, prefs)
    print("Preferences.json (backup .hostler-bak):\n  " + "\n  ".join(changes))


def no_usage_data():
    """The test copy sends the developer no usage data. 2 is the game's opted out; 0 would make it ask at every start."""
    path = os.path.join(TEST_HOME, "Preferences.json")
    prefs = read_json(path)
    settings = prefs.setdefault("settings", {})
    if settings.get("analytics") != 2 or "analytics.device-id" in settings:
        settings["analytics"] = 2
        settings.pop("analytics.device-id", None)
        write_json(path, prefs)


# ---- the window settings Unity keeps in the registry, one set for both copies ----

KEY = r"Software\Giraffe Lab LLC\Railroader"
DISPLAY = {"width": "Screenmanager Resolution Width_h182942802", "height": "Screenmanager Resolution Height_h2627697771",
           "native": "Screenmanager Resolution Use Native_h1405027254", "mode": "Screenmanager Fullscreen mode_h3630240806",
           "window_width": "Screenmanager Resolution Window Width_h2524650974",
           "window_height": "Screenmanager Resolution Window Height_h1684712807"}


def read_display():
    out = {}
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as k:
            for name, value in DISPLAY.items():
                try:
                    out[name] = winreg.QueryValueEx(k, value)[0]
                except OSError:
                    pass
    except OSError:
        pass
    return out


def is_test_display(d):
    return (d.get("width"), d.get("height"), d.get("mode")) == (*SIZE, 3)


def display_file():
    return os.path.join(TEST_HOME, "main-display.json")


def save_display():
    """Note the main game's window settings. If the test copy's are there now (a guard was cut short), keep the older note."""
    now = read_display()
    if now and not (is_test_display(now) and os.path.exists(display_file())):
        write_json(display_file(), now)


def restore_display():
    """Put the main game's settings back, only over the test copy's: a change the player makes meanwhile is left alone."""
    if not os.path.exists(display_file()):
        return False
    now, want, todo = read_display(), read_json(display_file()), {}
    if is_test_display(now):
        todo.update({k: v for k, v in want.items() if not k.startswith("window_")})
    if (now.get("window_width"), now.get("window_height")) == SIZE:
        todo.update({k: v for k, v in want.items() if k.startswith("window_")})
    todo = {k: v for k, v in todo.items() if now.get(k) != v}
    if todo:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_SET_VALUE) as k:
            for name, v in todo.items():
                winreg.SetValueEx(k, DISPLAY[name], 0, winreg.REG_DWORD, v)
    return bool(todo)


def guard(pid):
    """Runs beside the test copy: restores the window settings whenever it writes its own, until after it has closed."""
    k32 = ctypes.WinDLL("kernel32")
    k32.OpenProcess.restype = wt.HANDLE
    h = k32.OpenProcess(0x100000, False, pid)      # SYNCHRONIZE
    while h and k32.WaitForSingleObject(wt.HANDLE(h), 3000) == 0x102:
        restore_display()
    for _ in range(3):
        restore_display()
        time.sleep(1)


def start_guard(pid):
    exe = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    cmd = [exe if os.path.exists(exe) else sys.executable, os.path.abspath(__file__), "guard", str(pid)]
    quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=HERE)
    try:      # out of the terminal's job too, so closing the terminal doesn't end it
        subprocess.Popen(cmd, creationflags=0x01000208, **quiet)
    except OSError:
        subprocess.Popen(cmd, creationflags=0x208, **quiet)


# ---- the test home ----

def is_link(path):
    return os.path.islink(path) or os.path.isjunction(path)


def setup():
    """Fill in whatever the test home lacks from the main one. Packs linked to a repository stay linked."""
    if not os.path.exists(os.path.join(MAIN_HOME, "Preferences.json")):
        sys.exit(f"No Preferences.json in {MAIN_HOME}: start the game once first")
    for folder in ("Mods", "ModDev", "ModSettings", "Saves"):
        os.makedirs(os.path.join(TEST_HOME, folder), exist_ok=True)
    for folder in ("Mods", "ModDev", "ModSettings"):
        src = os.path.join(MAIN_HOME, folder)
        for name in sorted(os.listdir(src)) if os.path.isdir(src) else []:
            a, b = os.path.join(src, name), os.path.join(TEST_HOME, folder, name)
            if os.path.lexists(b):
                continue
            print(f"  {folder}/{name}")
            if is_link(a):
                link(b, os.path.realpath(a))
            elif os.path.isdir(a):
                shutil.copytree(a, b)
            else:
                shutil.copy2(a, b)
    path = os.path.join(TEST_HOME, "Preferences.json")
    if not os.path.exists(path):
        prefs = read_json(os.path.join(MAIN_HOME, "Preferences.json"))
        prefs.setdefault("settings", {}).update({"sound.volume.main": 0.0, "gfx.vsync": 2})
        have = {m["identifier"] for m in prefs.setdefault("mods", [])}
        ours = set()
        for m in os.listdir(MODS):      # this repository's own packs are all on
            for p in (os.path.join(MODS, m, "Info.json"), os.path.join(MODS, m, "pack", "Info.json")):
                if os.path.exists(p):
                    ours.add(read_json(p).get("identifier"))
        for i, v in installed_versions(TEST_HOME).items():
            if i in ours and i not in have:
                prefs["mods"].append({"identifier": i, "version": v, "enabled": True, "scope": 0})
        write_json(path, prefs)
        no_usage_data()
        print("  Preferences.json (muted, half the screen's frame rate)")
    print(f"test home ready: {TEST_HOME}")


def link(at, target):
    r = subprocess.run(["cmd", "/c", "mklink", "/J", at, target], capture_output=True, text=True, errors="replace")
    if r.returncode:
        sys.exit(f"could not link {at} to {target}: {(r.stdout + r.stderr).strip()}")


def copy_save(name):
    """Bring a railroad over from the main home if the test home lacks it. Returns its file name without the extension."""
    for home in (TEST_HOME, MAIN_HOME):
        p = os.path.join(home, "Saves", name + ".railroad")
        if os.path.exists(p):
            if home == MAIN_HOME:
                shutil.copy2(p, os.path.join(TEST_HOME, "Saves"))
                print(f"copied the railroad {name} from the main home")
            return


# ---- promote ----

def payload(root, linked):
    """relative path -> (size, mtime in ns) of a pack's files."""
    out = {}
    for d, folders, files in os.walk(root):
        rel = os.path.relpath(d, root).replace("\\", "/")
        rel = "" if rel == "." else rel + "/"
        if linked:
            folders[:] = [f for f in folders if not NOT_PAYLOAD.search(rel + f)]
        for f in files:
            if not (linked and NOT_PAYLOAD.search(rel + f)):
                s = os.stat(os.path.join(d, f))
                out[rel + f] = (s.st_size, s.st_mtime_ns)
    return out


def same_file(a, b, sa, sb):
    if sa == sb:
        return True
    if sa[0] != sb[0]:
        return False
    with open(a, "rb") as f, open(b, "rb") as g:
        while True:
            x, y = f.read(1 << 20), g.read(1 << 20)
            if x != y:
                return False
            if not x:
                return True


def compare(pack):
    src, dst = (os.path.join(h, "ModDev", pack) for h in (TEST_HOME, MAIN_HOME))
    if is_link(dst) and os.path.realpath(src) == os.path.realpath(dst):
        return src, dst, payload(src, True), {}, None
    a = payload(src, is_link(src))
    b = payload(dst, False) if os.path.isdir(dst) else {}
    changed = [f for f in a if f not in b or not same_file(os.path.join(src, f), os.path.join(dst, f), a[f], b[f])]
    return src, dst, a, b, (changed, [f for f in b if f not in a])


def note_file(pack):
    return os.path.join(MAIN_HOME, ".promoted", pack + ".json")


def promote(pack, force):
    src = os.path.join(TEST_HOME, "ModDev", pack)
    if not os.path.exists(os.path.join(src, "Info.json")):
        sys.exit(f"no pack {pack} in {os.path.join(TEST_HOME, 'ModDev')}")
    src, dst, a, b, diff = compare(pack)
    if is_link(dst) and diff is None:      # both homes read the repository: give the main one a copy of its own
        new = os.path.join(MAIN_HOME, ".promote-new", pack)
        if os.path.exists(new):
            shutil.rmtree(new)
        print(f"{pack}: copying {len(a)} files ({sum(s for s, _ in a.values()) / 1e9:.1f} GB)", flush=True)
        for f in a:
            os.makedirs(os.path.dirname(os.path.join(new, f)), exist_ok=True)
            shutil.copy2(os.path.join(src, f), os.path.join(new, f))
        if pid_of(MAIN):
            sys.exit(f"{pack}: NOT PROMOTED, the main game started during the copy. Nothing in its ModDev changed")
        os.rmdir(dst)      # a junction: removes the link, not what it points to
        os.rename(new, dst)
        print(f"{pack}: the main home has its own copy now, not a link")
    else:
        if is_link(dst):
            sys.exit(f"{dst} is a link to {os.path.realpath(dst)}: not touched")
        changed, gone = diff
        if not changed and not gone:
            print(f"{pack}: already the same")
            return
        if b and os.path.exists(note_file(pack)) and not force:
            was = read_json(note_file(pack))
            # the game and the mods may add files of their own; only an edit of something promoted would be lost
            edited = [f for f in changed + gone if f in b and f in was and list(b[f]) != was[f]]
            if edited:
                sys.exit(f"{pack}: NOT PROMOTED. Changed in the main home since the last promotion: {', '.join(edited[:8])}. "
                         "Look at them first (an edit made in the main game's map editor?); --force replaces them")
        old = os.path.join(MAIN_HOME, ".promote-old", pack)
        if os.path.exists(old):
            shutil.rmtree(old)
        for f in changed + gone:
            if f in b:
                os.makedirs(os.path.dirname(os.path.join(old, f)), exist_ok=True)
                os.rename(os.path.join(dst, f), os.path.join(old, f))
        for f in changed:
            os.makedirs(os.path.dirname(os.path.join(dst, f)), exist_ok=True)
            shutil.copy2(os.path.join(src, f), os.path.join(dst, f))
        print(f"{pack}: {len(changed)} files copied, {len(gone)} removed" + (" (the old ones are in .promote-old)" if b else ""))
    os.makedirs(os.path.dirname(note_file(pack)), exist_ok=True)
    write_json(note_file(pack), payload(dst, False))


def promote_all(packs, force, wait):
    if not packs:
        for p in sorted(os.listdir(os.path.join(TEST_HOME, "ModDev"))):
            if os.path.exists(os.path.join(TEST_HOME, "ModDev", p, "Info.json")):
                diff = compare(p)[4]
                print(f"  {p}: " + ("both homes read the repository" if diff is None else "same" if not any(diff)
                                    else f"{len(diff[0])} files to copy, {len(diff[1])} to remove"))
        return 0
    if pid_of(MAIN) and not wait:
        sys.exit("NOT PROMOTED: the main game is running (changing a mod under it crashes it). Close it first, or add --wait")
    held = 0
    while wait and held < 3:      # three looks in a row, so a restart isn't taken for closed
        held = 0 if pid_of(MAIN) else held + 1
        time.sleep(2)
    for p in packs:
        if pid_of(MAIN):
            sys.exit(f"{p}: NOT PROMOTED, the main game has started")
        promote(p, force)
    sync_prefs(MAIN_HOME)
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="do")
    sub.add_parser("setup")
    sub.add_parser("moddev").add_argument("--main", action="store_true")
    sub.add_parser("using").add_argument("folder")
    sub.add_parser("guard").add_argument("pid", type=int)
    p = sub.add_parser("promote")
    p.add_argument("packs", nargs="*")
    p.add_argument("--force", action="store_true")
    p.add_argument("--wait", action="store_true")
    a = ap.parse_args()
    if a.do == "setup":
        setup()
    elif a.do == "moddev":
        print(os.path.join(HOMES[MAIN if a.main else TEST], "ModDev"))
    elif a.do == "using":
        print(using(a.folder) or "closed")
    elif a.do == "guard":
        guard(a.pid)
    elif a.do == "promote":
        return promote_all(a.packs, a.force, a.wait)
    else:
        for c in HOMES:
            print(f"{c}: {HOMES[c]}" + (f", running (pid {pid_of(c)})" if pid_of(c) else ", closed"))


if __name__ == "__main__":
    sys.exit(main())
