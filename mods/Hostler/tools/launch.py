"""Start Railroader with Hostler on, past the boot "Mods Not Available" dialog.

That dialog comes before any mod loads, so Hostler can't answer it. It appears when the versions
recorded in Preferences.json differ from the installed ones. This script records the installed
versions first (a backup goes beside the file), which is what "Use Installed Versions" would do.
It touches nothing while the game runs.

    python tools/launch.py [--port 47250] [--load RAILROAD [--save SLUG]] [--no-sync] [--let-focus]

The game takes focus (and in fullscreen the mouse) when its window opens. From launch until the load
is done, this script hands focus back to the window you were last using and releases any cursor clip,
unless --let-focus.
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import threading
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

APP_ID = "1683150"
HOME = os.path.join(os.path.expanduser("~"), "Documents", "Railroader")
PREFS = os.path.join(HOME, "Preferences.json")
STEAM = r"C:\Program Files (x86)\Steam\steam.exe"


def game_running():
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Railroader.exe"], capture_output=True, text=True).stdout
    return "Railroader.exe" in out


def installed_versions():
    """identifier -> version from Info.json in Mods, then ModDev (ModDev replaces Mods, as in the game)."""
    found = {}
    for folder in ("Mods", "ModDev"):
        root = os.path.join(HOME, folder)
        if not os.path.isdir(root):
            continue
        for name in sorted(os.listdir(root)):
            info = os.path.join(root, name, "Info.json")
            try:
                with open(info, encoding="utf-8-sig") as f:
                    data = json.load(f)
            except (OSError, ValueError):
                continue
            if data.get("identifier") and data.get("version"):
                found[data["identifier"]] = data["version"]
    return found


def sync_prefs():
    with open(PREFS, encoding="utf-8-sig") as f:
        prefs = json.load(f)
    installed = installed_versions()
    changes = []
    for key in ("mods", "clientMods"):
        for entry in prefs.get(key) or []:
            want = installed.get(entry.get("identifier"))
            if want and entry.get("enabled") and entry.get("version") != want:
                changes.append(f"{entry['identifier']} {entry.get('version')} -> {want}")
                entry["version"] = want
    if not changes:
        print("Preferences.json: recorded versions match")
        return
    shutil.copy2(PREFS, PREFS + ".hostler-bak")
    with open(PREFS, "w", encoding="utf-8") as f:
        json.dump(prefs, f, indent=2)
        f.write("\n")
    print("Preferences.json (backup .hostler-bak):\n  " + "\n  ".join(changes))


class FocusKeeper(threading.Thread):
    """Gives focus back whenever the game's window takes it, to the last other window in front."""

    def __init__(self):
        super().__init__(daemon=True)
        self.u32 = ctypes.WinDLL("user32", use_last_error=True)
        self.k32 = ctypes.WinDLL("kernel32")
        self.u32.GetForegroundWindow.restype = wt.HWND
        self.last_other = self.u32.GetForegroundWindow()
        self.stop_at = None
        self.restored = 0

    def is_game(self, hwnd):
        if not hwnd:
            return False
        cls = ctypes.create_unicode_buffer(64)
        self.u32.GetClassNameW(hwnd, cls, 64)
        title = ctypes.create_unicode_buffer(64)
        self.u32.GetWindowTextW(hwnd, title, 64)
        return cls.value == "UnityWndClass" and title.value == "Railroader"

    def give_back(self):
        target = self.last_other
        if not target or not self.u32.IsWindow(target):
            return
        # Windows refuses SetForegroundWindow from a background process unless it saw input since:
        # tap Alt (down, up; nothing else) so the call is allowed. Borrowing the foreground thread's
        # input state (AttachThreadInput) alone did not work (2026-12-21: 95 tries, game stayed in front).
        self.u32.keybd_event(0x12, 0, 0, 0)
        self.u32.keybd_event(0x12, 0, 2, 0)
        self.u32.SetForegroundWindow(target)
        self.u32.ClipCursor(None)
        self.restored += 1

    def run(self):
        while self.stop_at is None or time.time() < self.stop_at:
            hwnd = self.u32.GetForegroundWindow()
            if self.is_game(hwnd):
                self.give_back()
            elif hwnd:
                self.last_other = hwnd
            time.sleep(0.2)

    def finish(self, grace=5.0):
        self.stop_at = time.time() + grace
        self.join()


def get(url, timeout):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.load(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=47250)
    ap.add_argument("--no-sync", action="store_true", help="leave Preferences.json alone")
    ap.add_argument("--load", metavar="RAILROAD")
    ap.add_argument("--save", metavar="SLUG")
    ap.add_argument("--timeout", type=float, default=240)
    ap.add_argument("--let-focus", action="store_true", help="let the game keep focus when it opens")
    args = ap.parse_args()

    base = f"http://127.0.0.1:{args.port}"
    keeper = None
    if game_running():
        try:
            print("Already running:", get(base + "/status", 5)["session"])
        except OSError:
            sys.exit("Railroader is running without Hostler answering; close it first (nothing changed)")
    else:
        if not args.no_sync:
            sync_prefs()
        keeper = None if args.let_focus else FocusKeeper()
        if keeper:
            keeper.start()
        flag = "-hostler" if args.port == 47250 else f"-hostler={args.port}"
        subprocess.Popen([STEAM, "-applaunch", APP_ID, flag])
        start = time.time()
        while True:
            try:
                status = get(base + "/status", 5)
                if status["session"]["state"] == "menu" or status["inGame"]:
                    break
            except OSError:
                pass
            if time.time() - start > args.timeout:
                sys.exit(f"No answer from Hostler after {args.timeout:.0f} s: a boot dialog? Run tools/wincap.ps1 to look")
            time.sleep(2)
        print(f"Hostler up after {time.time() - start:.0f} s")

    if args.load:
        q = f"railroad={urllib.parse.quote(args.load)}" + (f"&save={urllib.parse.quote(args.save)}" if args.save else "")
        try:
            print(json.dumps(get(f"{base}/load?{q}", 900), indent=2))
        except urllib.error.HTTPError as e:
            sys.exit(f"/load failed ({e.code}): {e.read().decode()}")
    if keeper:
        keeper.finish()
        if keeper.restored:
            print(f"Gave focus back {keeper.restored}x")


if __name__ == "__main__":
    main()
