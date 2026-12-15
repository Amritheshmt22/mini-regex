"""Command line: python3 -m miniregex PATTERN [TEXT ...]

With no text arguments it reads stdin, one line at a time, which is how you
would use it as a grep.
"""
from __future__ import annotations

import argparse
import sys

from . import Regex
from .parser import ParseError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="miniregex", description="Match a pattern against text.")
    parser.add_argument("pattern", help="the regular expression")
    parser.add_argument("text", nargs="*", help="text to match; omit to read stdin")
    parser.add_argument("--engine", default="dfa", choices=["dfa", "nfa"], help="matching engine")
    parser.add_argument("--count", action="store_true", help="print only the number of matches")
    args = parser.parse_args(argv)

    try:
        regex = Regex(args.pattern, engine=args.engine)
    except ParseError as err:
        print(f"miniregex: {err}", file=sys.stderr)
        return 2

    lines = args.text if args.text else [line.rstrip("\n") for line in sys.stdin]
    total = 0
    for line in lines:
        matches = regex.finditer(line)
        total += len(matches)
        if not args.count:
            if matches:
                spans = " ".join(f"{start}-{end}" for start, end in matches)
                print(f"{line}  [{spans}]")
            else:
                print(f"{line}  (no match)")
    if args.count:
        print(total)
    return 0 if total else 1


if __name__ == "__main__":
    raise SystemExit(main())
