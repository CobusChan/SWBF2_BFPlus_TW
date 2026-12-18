"""PoC: make KYBER Launcher (rust_lib.dll from Maxima) launch the game with EAGameLocale=zh_TW.

The launcher sets env EAGameLocale to Locale::EnUs.full_str() -> "en_US".
In the installed rust_lib.dll only one code path references the "en_US" literal
(file offset 0x96be28, VA 0x18096ce28) and it is the env value passed right after
the EAGameLocale key load (insn 0x18007af3a LEA rdx,[EAGameLocale]; 0x18007af41 LEA r9,[en_US]).

We patch those 5 bytes to "zh_TW" after backing up the original DLL.
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from pathlib import Path

DLL = Path(r"F:\KYBER Launcher\KYBER Launcher\rust_lib.dll")
BACKUP_DIR = Path(__file__).resolve().parent.parent / "backup" / "kyber"
BACKUP = BACKUP_DIR / "rust_lib.dll.orig"

PATCH_OFFSET = 0x96BE28
ORIG_BYTES = b"en_US"
NEW_BYTES = b"zh_TW"
AFTER_CONTEXT = b"internal error: entered unreachable code"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def apply() -> int:
    data = DLL.read_bytes()
    if data[PATCH_OFFSET:PATCH_OFFSET + 5] == NEW_BYTES:
        print("already patched at", hex(PATCH_OFFSET))
        return 0
    if data[PATCH_OFFSET:PATCH_OFFSET + 5] != ORIG_BYTES:
        print("unexpected bytes at patch offset:", data[PATCH_OFFSET:PATCH_OFFSET + 5])
        return 2
    if not data[PATCH_OFFSET + 5:PATCH_OFFSET + 5 + len(AFTER_CONTEXT)].startswith(AFTER_CONTEXT):
        print("post-string context does not match; aborting")
        return 2
    occurrences = data.count(ORIG_BYTES)
    if occurrences < 1:
        print("en_US literal not found")
        return 2

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    if not BACKUP.exists():
        shutil.copy2(DLL, BACKUP)
        print("backup created:", BACKUP, "sha256:", sha256(BACKUP))
    else:
        print("backup already exists:", BACKUP, "sha256:", sha256(BACKUP))
        if sha256(BACKUP) != sha256(DLL):
            print("WARNING: current DLL differs from backup; diff is expected only if already patched")
    patched = bytearray(data)
    patched[PATCH_OFFSET:PATCH_OFFSET + 5] = NEW_BYTES
    DLL.write_bytes(patched)
    print("patched", DLL, "at", hex(PATCH_OFFSET), "->", NEW_BYTES)
    print("new sha256:", sha256(DLL))
    return 0


def restore() -> int:
    if not BACKUP.exists():
        print("no backup found at", BACKUP)
        return 1
    shutil.copy2(BACKUP, DLL)
    print("restored", DLL, "sha256:", sha256(DLL))
    return 0


def status() -> int:
    cur = DLL.read_bytes()[PATCH_OFFSET:PATCH_OFFSET + 5]
    print("current:", cur, "backup exists:", BACKUP.exists())
    if BACKUP.exists():
        print("backup sha256:", sha256(BACKUP), "current sha256:", sha256(DLL))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["apply", "restore", "status"])
    args = ap.parse_args()
    return {"apply": apply, "restore": restore, "status": status}[args.action]()


if __name__ == "__main__":
    raise SystemExit(main())
