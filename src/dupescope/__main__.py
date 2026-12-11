"""Argument routing: GUI by default, CLI when --cli is present."""
from __future__ import annotations

import os
import sys

from . import APP_NAME, TAGLINE, __version__


def _hide_console() -> None:
    """Console-subsystem exe (so CLI callers get real exit codes); GUI hides the window."""
    if os.name != "nt":
        return
    try:
        import ctypes
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 0)
    except Exception:
        pass

HELP = f"""{APP_NAME} {__version__} - {TAGLINE}

Usage:
  dupescope.exe                        open the GUI
  dupescope.exe "D:\\Photos"            open the GUI pre-filled with a folder
  dupescope.exe --path "D:\\Photos" --autoscan     GUI, scan immediately
  dupescope.exe --demo                 GUI in demo mode (screenshots, no disk I/O)
  dupescope.exe --cli scan PATH [options]          headless scan

CLI options (after --cli scan PATH):
  --min-size 4MB        ignore smaller files (default 4KB)
  --ext .jpg,.png       restrict to extensions
  --hidden              include hidden/system files
  --json FILE           write machine-readable report
  --csv FILE            write one row per duplicate path
  --keep keep-newest    strategy: {', '.join(('keep-oldest', 'keep-newest', 'keep-shortest', 'keep-longest', 'keep-first'))}
  --apply               delete the planned losers (Recycle Bin)
  --permanent           with --apply, delete without the Recycle Bin
  --yes                 no confirmation prompt

Exit codes: 0 ok, 1 error, 2 usage.
"""


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)

    if "--version" in args or "-V" in args:
        print(f"{APP_NAME} {__version__}")
        return 0
    if "--help" in args or "-h" in args:
        print(HELP)
        return 0

    if "--cli" in args:
        args.remove("--cli")
        from .cli import main as cli_main
        if not args:
            print(HELP)
            return 2
        return cli_main(args)

    path = None
    autoscan = False
    demo = False
    rest = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--demo":
            demo = True
        elif a == "--autoscan":
            autoscan = True
        elif a.startswith("--path="):
            path = a.split("=", 1)[1]
        elif a == "--path" and i + 1 < len(args):
            path = args[i + 1]
            i += 1
        else:
            rest.append(a)
        i += 1
    if path is None and rest:
        path = rest[0]

    _hide_console()
    from .gui import run
    return run(initial_path=path, autoscan=autoscan, demo=demo)


if __name__ == "__main__":
    sys.exit(main())
