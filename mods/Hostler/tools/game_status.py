"""Is Railroader running, and which map is loaded? Works on any session, with or without -hostler: it reads only the
process list and the game's own Player.log.

    python game_status.py                              one line: closed | no map loaded yet | <map id>
    python game_status.py --wait closed                returns when the game closes (to install a DLL or a Bundle)
    python game_status.py --wait free --map MAP_ID     returns when that map isn't loaded: game closed, or on another map
                                                       (to write its Map.json or terrain)
    python game_status.py --watch                      a line at each change, until stopped

--wait returns 0 when it is so and 2 after --timeout seconds (0, the default: no limit).

The log names a map when it loads, but says nothing when the player goes back to the main menu. So a map counts as loaded
until another one loads or the game closes. --wait closed and free both want it to hold for two checks running, and an
unreadable state (the log still the last session's, just after launch) is never taken for free.
"""
import argparse
import os
import re
import subprocess
import sys
import time

LOG = os.path.join(os.path.expanduser("~"), "AppData", "LocalLow", "Giraffe Lab LLC", "Railroader", "Player.log")
MAP = re.compile(r"\] (?:ActiveMapDefinition: ([^,\s]+),|Loading map from snapshot: (\S+))")
CLOSED, NO_MAP, UNKNOWN = "closed", "no map loaded yet", "running, map unknown"


def running():
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Railroader.exe"], capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        raise SystemExit("tasklist failed: " + r.stderr.strip())
    return "railroader.exe" in r.stdout.lower()


def map_in_log(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return UNKNOWN
    if "Input System module state changed to: Shutdown" in text:    # the last session's log, or closing now
        return UNKNOWN
    found = None
    for m in MAP.finditer(text):
        found = m.group(1) or m.group(2)
    return found or NO_MAP


def state(log):
    if running():
        return map_in_log(log)
    time.sleep(1)    # look twice: once, tasklist missed a game that was still shutting down (2026-12-30)
    return map_in_log(log) if running() else CLOSED


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--wait", choices=["closed", "free"])
    ap.add_argument("--map", help="map id for --wait free, e.g. dibujaron/uintah-and-western")
    ap.add_argument("--watch", action="store_true")
    ap.add_argument("--every", type=float, default=5.0, help="seconds between checks")
    ap.add_argument("--timeout", type=float, default=0.0)
    ap.add_argument("--log", default=LOG)
    a = ap.parse_args()
    if a.wait == "free" and not a.map:
        ap.error("--wait free needs --map")
    if a.watch:
        last = None
        while True:
            now = state(a.log)
            if now != last:
                print(time.strftime("%H:%M:%S"), now, flush=True)
                last = now
            time.sleep(a.every)
    if not a.wait:
        print(state(a.log))
        return 0
    start, held = time.time(), 0
    while True:
        now = state(a.log)
        ok = now == CLOSED or (a.wait == "free" and now not in (UNKNOWN, NO_MAP, a.map))
        held = held + 1 if ok else 0
        if held >= 2:
            print(now)
            return 0
        if a.timeout and time.time() - start > a.timeout:
            print("timed out:", now)
            return 2
        time.sleep(min(a.every, 1.0) if ok else a.every)


if __name__ == "__main__":
    sys.exit(main())
