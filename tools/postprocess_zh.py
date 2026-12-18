"""Post-process raw zh-TW MT into game-ready translation JSON with glossary fixes."""
from __future__ import annotations

import collections
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EN = json.loads((ROOT / "data" / "strings_en.json").read_text(encoding="utf-8"))
MT = json.loads((ROOT / "data" / "zh_mt.json").read_text(encoding="utf-8"))

# --- global zh term fixes (applied in order) ---
GLOBAL = [
    ("爆能螺栓", "爆能光束"),
    ("爆能箭", "爆能光束"),
    ("爆能器", "爆能槍"),
    ("衝擊波手槍", "爆能手槍"),
    ("衝擊波步槍", "爆能步槍"),
    ("衝擊波卡賓槍", "爆能卡賓槍"),
    ("重型衝擊波", "重型爆能槍"),
    ("衝擊波槍", "爆能槍"),
    ("衝鋒隊", "風暴兵"),
    ("克隆人", "複製人"),
    ("惡棍", "反派"),
    ("明星卡", "星際卡"),
    ("星卡", "星際卡"),
    ("重複爆能槍", "連發爆能槍"),
    ("抵抗組織", "抵抗勢力"),
    ("範圍：", "射程："),
    ("準確性：", "準確度："),
    ("爆破槍", "爆能槍"),
    ("手動冷卻", "手動散熱"),
    ("楚巴卡", "丘巴卡"),
    ("歐比旺", "歐比王"),
    ("帕爾帕廷", "白卜庭"),
    ("安納金", "阿納金"),
    ("雷伊", "芮"),
    ("蕾伊", "芮"),
    ("格里弗斯", "葛里維斯"),
    ("帕德梅·艾米達拉", "佩咪·艾米達拉"),
    ("帕德梅", "佩咪"),
]

# --- conditional fixes keyed by english keyword ---
COND = [
    ("stormtrooper", "衝鋒隊", "風暴兵"),
    ("clone", "克隆人", "複製人"),
    ("villain", "惡棍", "反派"),
    ("star card", "明星卡", "星際卡"),
    ("star card", "星卡", "星際卡"),
    ("resistance", "抵抗組織", "抵抗勢力"),
    ("range:", "範圍：", "射程："),
    ("blaster", "衝擊波", "爆能槍"),
    ("blaster", "爆能器", "爆能槍"),
    ("bolt", "螺栓", "光束"),
]

# exact overrides (hash -> zh)
OVERRIDE = {
    0x8B45C45: "慵懶進行曲 2",
    0x1A77494C: "慵懶進行曲 1",
    0x1406D6CE: "TYPE-3-ST",
}
TEXT_FIX = [
    ("爆炸傷害：115 | 150 | 150第335章", "爆炸傷害：115 | 150 | 335"),
    ("傷害：30-27 | 40-30 | 40-30 53-33", "傷害：30-27 | 40-30 | 53-33"),
]


def fix(en: str, zh: str) -> str:
    low = en.lower()
    out = zh
    for a, b in GLOBAL:
        out = out.replace(a, b)
    for kw, a, b in COND:
        if kw in low:
            out = out.replace(a, b)
    # restore %%TOKEN%% tokens that got translated
    for tok in re.findall(r"%%[A-Z0-9_]+%%", en):
        if tok not in out:
            out = re.sub(r"%%[^%]+%%", tok, out, count=1)
    return out


TOKEN_RE = re.compile(r"(?<![A-Za-z])[+-]?\d+(?:\.\d+)?")
BRACE_RE = re.compile(r"\{[^}]+\}|%%[A-Z0-9_]+%%")


def numbers(s: str):
    return collections.Counter(TOKEN_RE.findall(BRACE_RE.sub(" ", s)))


def main() -> int:
    out = []
    audit = []
    for x in EN:
        h = x["hash"]
        en = x["en"]
        raw = MT[str(h)]
        zh = fix(en, raw)
        for a, b in TEXT_FIX:
            zh = zh.replace(a, b)
        if h in OVERRIDE:
            zh = OVERRIDE[h]
        out.append({"hash": h, "source": x["source"], "en": en, "zh": zh})
        if zh != raw:
            pass
        if numbers(en) != numbers(zh):
            audit.append((h, en, zh, numbers(en) - numbers(zh), numbers(zh) - numbers(en)))
    (ROOT / "data" / "strings_zh.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [f"numeric mismatches: {len(audit)}"]
    for h, en, zh, miss, extra in audit[:80]:
        lines.append(f"--- {h:#x}\nEN: {en[:220]!r}\nZH: {zh[:220]!r}\nmiss={dict(miss)} extra={dict(extra)}")
    (ROOT / "data" / "_numeric_audit.txt").write_text("\n".join(lines), encoding="utf-8")
    print("out", len(out), "numeric_mismatch", len(audit))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
