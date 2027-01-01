"""Start the player's own (main) copy of Railroader, whether or not the test copy is running.

    python tools/play.py               start it
    python tools/play.py --shortcut    put a "Railroader" shortcut to this on the desktop

Steam counts the test copy as Railroader, so its Play button is blocked while that one runs. This starts the game through
Steam when Steam would allow it, and straight from the exe when the test copy is open. Hostler stays off either way.
"""
import argparse
import ctypes
import os
import subprocess
import sys

import copies
import launch


def shortcut():
    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    script = ("$s = New-Object -ComObject WScript.Shell; "
              "$at = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Railroader.lnk'; "
              "if (Test-Path $at) { Write-Output \"Already there, not touched: $at\"; exit 1 }; "
              "$l = $s.CreateShortcut($at); $l.TargetPath = $env:RR_PY; $l.Arguments = '\"' + $env:RR_PLAY + '\"'; "
              "$l.WorkingDirectory = Split-Path $env:RR_PLAY; $l.IconLocation = $env:RR_EXE + ',0'; $l.Save(); "
              "Write-Output \"Made $at\"")
    env = dict(os.environ, RR_PY=pythonw, RR_PLAY=os.path.abspath(__file__), RR_EXE=launch.game_exe())
    return subprocess.run(["powershell", "-NoProfile", "-Command", script], env=env).returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shortcut", action="store_true")
    if ap.parse_args().shortcut:
        return shortcut()
    if copies.pid_of(copies.MAIN):
        sys.exit("Your copy of Railroader is already running")
    print("Starting Railroader " + launch.start_main())


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (SystemExit, Exception) as e:
        why = e.code if isinstance(e, SystemExit) else f"{type(e).__name__}: {e}"
        if sys.stderr is None and why not in (None, 0):      # pythonw, from the shortcut: nowhere to print
            ctypes.windll.user32.MessageBoxW(None, str(why), "Railroader", 0x30)
        raise
