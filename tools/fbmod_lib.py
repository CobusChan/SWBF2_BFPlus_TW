"""Frosty .fbmod reader/writer helpers (FROSTY v1-v5).

Format reference: Kyber Module/ThirdParty/FBRuntimeTweaker (GPLv3, Armchair Developers).
"""
from __future__ import annotations

import struct
from pathlib import Path

import zstandard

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

    details = {
        "title": r.cstr(),
        "author": r.cstr(),
        "category": r.cstr(),
        "version": r.cstr(),
        "description": r.cstr(),
    }
    if version >= 5:
        details["link"] = r.cstr()

    count = r.i32()
    resources = []
    for _ in range(count):
        rtype = r.u8() + 1
        resource_index = r.i32()
        name = None
        if (version <= 3 and resource_index != -1) or version > 3:
            name = r.cstr()
        sha1 = size = flags = handler_hash = user_data = None
        if resource_index != -1:
            sha1 = r.read(20).hex()
            size = r.i64()
            flags = r.u8()
            handler_hash = r.i32()
            if version >= 3:
                user_data = r.cstr()
        added_bundles = []
        if version <= 3 and resource_index != -1:
            for _ in range(r.i32()):
                r.i32()
            added_bundles = [r.u32() for _ in range(r.i32())]
        elif version > 3:
            added_bundles = [r.u32() for _ in range(r.i32())]

        extra = {}
        if rtype == 5:
            name = r.cstr()
            extra["bundle_name"] = name
            extra["bundle_count"] = r.i32()
        elif rtype == 3:
            extra["res_type"] = r.u32()
            extra["res_rid"] = r.u64()
            meta_size = r.i32()
            extra["meta"] = r.read(meta_size)
        elif rtype == 4:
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
                "type": TYPE_NAMES[rtype],
                "type_id": rtype,
                "resource_index": resource_index,
                "name": name,
                "sha1": sha1,
                "size": size,
                "flags": flags,
                "handler_hash": handler_hash,
                "user_data": user_data,
                "added_bundles": added_bundles,
                **extra,
            }
        )
    data_table_offset = data_offset
    return {
        "path": str(path),
        "version": version,
        "data_offset": data_offset,
        "data_count": data_count,
        "profile": profile,
        "game_version": game_version,
        "details": details,
        "resources": resources,
        "raw": data,
    }


def read_raw_resource(mod: dict, res: dict) -> bytes:
    """Return the raw (possibly chunk-compressed) data blob for a resource."""
    if res["resource_index"] < 0:
        raise ValueError("resource has no embedded data")
    data = mod["raw"]
    table_pos = mod["data_offset"] + res["resource_index"] * 16
    data_off, data_size = struct.unpack_from("<qq", data, table_pos)
    blob_start = mod["data_offset"] + mod["data_count"] * 16 + data_off
    return data[blob_start:blob_start + data_size]


def decompress_chunks(blob: bytes) -> bytes:
    """Reverse of RT_FrostyDecompressEbx (zstd chunk stream)."""
    out = bytearray()
    pos = 0
    dctx = zstandard.ZstdDecompressor()
    while pos < len(blob):
        buffer_size, code, compress_size = struct.unpack_from(">IHH", blob, pos)
        pos += 8
        chunk = blob[pos:pos + compress_size]
        pos += compress_size
        if compress_size == 0:
            raise ValueError("zero compress size")
        out += dctx.decompress(chunk, max_output_size=buffer_size)
    return bytes(out)


def read_resource(mod: dict, res: dict) -> bytes:
    blob = read_raw_resource(mod, res)
    if res["type"] in ("Ebx", "Res", "Chunk") and res.get("handler_hash", 0) == 0:
        return decompress_chunks(blob)
    return blob


if __name__ == "__main__":
    import sys

    for p in sys.argv[1:]:
        mod = parse_fbmod(Path(p))
        print(mod["details"]["title"], len(mod["resources"]))
