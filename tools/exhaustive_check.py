"""Exhaustive grammar self-consistency check: parse(words(n)) == n for every n < LIMIT.

    python tools/exhaustive_check.py 10000000

The generator shares the library's lexicon, so this tests the grammar (hundreds,
scales, ordering), not word spellings; spelling is covered by the independent
reference fixture (tests/data/reference_words.tsv).
"""
import pathlib
import sys
import time

root = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "src"), str(root / "tests")]

from tools_gen import to_words  # noqa: E402
from urdu_itn import parse  # noqa: E402

limit = int(sys.argv[1]) if len(sys.argv) > 1 else 1_000_000
t0 = time.time()
bad = 0
for n in range(limit):
    if parse(to_words(n)) != n:
        bad += 1
        if bad <= 5:
            print("MISMATCH", n, to_words(n), parse(to_words(n)))
print(f"checked {limit:,} numbers, mismatches: {bad}, {time.time() - t0:.1f}s")
sys.exit(1 if bad else 0)
