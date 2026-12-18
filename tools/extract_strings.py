"""Extract all BF+ localization strings (handler-modified FsLocalization assets)."""
from __future__ import annotations

import argparse
import json
import struct
import sys
from collections import OrderedDict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fbmod_lib import parse_fbmod, read_resource

LOC_NAME = "localization/wslocalization_english"


def parse_modified_loc(data: bytes) -> list[tuple[int, str]]:
    end = data.find(b"\x00")
    if end < 0:
        raise ValueError("no type-name terminator")
    type_name = data[:end].decode("utf-8", "replace")
    if not type_name.startswith("FsLocalizationPlugin.ModifiedFsLocalizationAsset"):
        raise ValueError(f"unexpected type name: {type_name!r}")
    pos = end + 1
    magic, = struct.unpack_from("<I", data, pos)
    pos += 4
    if magic == 0xABCD0001:
        count, = struct.unpack_from("<i", data, pos)
        pos += 4
    else:
        count = struct.unpack("<i", struct.pack("<I", magic))[0]
    entries = []
    for _ in range(count):
        hash_, = struct.unpack_from("<I", data, pos)
        pos += 4
        chars = []
        while True:
            cu, = struct.unpack_from("<H", data, pos)
            pos += 2
            if cu == 0:
                break
            chars.append(cu)
        raw = struct.pack("<" + "H" * len(chars), *chars) if chars else b""
        entries.append((hash_, raw.decode("utf-16le", "surrogatepass")))
    if pos != len(data):
        # Some assets may carry trailing bytes; report for follow-up.
        return entries, pos
    return entries, pos


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mod_dir", help="directory with fbmod files")
    ap.add_argument("collection_json", help="decoded fbcollection JSON (from fbcollection_info.py)")
    ap.add_argument("out_json")
    args = ap.parse_args()

    mod_dir = Path(args.mod_dir)
    coll = json.loads(Path(args.collection_json).read_text(encoding="utf-8"))
    order = coll["mods"]

    merged: "OrderedDict[int, dict]" = OrderedDict()
    stats = []
    for mod_file in order:
        p = mod_dir / mod_file
        if not p.exists():
            stats.append((mod_file, "MISSING", 0))
            continue
        mod = parse_fbmod(p)
        locs = [r for r in mod["resources"] if r.get("name") == LOC_NAME]
        entries = 0
        for res in locs:
            data = read_resource(mod, res)
            try:
                parsed, consumed = parse_modified_loc(data)
            except Exception as e:  # noqa: BLE001
                stats.append((mod_file, f"PARSE ERROR: {e}", 0))
                continue
            if consumed != len(data):
                stats.append((mod_file, f"trailing {len(data) - consumed} bytes", len(parsed)))
            for h, s in parsed:
                merged[h] = {"hash": h, "source": mod_file, "en": s}
                entries += 1
        stats.append((mod_file, f"{len(locs)} loc resource(s)", entries))

    out = []
    ordered_hashes = sorted(merged.keys(), key=lambda h: (merged[h]["source"], h))
    for h in ordered_hashes:
        out.append(merged[h])
    Path(args.out_json).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    total = sum(s[2] for s in stats)
    print(f"mods={len(order)} parsed_entries={total} unique_hashes={len(out)}")
    for mod_file, msg, n in stats:
        if msg not in ("0 loc resource(s)", "1 loc resource(s)"):
            print(f"  {mod_file}: {msg} ({n})")
    # quick stats
    empty = sum(1 for e in merged.values() if not e["en"])
    print(f"empty_strings={empty} chars={sum(len(e['en']) for e in merged.values())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
