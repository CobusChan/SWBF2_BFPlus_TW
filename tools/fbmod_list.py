"""Parse Frosty .fbmod (FROSTY v1-v5) headers and list resources.

Format reference: Kyber Module/ThirdParty/FBRuntimeTweaker/.../frosty_mod.c,
frosty_resource.c, parse_common.c (GPLv3, Armchair Developers).
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

FROSTY_MAGIC = 0x01005954534F5246
TYPE_NAMES = {1: "Embedded", 2: "Ebx", 3: "Res", 4: "Chunk", 5: "Bundle"}


class Reader:
    def __init__(self, data: bytes, pos: int = 0):
        self.data = data
        self.pos = pos

    def read(self, n: int) -> bytes:
        if self.pos + n > len(self.data):
            raise EOFError(f"read {n} bytes at {self.pos:#x} past end {len(self.data):#x}")
        b = self.data[self.pos:self.pos + n]
        self.pos += n
        return b

    def u8(self) -> int:
        return self.read(1)[0]

    def i32(self) -> int:
        return struct.unpack("<i", self.read(4))[0]

    def u32(self) -> int:
        return struct.unpack("<I", self.read(4))[0]

    def u64(self) -> int:
        return struct.unpack("<Q", self.read(8))[0]

    def i64(self) -> int:
        return struct.unpack("<q", self.read(8))[0]

    def cstr(self) -> str:
        end = self.data.find(b"\x00", self.pos)
        if end < 0:
            raise EOFError(f"unterminated string at {self.pos:#x}")
        s = self.data[self.pos:end]
        self.pos = end + 1
        return s.decode("utf-8", "replace")

    def sized_str(self) -> str:
        n = self.u8()
        return self.read(n).decode("utf-8", "replace")


def parse_fbmod(path: Path) -> dict:
    data = path.read_bytes()
    r = Reader(data)
    magic = r.u64()
    if magic != FROSTY_MAGIC:
        raise ValueError(f"{path.name}: bad magic {magic:#x}")
    version = r.u32()
    if not 1 <= version <= 5:
        raise ValueError(f"{path.name}: unsupported version {version}")
    data_offset = r.i64()
    data_count = r.i32()
    profile = r.sized_str()
    game_version = r.i32()

    def cstr():
        return r.cstr()

    details = {
        "title": cstr(),
        "author": cstr(),
        "category": cstr(),
        "version": cstr(),
        "description": cstr(),
    }
    if version >= 5:
        details["link"] = cstr()

    count = r.i32()
    resources = []
    for _ in range(count):
        raw_type = r.u8()
        rtype = raw_type + 1
        resource_index = r.i32()
        name = None
        if (version <= 3 and resource_index != -1) or version > 3:
            name = cstr()
        sha1 = None
        size = None
        flags = None
        handler_hash = None
        user_data = None
        if resource_index != -1:
            sha1 = r.read(20).hex()
            size = r.i64()
            flags = r.u8()
            handler_hash = r.i32()
            if version >= 3:
                user_data = cstr()
        added_bundles = []
        if version <= 3 and resource_index != -1:
            n1 = r.i32()
            for _ in range(n1):
                r.i32()
            n2 = r.i32()
            added_bundles = [r.u32() for _ in range(n2)]
        elif version > 3:
            n = r.i32()
            added_bundles = [r.u32() for _ in range(n)]

        extra = {}
        if rtype == 5:  # Bundle
            name = cstr()
            extra["bundle_count"] = r.i32()
        elif rtype == 3:  # Res
            res_type = r.u32()
            res_rid = r.u64()
            meta_size = r.i32()
            meta = r.read(meta_size).hex()
            extra.update(res_type=res_type, res_rid=res_rid, meta=meta)
        elif rtype == 4:  # Chunk
            extra.update(
                range_start=r.u32(),
                range_end=r.u32(),
                logical_offset=r.u32(),
                logical_size=r.u32(),
                h32=r.i32(),
                first_mip=r.i32(),
            )

        resources.append(
            {
                "type": TYPE_NAMES.get(rtype, str(rtype)),
                "type_id": rtype,
                "resource_index": resource_index,
                "name": name,
                "size": size,
                "flags": flags,
                "handler_hash": handler_hash,
                "user_data": user_data,
                "added_bundles": added_bundles,
                **extra,
            }
        )

    meta_end = r.pos
    return {
        "path": str(path),
        "file_size": len(data),
        "magic": hex(magic),
        "version": version,
        "data_offset": data_offset,
        "data_count": data_count,
        "profile": profile,
        "game_version": game_version,
        "details": details,
        "meta_end": meta_end,
        "resources": resources,
        "data": data,
    }


def keyword_filter(resources, keywords):
    kws = [k.lower() for k in keywords]
    out = []
    for res in resources:
        text = " ".join(
            str(x) for x in (res.get("name"), res.get("user_data"), res.get("type")) if x
        ).lower()
        if any(k in text for k in kws):
            out.append(res)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mods", nargs="+", help="paths to .fbmod files or directories")
    ap.add_argument("--json", action="store_true", help="output JSON")
    ap.add_argument("--grep", nargs="*", default=None, help="filter resource name/userData/type")
    args = ap.parse_args()

    paths = []
    for m in args.mods:
        p = Path(m)
        if p.is_dir():
            paths.extend(sorted(p.glob("*.fbmod")))
        else:
            paths.append(p)

    for p in paths:
        try:
            mod = parse_fbmod(p)
        except Exception as e:  # noqa: BLE001
            print(f"!! {p.name}: {e}", file=sys.stderr)
            continue
        res = mod["resources"]
        if args.grep is not None:
            res = keyword_filter(res, args.grep)
        if args.json:
            slim = {k: v for k, v in mod.items() if k != "data"}
            slim["resources"] = res
            print(json.dumps(slim, ensure_ascii=False))
        else:
            d = mod["details"]
            print(f"== {p.name} v{mod['version']} | {d['title']} {d['version']} | gameVer={mod['game_version']} | "
                  f"dataOff={mod['data_offset']} dataCnt={mod['data_count']} metaEnd={mod['meta_end']} | "
                  f"resources={len(mod['resources'])}")
            for r in res:
                bits = [r["type"], f"idx={r['resource_index']}", f"name={r['name']}"]
                if r.get("size") is not None:
                    bits.append(f"size={r['size']}")
                if r.get("handler_hash"):
                    bits.append(f"handler={r['handler_hash']:#x}")
                if r.get("added_bundles"):
                    bits.append(f"bundles={len(r['added_bundles'])}")
                if r["type"] == "Res":
                    bits.append(f"resType={r['res_type']:#x} rid={r['res_rid']:#x}")
                if r["type"] == "Chunk":
                    bits.append(f"range={r['range_start']:#x}-{r['range_end']:#x}")
                print("   " + " ".join(bits))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
