"""Scan Kyber's VanillaBundleAggregation.kb for resources of interest.

Layout reverse-engineered from Module/Source/ModLoader/BundleMerger.cpp.
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from pathlib import Path


class BR:
    def __init__(self, data: bytes):
        self.d = data
        self.p = 0

    def u32(self):
        v = struct.unpack_from(">I", self.d, self.p)[0]
        self.p += 4
        return v

    def u64(self):
        v = struct.unpack_from(">Q", self.d, self.p)[0]
        self.p += 8
        return v

    def cstr(self):
        e = self.d.index(0, self.p)
        s = self.d[self.p:e].decode("utf-8", "replace")
        self.p = e + 1
        return s

    def bytes(self, n):
        b = self.d[self.p:self.p + n]
        self.p += n
        return b


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("kb")
    ap.add_argument("--pattern", default=r"uitext|uitextdatabase|localization|/fonts/|histogram")
    ap.add_argument("--out")
    ap.add_argument("--limit", type=int, default=100000)
    args = ap.parse_args()

    data = Path(args.kb).read_bytes()
    r = BR(data)
    magic = r.u32()
    print("magic", hex(magic), "size", len(data))
    n = r.u32()
    catalogs = [r.cstr() for _ in range(n)]
    print("catalogs", len(catalogs), catalogs[:8])

    nb = r.u32()
    bundle_hashes = {}
    for _ in range(nb):
        h = r.u32(); ec = r.u32(); rc = r.u32(); cc = r.u32()
        fc = r.u32()
        files = [(r.u64(), r.u64(), r.u64()) for _ in range(fc)]
        bundle_hashes[h] = {"ebx": ec, "res": rc, "chunk": cc, "files": files}
    print("bundles", nb)

    pat = re.compile(args.pattern, re.I)
    results = {"ebx": [], "res": [], "chunk": []}

    ne = r.u32()
    for _ in range(ne):
        name = r.cstr()
        osize = r.u64(); fref = r.u64(); foff = r.u64(); fsize = r.u64()
        bc = r.u32()
        pairs = [(r.u32(), r.u32()) for _ in range(bc)]
        if pat.search(name):
            results["ebx"].append({"name": name, "size": osize, "file": fref, "offset": foff, "fsize": fsize,
                                   "bundles": [hex(h) for h, _ in pairs]})
    print("ebx", ne)

    nr = r.u32()
    for _ in range(nr):
        name = r.cstr()
        osize = r.u64(); rtype = r.u64(); meta = r.bytes(16); rid = r.u64()
        fref = r.u64(); foff = r.u64(); fsize = r.u64()
        bc = r.u32()
        pairs = [(r.u32(), r.u32()) for _ in range(bc)]
        if pat.search(name):
            results["res"].append({"name": name, "size": osize, "resType": rtype, "resRid": rid, "file": fref,
                                   "offset": foff, "fsize": fsize, "bundles": [hex(h) for h, _ in pairs]})
    print("res", nr)

    nc = r.u32()
    print("chunk count", nc, "at", r.p)
    for ci in range(nc):
        try:
            start = r.p
            name = r.cstr()
            fref = r.u64(); foff = r.u64(); fsize = r.u64()
            loff = r.u64(); lsize = r.u64(); osize = r.u64()
            h32 = r.u32()
            firstMip = r.u64()
            bc = r.u32()
            pairs = [(r.u32(), r.u32()) for _ in range(bc)]
        except Exception as e:  # noqa: BLE001
            print(f"chunk parse failed at index {ci}/{nc}, pos {r.p} ({r.p:#x}) start {start:#x}: {e}")
            break
        if pat.search(name):
            results["chunk"].append({"name": name, "size": osize, "file": fref, "offset": foff, "fsize": fsize,
                                     "logicalOffset": loff, "logicalSize": lsize, "h32": h32, "firstMip": firstMip,
                                     "bundles": [hex(h) for h, _ in pairs]})
    print("chunk end pos", r.p, "of", len(data), "remaining", len(data) - r.p)

    for kind in ("ebx", "res", "chunk"):
        print(f"--- {kind} matches: {len(results[kind])}")
        for item in results[kind][: args.limit]:
            print(f"  {item['name']}  size={item['size']} file={item['file']} off={item['offset']} fsize={item['fsize']} bundles={item['bundles'][:3]}")
    if args.out:
        Path(args.out).write_text(json.dumps(results, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
