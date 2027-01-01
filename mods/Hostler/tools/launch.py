"""Start the test copy of Railroader with Hostler on, past the boot "Mods Not Available" dialog.

    python tools/launch.py [--load RAILROAD [--save SLUG]] [--port N] [--no-sync] [--let-focus]
    python tools/launch.py --main ...      the player's own copy instead: only when they ask for it

The test copy has its own home folder (see copies.py), made from the main one the first time. It runs in a 1280x720 window,
muted, beside the main game, which is left alone. --load brings a railroad over from the main home if the test home lacks it.
Hostler answers on port 47250 for the test copy and 47251 for the main one.

That dialog comes before any mod loads, so Hostler can't answer it. It appears when the versions recorded in
Preferences.json differ from the installed ones. This script records the installed versions first (a backup goes beside the
file), which is what "Use Installed Versions" would do.

The game takes focus (and in fullscreen the mouse) when its window opens. From launch until the load is done, this script
hands focus back to the window you were last using, unless --let-focus.
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import winreg

import copies

APP_ID = "1683150"
PORTS = {copies.TEST: 47250, copies.MAIN: 47251}


def steam_path():
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
        return os.path.normpath(winreg.QueryValueEx(k, "SteamPath")[0])


def game_exe():
    libs = [steam_path()]
    vdf = os.path.join(libs[0], "steamapps", "libraryfolders.vdf")
    if os.path.exists(vdf):
        with open(vdf, encoding="utf-8") as f:
            libs += [line.split('"')[3].replace("\\\\", "\\") for line in f if line.strip().startswith('"path"')]
    for lib in libs:
        exe = os.path.join(lib, "steamapps", "common", "Railroader", "Railroader.exe")
        if os.path.exists(exe):
            return exe
    sys.exit("Railroader.exe not found in any Steam library")


def start_main(*args):
    """The player's own copy: through Steam, or straight from the exe while another copy runs, when Steam would refuse."""
    if copies.running():
        exe = game_exe()
        subprocess.Popen([exe, *args], env=dict(os.environ, SteamAppId=APP_ID, SteamGameId=APP_ID), cwd=os.path.dirname(exe),
                         creationflags=0x208, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return "beside the test copy"
    subprocess.Popen([os.path.join(steam_path(), "steam.exe"), "-applaunch", APP_ID, *args])
    return "through Steam"


def start_test(port):
    """Steam won't start a game twice, so run the exe; with the app id in its environment it doesn't hand over to Steam."""
    copies.save_display()
    si = subprocess.STARTUPINFO()
    si.dwFlags, si.wShowWindow = 1, 4      # show without activating
    exe, (w, h) = game_exe(), copies.SIZE
    p = subprocess.Popen(
        [exe, f"-hostler={port}", "-homedir", copies.TEST_HOME, "-logFile", copies.LOGS[copies.TEST],
         "-screen-fullscreen", "0", "-screen-width", str(w), "-screen-height", str(h)],
        env=dict(os.environ, SteamAppId=APP_ID, SteamGameId=APP_ID), cwd=os.path.dirname(exe), startupinfo=si,
        creationflags=0x208, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    copies.start_guard(p.pid)
    return p.pid


class FocusKeeper(threading.Thread):
    """Gives focus back whenever this game's window takes it, to the last other window in front (the player's own game, say)."""

    def __init__(self):
        super().__init__(daemon=True)
        self.u32 = ctypes.WinDLL("user32", use_last_error=True)
        self.k32 = ctypes.WinDLL("kernel32")
        self.u32.GetForegroundWindow.restype = wt.HWND
        self.pid = None      # set once the game has started; None matches nothing
        self.last_other = self.u32.GetForegroundWindow()
        self.stop_at = None
        self.restored = 0

    def is_game(self, hwnd):
        owner = wt.DWORD()
        self.u32.GetWindowThreadProcessId(wt.HWND(hwnd), ctypes.byref(owner))
        return self.pid is not None and owner.value == self.pid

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


def status_of(base, copy):
    """Hostler's /status, once it is sure to be that copy's: its log says which home it runs from."""
    status = get(base + "/status", 5)
    if not copies.same(status.get("log") or "", copies.LOGS[copy]):
        sys.exit(f"{base} is another copy of the game (log {status.get('log')}), not the {copy} one: nothing sent to it. "
                 "Close that one, or choose another --port")
    return status


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--main", action="store_true", help="the player's own copy, not the test one")
    ap.add_argument("--port", type=int, help="default 47250 for the test copy, 47251 for the main one")
    ap.add_argument("--no-sync", action="store_true", help="leave Preferences.json alone")
    ap.add_argument("--load", metavar="RAILROAD")
    ap.add_argument("--save", metavar="SLUG")
    ap.add_argument("--timeout", type=float, default=240)
    ap.add_argument("--let-focus", action="store_true", help="let the game keep focus when it opens")
    args = ap.parse_args()

    copy = copies.MAIN if args.main else copies.TEST
    port = args.port or PORTS[copy]
    base = f"http://127.0.0.1:{port}"
    keeper = None
    if copies.pid_of(copy):
        try:
            print("Already running:", status_of(base, copy)["session"])
        except OSError:
            sys.exit(f"The {copy} copy is running without Hostler answering on port {port}; close it first (nothing changed)")
    else:
        try:
            status_of(base, copy)      # exits if the other copy holds the port
        except OSError:
            pass
        if copy == copies.TEST and not os.path.exists(os.path.join(copies.TEST_HOME, "Preferences.json")):
            copies.setup()
        if copy == copies.TEST:
            copies.no_usage_data()
        if not args.no_sync:
            copies.sync_prefs(copies.HOMES[copy])
        keeper = None if args.let_focus else FocusKeeper()
        if keeper:
            keeper.start()
        pid = None
        if copy == copies.TEST:
            pid = start_test(port)
        else:
            start_main(f"-hostler={port}")
        start = time.time()
        while True:
            pid = pid or copies.pid_of(copy)
            if keeper:
                keeper.pid = pid
            try:
                status = status_of(base, copy)
                if status["session"]["state"] == "menu" or status["inGame"]:
                    break
            except OSError:
                pass
            if time.time() - start > args.timeout:
                sys.exit(f"No answer from Hostler after {args.timeout:.0f} s: a boot dialog? Run tools/wincap.ps1 to look")
            time.sleep(1)
        print(f"Hostler up after {time.time() - start:.0f} s: {copy} copy, pid {pid}, {base}")

    if args.load:
        if copy == copies.TEST:
            copies.copy_save(args.load)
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
