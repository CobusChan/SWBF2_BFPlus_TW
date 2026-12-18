import json
import struct
import sys
from pathlib import Path


def main():
    p = Path(sys.argv[1])
    data = p.read_bytes()
    print("len", len(data), "magic", data[:4])
    print("u32[0:8]", struct.unpack_from("<8I", data, 0))
    start = data.find(b"{")
    # try progressively trimming from the end to find valid JSON
    dec = json.JSONDecoder()
    text = data[start:].decode("utf-8", "replace")
    obj, end = dec.raw_decode(text)
    print("json start", start, "json bytes", len(text[:end].encode("utf-8")), "tail", len(data) - start - len(text[:end].encode("utf-8")))
    print("keys", list(obj.keys()))
    for k, v in obj.items():
        if isinstance(v, (str, int, float, bool)):
            print(" ", k, "=", repr(v)[:120])
        elif isinstance(v, dict):
            print(" ", k, "dict keys", list(v.keys())[:20])
        elif isinstance(v, list):
            print(" ", k, "list len", len(v))
    mods = obj.get("mods")
    if isinstance(mods, list):
        vers = obj.get("modVersions") or []
        for i, m in enumerate(mods):
            print(f"   {i:2}: {m}  ver={vers[i] if i < len(vers) else ''}")
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
