"""Is Railroader running, and which map is loaded? For the test copy and the player's own (main) one; see copies.py. Works on
any session, with or without -hostler: it reads only the process list and each copy's own Player.log.

    python game_status.py                              a line per copy: closed | no map loaded yet | <map id>
    python game_status.py --wait closed                returns when the test copy closes (to install a DLL or a Bundle there)
    python game_status.py --wait free --map MAP_ID     returns when that map isn't loaded: game closed, or on another map
                                                       (to write its Map.json or terrain)
    python game_status.py --watch                      a line at each change, until stopped
    --copy main|test|any                               which copy to wait for. Default: test, and for --wait free also main
                                                       while its U&W folder is still a link to the repository

--wait returns 0 when it is so and 2 after --timeout seconds (0, the default: no limit).

The log names a map when it loads, but says nothing when the player goes back to the main menu. So a map counts as loaded
until another one loads or the game closes. --wait closed and free both want it to hold for two checks running, and an
unreadable state (the log still the last session's, just after launch) is never taken for free.
"""
import argparse
import os
import re
import sys
import time

import copies

MAP = re.compile(r"\] (?:ActiveMapDefinition: ([^,\s]+),|Loading map from snapshot: (\S+))")
CLOSED, NO_MAP, UNKNOWN = "closed", "no map loaded yet", "running, map unknown"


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


def state(copy):
    if not copies.pid_of(copy):
        time.sleep(1)    # look twice: once, tasklist missed a game that was still shutting down (2026-12-30)
        if not copies.pid_of(copy):
            return CLOSED
    return map_in_log(copies.LOGS[copy])


def watched(copy, wait):
    if copy == "any":
        return list(copies.HOMES)
    if copy:
        return [copy]
    main_pack = os.path.join(copies.MAIN_HOME, "ModDev", "UintahAndWestern")
    return [copies.TEST] + ([copies.MAIN] if wait == "free" and copies.is_link(main_pack) else [])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--wait", choices=["closed", "free"])
    ap.add_argument("--map", help="map id for --wait free, e.g. dibujaron/uintah-and-western")
    ap.add_argument("--watch", action="store_true")
    ap.add_argument("--copy", choices=["main", "test", "any"])
    ap.add_argument("--every", type=float, default=5.0, help="seconds between checks")
    ap.add_argument("--timeout", type=float, default=0.0)
    a = ap.parse_args()
    if a.wait == "free" and not a.map:
        ap.error("--wait free needs --map")

    def states(which):
        return {c: state(c) for c in which}

    def text(now):
        return "\n".join(f"{c}: {v}" for c, v in now.items())
    if a.watch:
        last = None
        while True:
            now = states(watched(a.copy or "any", None))
            if now != last:
                print(time.strftime("%H:%M:%S"), ", ".join(f"{c}: {v}" for c, v in now.items()), flush=True)
                last = now
            time.sleep(a.every)
    if not a.wait:
        print(text(states(watched(a.copy or "any", None))))
        return 0
    which = watched(a.copy, a.wait)
    start, held = time.time(), 0
    while True:
        now = states(which)
        ok = all(v == CLOSED or (a.wait == "free" and v not in (UNKNOWN, NO_MAP, a.map)) for v in now.values())
        held = held + 1 if ok else 0
        if held >= 2:
            print(text(now))
            return 0
        if a.timeout and time.time() - start > a.timeout:
            print("timed out: " + text(now))
            return 2
        time.sleep(min(a.every, 1.0) if ok else a.every)


if __name__ == "__main__":
    sys.exit(main())
