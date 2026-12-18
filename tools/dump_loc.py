import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fbmod_lib import parse_fbmod, read_raw_resource, read_resource


def main():
    fbmod_path = Path(sys.argv[1])
    target = sys.argv[2] if len(sys.argv) > 2 else "localization/wslocalization_english"
    mod = parse_fbmod(fbmod_path)
    res_list = [r for r in mod["resources"] if r["name"] == target]
    for res in res_list:
        print("res:", {k: v for k, v in res.items() if k != "added_bundles"})
        raw = read_raw_resource(mod, res)
        print("raw len", len(raw), "head", raw[:24].hex(" "))
        data = read_resource(mod, res)
        print("decompressed len", len(data))
        print("head:", data[:64].hex(" "))
        print("ascii:", "".join(chr(b) if 32 <= b < 127 else "." for b in data[:200]))
        Path(sys.argv[3]).write_bytes(data) if len(sys.argv) > 3 else None


if __name__ == "__main__":
    main()
