"""Concurrent en -> zh-TW machine translation (POST, resumable cache)."""
from __future__ import annotations

import json
import sys
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "strings_en.json"
CACHE = ROOT / "data" / "zh_mt.json"
URL = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=zh-TW&dt=t"
BATCH = 25
WORKERS = 4

lock = threading.Lock()
cache: dict[str, str] = {}
total_chunks = 0
done_chunks = 0
applied = 0
failed = 0


def request(q: str, retries: int = 3) -> str:
    body = urllib.parse.urlencode({"q": q}).encode("utf-8")
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(URL, data=body, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                obj = json.loads(r.read().decode("utf-8"))
            return "".join(seg[0] for seg in obj[0] if seg and seg[0])
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.0 + attempt)
    raise RuntimeError(str(last))


def save():
    CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")


def work(tag: int, chunk: list[dict]) -> None:
    global done_chunks, applied, failed
    try:
        if len(chunk) == 1:
            parts = [request(chunk[0]["en"])]
        else:
            out = request("\n".join(x["en"] for x in chunk))
            parts = out.split("\n")
            if len(parts) != len(chunk) or not all(p.strip() for p in parts):
                # fallback: individually (still inside worker)
                parts = [request(x["en"]) for x in chunk]
        with lock:
            for x, z in zip(chunk, parts):
                cache[str(x["hash"])] = z
            applied += len(chunk)
            done_chunks += 1
            save()
            if done_chunks % 5 == 0 or done_chunks == total_chunks:
                print(f"chunks {done_chunks}/{total_chunks} applied={applied} failed={failed}", flush=True)
    except Exception as e:  # noqa: BLE001
        with lock:
            failed += len(chunk)
            done_chunks += 1
            print(f"chunk {tag} failed: {e}", flush=True)


def main() -> int:
    global cache, total_chunks
    strings = json.loads(SRC.read_text(encoding="utf-8"))
    if CACHE.exists():
        cache = json.loads(CACHE.read_text(encoding="utf-8"))
    todo = [x for x in strings if str(x["hash"]) not in cache]
    specials = [x for x in todo if "\n" in x["en"]]
    plain = [x for x in todo if "\n" not in x["en"]]
    chunks: list[list[dict]] = [plain[i:i + BATCH] for i in range(0, len(plain), BATCH)]
    chunks += [[x] for x in specials]
    total_chunks = len(chunks)
    print(f"total={len(strings)} cached={len(cache)} todo={len(todo)} chunks={len(chunks)} specials={len(specials)}", flush=True)
    start = time.time()
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = [ex.submit(work, i, c) for i, c in enumerate(chunks)]
        for fut in as_completed(futs):
            fut.result()
    save()
    print(f"finished cached={len(cache)} elapsed={time.time() - start:.0f}s applied={applied} failed={failed}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
