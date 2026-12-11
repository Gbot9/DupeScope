"""Safe deletion: Recycle Bin by default, permanent only on explicit request."""
from __future__ import annotations

import ctypes
import os
from ctypes import wintypes as wt

FO_DELETE = 0x0003
FOF_SILENT = 0x0004
FOF_NOCONFIRMATION = 0x0010
FOF_ALLOWUNDO = 0x0040
FOF_NOERRORUI = 0x0400
FOF_WANTNUKEWARNING = 0x4000


class SHFILEOPSTRUCTW(ctypes.Structure):
    _fields_ = [
        ("hwnd", wt.HWND),
        ("wFunc", wt.UINT),
        ("pFrom", wt.LPCWSTR),
        ("pTo", wt.LPCWSTR),
        ("fFlags", wt.WORD),
        ("fAnyOperationsAborted", wt.BOOL),
        ("hNameMappings", ctypes.c_void_p),
        ("lpszProgressTitle", wt.LPCWSTR),
    ]


def _long(p: str) -> str:
    if os.name != "nt":
        return p
    ap = os.path.abspath(p)
    if ap.startswith("\\\\?\\"):
        return ap
    return "\\\\?\\" + ap if len(ap) >= 240 else ap


def _shfileop(paths: list[str], flags: int) -> tuple[list[str], list[tuple[str, str]]]:
    """Returns (deleted, errors). pFrom must be a double-NUL-terminated list."""
    if not paths:
        return [], []
    opts = SHFILEOPSTRUCTW()
    opts.hwnd = None
    opts.wFunc = FO_DELETE
    opts.pFrom = "\0".join(_long(p) for p in paths) + "\0\0"
    opts.pTo = None
    opts.fFlags = flags
    rc = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(opts))
    if rc != 0:
        return [], [(p, f"SHFileOperation error {rc}") for p in paths]
    if opts.fAnyOperationsAborted:
        return [], [(p, "aborted by user or locked") for p in paths]
    # verify - Explorer lies about locked files more often than anyone expects
    deleted, errors = [], []
    for p in paths:
        if os.path.exists(_long(p)):
            errors.append((p, "still present (locked or permission denied)"))
        else:
            deleted.append(p)
    return deleted, errors


def recycle(paths: list[str]) -> tuple[list[str], list[tuple[str, str]]]:
    """Move to Recycle Bin (undoable). Batches of 64 keep the shell happy."""
    deleted: list[str] = []
    errors: list[tuple[str, str]] = []
    flags = FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI
    for i in range(0, len(paths), 64):
        d, e = _shfileop(paths[i:i + 64], flags)
        deleted += d
        errors += e
    return deleted, errors


def permanent(paths: list[str]) -> tuple[list[str], list[tuple[str, str]]]:
    deleted, errors = [], []
    for p in paths:
        try:
            os.remove(_long(p))
            deleted.append(p)
        except OSError as e:
            errors.append((p, str(e)))
    return deleted, errors
