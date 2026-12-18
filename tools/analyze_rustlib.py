"""Find references to byte strings inside rust_lib.dll (PE) for the locale patch analysis."""
import struct
import sys
from pathlib import Path

import capstone
import pefile

DLL = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"F:\KYBER Launcher\KYBER Launcher\rust_lib.dll")
TARGETS = [b"en_US", b"zh_TW", b"EAGameLocale"]

data = DLL.read_bytes()
pe = pefile.PE(data=data, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
print("image base", hex(base))
for s in pe.sections:
    print("section", s.Name.rstrip(b"\x00").decode(errors="replace"), "va", hex(s.VirtualAddress), "vsize", hex(s.Misc_VirtualSize), "raw", hex(s.PointerToRawData), "rsize", hex(s.SizeOfRawData))

# file offset -> RVA helper
def off_to_rva(off):
    for s in pe.sections:
        if s.PointerToRawData <= off < s.PointerToRawData + s.SizeOfRawData:
            return off - s.PointerToRawData + s.VirtualAddress
    return None

hits = {}
for t in TARGETS:
    pos = 0
    lst = []
    while True:
        i = data.find(t, pos)
        if i < 0:
            break
        rva = off_to_rva(i)
        ctx = data[max(0, i - 40):i + len(t) + 40]
        text = "".join(chr(b) if 32 <= b < 127 else "." for b in ctx)
        lst.append((i, rva, text))
        pos = i + 1
    hits[t] = lst
    print(f"\n== {t!r}: {len(lst)} hits")
    for i, rva, text in lst:
        print(f"  off={i:#x} rva={rva:#x} va={(base + rva) if rva else 0:#x} | {text}")

# Disassemble .text and collect RIP-relative LEA references to the string VAs
text_sec = None
for s in pe.sections:
    if s.Name.rstrip(b"\x00") == b".text":
        text_sec = s
if text_sec is None:
    sys.exit("no .text")
code = text_sec.get_data()
code_rva = text_sec.VirtualAddress
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = True

target_ranges = []
for t, lst in hits.items():
    for i, rva, _ in lst:
        target_ranges.append((base + rva, base + rva + len(t), t, i))

refs = []
for insn in md.disasm(code, base + code_rva):
    for op in insn.operands:
        if op.type == capstone.x86.X86_OP_MEM and op.mem.base == capstone.x86.X86_REG_RIP:
            va = insn.address + insn.size + op.mem.disp
            for lo, hi, t, i in target_ranges:
                if lo <= va < hi and (va - lo) < 8:
                    refs.append((insn.address, insn.mnemonic + " " + insn.op_str, t.decode(), i, va))
print(f"\n== RIP-relative refs: {len(refs)}")
for addr, ins, t, i, va in refs:
    print(f"  insn@{addr:#x} -> {t}@{va:#x} (off {i:#x}) : {ins}")

# save refs grouped by target for later context disassembly
import json
Path("data/rustlib_refs.json").write_text(json.dumps(refs), encoding="utf-8")
