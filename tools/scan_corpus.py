"""Run urdu-itn over real Urdu transcripts and report what it changes.

Transcripts come from ASLP-lab/UrduSpeech (Hugging Face), subset US-Std, at a pinned
revision.  They are downloaded into a cache directory outside the repository and are
never committed.  Only aggregate counts are written to docs/corpus_stats.json.

    python tools/scan_corpus.py                 # download (if needed) and scan
    python tools/scan_corpus.py --dump samples.tsv   # also write every change for review
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys
import urllib.request

root = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))

from urdu_itn import explain, lexicon  # noqa: E402

MODES = ("strict", "balanced", "broad", "all")
REPO = "ASLP-lab/UrduSpeech"
REVISION = "16dd380cfd9049a3db7f06a98e878086916bf833"
FILES = [
    f"corpus/US-Std/{length}/{cat}/{cat}_final_transcription.jsonl"
    for length, cats in {
        "long": ["comedy_show", "drama", "film", "food", "interview", "news", "podcast", "poetry", "proses", "roadside_interview", "vlogs", "youtube_review"],
        "short": ["comedy_show", "drama", "film", "food", "podcast", "poetry", "roadside_interview", "vlogs", "youtube_review"],
    }.items()
    for cat in cats
]
CACHE = pathlib.Path.home() / ".cache" / "urdu-itn" / "urduspeech" / REVISION


def fetch(rel: str) -> pathlib.Path:
    dest = CACHE / rel
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://huggingface.co/datasets/{REPO}/resolve/{REVISION}/{rel}"
    with urllib.request.urlopen(url, timeout=120) as resp:
        dest.write_bytes(resp.read())
    return dest


def utterances():
    for rel in FILES:
        for line in fetch(rel).read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            text = rec.get("Transcription")
            if text:
                yield rel, rec.get("Audio_Clip", ""), text


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", help="write every change (all modes) to this TSV for manual review")
    ap.add_argument("--out", default=str(root / "docs" / "corpus_stats.json"))
    args = ap.parse_args()

    stats = {
        "source": f"{REPO}@{REVISION}",
        "subset": "corpus/US-Std (short + long)",
        "files": len(FILES),
        "utterances": 0,
        "tokens": 0,
        "utterances_with_ascii_digits": 0,
        "modes": {m: {"utterances_changed": 0, "changes": 0, "by_rule": collections.Counter()} for m in MODES},
        "homographs": {},
    }
    homo_keys = {w: lexicon.fold(w) for w in lexicon.HOMOGRAPHS}
    census = {w: {"occurrences": 0, "balanced": 0, "broad": 0, "all": 0} for w in homo_keys}
    dump = open(args.dump, "w", encoding="utf-8") if args.dump else None
    if dump:
        dump.write("mode\tclip\trule\toriginal\treplacement\tcontext\n")

    for rel, clip, text in utterances():
        stats["utterances"] += 1
        words = text.split()
        stats["tokens"] += len(words)
        if any(ch in "0123456789" for ch in text):
            stats["utterances_with_ascii_digits"] += 1
        keys = [lexicon.fold(w.strip("۔،؟!?,.:;\"'")) for w in words]
        for w, k in homo_keys.items():
            census[w]["occurrences"] += keys.count(k)
        for mode in MODES:
            changes = explain(text, mode=mode)
            m = stats["modes"][mode]
            if changes:
                m["utterances_changed"] += 1
            for ch in changes:
                m["changes"] += 1
                m["by_rule"][ch.rule.split(":")[0] if ch.rule.startswith("number") else ch.rule] += 1
                if mode in ("balanced", "broad", "all"):
                    for w, k in homo_keys.items():
                        if lexicon.fold(ch.original) == k:
                            census[w][mode] += 1
                if dump:
                    lo, hi = max(0, ch.start - 40), min(len(text), ch.end + 40)
                    dump.write(f"{mode}\t{clip}\t{ch.rule}\t{ch.original}\t{ch.replacement}\t{text[lo:hi].replace(chr(9), ' ')}\n")
    for mode in stats["modes"].values():
        mode["by_rule"] = dict(mode["by_rule"])
    stats["homographs"] = census
    pathlib.Path(args.out).write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
