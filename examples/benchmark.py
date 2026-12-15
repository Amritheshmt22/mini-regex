#!/usr/bin/env python3
"""Compare the two engines against each other and against Python's `re`.

    python3 examples/benchmark.py

Both mini-regex engines scan every start position (leftmost-longest), so they
do more work than `re`, which is a backtracking engine written in C. The
interesting comparison is NFA simulation against the lazy DFA: same answers,
very different cost.
"""
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import miniregex  # noqa: E402

PATTERNS = [
    (r"[0-9]+", "digits"),
    (r"[a-z]+@[a-z]+\.[a-z]+", "email-ish"),
    (r"(ab|cd)+e", "grouped alternation"),
]

WORDS = ["hello", "world", "alpha", "beta", "gamma", "order", "42", "3.14",
         "amrit@example.com", "abcde", "x", "delta9"]


def make_text(words: int) -> str:
    return " ".join(WORDS[i % len(WORDS)] for i in range(words))


def timed(fn, repeats: int = 3) -> float:
    best = float("inf")
    for _ in range(repeats):
        start = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - start)
    return best * 1000


def main() -> int:
    text = make_text(20000)
    print(f"text: {len(text)} characters\n")
    print(f"{'pattern':28s} {'nfa':>9s} {'dfa':>9s} {'re':>9s}   matches")
    for pattern, label in PATTERNS:
        nfa = miniregex.compile(pattern, engine="nfa")
        dfa = miniregex.compile(pattern, engine="dfa")
        reference = re.compile(pattern)

        nfa_ms = timed(lambda: nfa.finditer(text))
        dfa_ms = timed(lambda: dfa.finditer(text))
        re_ms = timed(lambda: list(reference.finditer(text)))
        count = len(dfa.finditer(text))
        print(f"{label:28s} {nfa_ms:8.1f}ms {dfa_ms:8.1f}ms {re_ms:8.1f}ms   {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
