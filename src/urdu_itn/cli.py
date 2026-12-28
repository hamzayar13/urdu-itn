"""Command line interface: ``urdu-itn``."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__, explain, normalize
from .normalizer import MODES


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="urdu-itn", description="Convert spoken Urdu numbers to written digits.")
    ap.add_argument("text", nargs="*", help="text to normalize; reads stdin if omitted")
    ap.add_argument("--mode", choices=MODES, default="balanced")
    ap.add_argument("--digits", choices=("ascii", "urdu"), default="ascii")
    ap.add_argument("--group", choices=("international", "lakh"), default=None, help="thousands separators")
    ap.add_argument("--currency", choices=("word", "rs"), default="word")
    ap.add_argument("--percent", choices=("word", "symbol"), default="word")
    ap.add_argument("--phone", choices=("plain", "dash"), default="plain")
    ap.add_argument("--json", action="store_true", help="print every change with its rule instead of the text")
    ap.add_argument("--version", action="version", version=f"urdu-itn {__version__}")
    args = ap.parse_args(argv)

    opts = dict(mode=args.mode, digits=args.digits, group=args.group, currency=args.currency, percent=args.percent, phone=args.phone)
    lines = [" ".join(args.text)] if args.text else [ln.rstrip("\n") for ln in sys.stdin]
    for line in lines:
        if args.json:
            print(json.dumps([c.__dict__ for c in explain(line, **opts)], ensure_ascii=False))
        else:
            print(normalize(line, **opts))
    return 0
