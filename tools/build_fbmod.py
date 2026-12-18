"""Build a Frosty v5 .fbmod containing a Kyber/Frosty FsLocalization translation asset.

Output resource matches what BF+ mods ship for `localization/wslocalization_english`
(handler hash -556797164, FsLocalizationPlugin modified asset).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path

FROSTY_MAGIC = 0x01005954534F5246
LOC_NAME = "localization/wslocalization_english"
LOC_HANDLER = -556797164  # 0xDECFF314 as signed int32
PROFILE = "starwarsbattlefrontii"
GAME_VERSION = 489592
LOC_TYPE_NAME = (
    b"FsLocalizationPlugin.ModifiedFsLocalizationAsset, FsLocalizationPlugin, "
    b"Version=1.0.0.0, Culture=neutral, PublicKeyToken=null"
)


def encode_loc_asset(strings: dict[int, str]) -> bytes:
    out = bytearray()
    out += LOC_TYPE_NAME + b"\x00"
    out += struct.pack("<I", 0xABCD0001)
    out += struct.pack("<i", len(strings))
    for h in sorted(strings):
        out += struct.pack("<I", h & 0xFFFFFFFF)
        out += strings[h].encode("utf-16le", "surrogatepass") + b"\x00\x00"
    return bytes(out)


def _cstr(s: str) -> bytes:
    return s.encode("utf-8") + b"\x00"


def _sized_str(s: str) -> bytes:
    b = s.encode("utf-8")
    if len(b) > 255:
        raise ValueError("sized string too long")
    return bytes([len(b)]) + b


def build_fbmod(
    strings: dict[int, str],
    out_path: Path,
    *,
    title: str,
    author: str,
    version: str,
    description: str,
    category: str = "User Interface",
    link: str = "",
    loc_name: str = LOC_NAME,
) -> None:
    data = encode_loc_asset(strings)

    header = bytearray()
    header += struct.pack("<Q", FROSTY_MAGIC)
    header += struct.pack("<I", 5)  # version
    header += struct.pack("<q", 0)  # dataOffset placeholder
    header += struct.pack("<i", 1)  # dataCount
    header += _sized_str(PROFILE)
    header += struct.pack("<i", GAME_VERSION)
    header += _cstr(title) + _cstr(author) + _cstr(category) + _cstr(version) + _cstr(description) + _cstr(link)
    header += struct.pack("<i", 1)  # resource count

    # single Ebx resource
    header += bytes([1])  # type raw = Ebx(2) - 1
    header += struct.pack("<i", 0)  # resourceIndex
    header += _cstr(loc_name)
    header += hashlib.sha1(data).digest()
    header += struct.pack("<q", len(data))
    header += bytes([0])  # flags
    header += struct.pack("<i", LOC_HANDLER)
    header += _cstr("")  # userData
    header += struct.pack("<i", 0)  # addedBundles count

    data_offset = len(header)
    # patch dataOffset
    header[12:20] = struct.pack("<q", data_offset)

    # data table: one entry (offset relative to end of table, size)
    table = struct.pack("<qq", 0, len(data))
    blob = bytes(header) + table + data
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(blob)
    print(f"wrote {out_path} ({len(blob)} bytes) strings={len(strings)} asset={len(data)} bytes")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("translations", help="JSON list [{hash, zh}] or object {hash: text}")
    ap.add_argument("out", help="output .fbmod path")
    ap.add_argument("--title", default="BF+ Traditional Chinese Translation")
    ap.add_argument("--author", default="")
    ap.add_argument("--version", default="0.1.0")
    ap.add_argument("--description", default="Traditional Chinese (zh-TW) translation for Battlefront Plus.")
    ap.add_argument("--category", default="User Interface")
    ap.add_argument("--loc-name", default="localization/wslocalization_english")
    args = ap.parse_args()

    raw = json.loads(Path(args.translations).read_text(encoding="utf-8"))
    strings: dict[int, str] = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            strings[int(k, 0) if isinstance(k, str) else int(k)] = v
    elif isinstance(raw, list):
        for item in raw:
            if "zh" not in item:
                continue
            h = item["hash"]
            h = int(h, 0) if isinstance(h, str) else int(h)
            strings[h] = item["zh"]
    else:
        raise SystemExit("unsupported translation JSON shape")
    build_fbmod(
        strings,
        Path(args.out),
        title=args.title,
        author=args.author,
        version=args.version,
        description=args.description,
        category=args.category,
        loc_name=args.loc_name,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
