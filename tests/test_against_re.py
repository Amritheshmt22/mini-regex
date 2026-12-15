"""Differential testing against Python's own `re` module.

Two engines that were written independently agreeing on thousands of random
pattern/string pairs is far stronger evidence than a handful of hand-picked
examples. Only *boolean* questions are compared (does it match / does it match
anywhere), because the two engines differ on which match they return: this one
is leftmost-longest, `re` is leftmost-first.
"""
import random
import re
import unittest

import miniregex

ATOMS = ["a", "b", "c", ".", "[ab]", "[a-c]", r"\d", r"\w"]
QUANTIFIERS = ["", "*", "+", "?"]
TEXTS = ["", "a", "b", "c", "ab", "abc", "aaa", "cab", "a1", "1a", "bb", "abab", "cba", "a_b"]


def random_pattern(rng: random.Random) -> str:
    pieces = []
    for _ in range(rng.randint(1, 3)):
        atom = rng.choice(ATOMS)
        pieces.append(atom + rng.choice(QUANTIFIERS))
    if rng.random() < 0.3:
        pieces.append("|")
        pieces.append(rng.choice(ATOMS) + rng.choice(QUANTIFIERS))
    if rng.random() < 0.2:
        return "(" + "".join(pieces) + ")" + rng.choice(QUANTIFIERS)
    return "".join(pieces)


class AgainstReTests(unittest.TestCase):
    def test_fullmatch_agrees_with_re(self):
        rng = random.Random(2024)
        checked = 0
        for _ in range(400):
            pattern = random_pattern(rng)
            try:
                reference = re.compile(pattern)
            except re.error:
                continue
            engine = miniregex.compile(pattern)
            for text in TEXTS:
                expected = reference.fullmatch(text) is not None
                actual = engine.fullmatch(text)
                self.assertEqual(actual, expected, f"pattern {pattern!r} text {text!r}")
                checked += 1
        self.assertGreater(checked, 2000, "the comparison did not cover enough cases")

    def test_search_agrees_on_whether_a_match_exists(self):
        rng = random.Random(99)
        for _ in range(200):
            pattern = random_pattern(rng)
            try:
                reference = re.compile(pattern)
            except re.error:
                continue
            engine = miniregex.compile(pattern)
            for text in TEXTS:
                expected = reference.search(text) is not None
                actual = engine.search(text) is not None
                self.assertEqual(actual, expected, f"pattern {pattern!r} text {text!r}")

    def test_known_patterns_match_re_spans(self):
        cases = [
            (r"[0-9]+", "order 42 shipped"),
            (r"[a-z]+@[a-z]+\.[a-z]+", "mail me at amrit@example.com now"),
            (r"a+b", "xxaaabxx"),
            (r"\d\d:\d\d", "at 09:30 sharp"),
        ]
        for pattern, text in cases:
            expected = re.search(pattern, text).span()
            self.assertEqual(miniregex.search(pattern, text), expected, pattern)

    def test_leftmost_longest_differs_from_re_on_purpose(self):
        self.assertEqual(miniregex.search("a|ab", "ab"), (0, 2))
        self.assertEqual(re.search("a|ab", "ab").span(), (0, 1))


if __name__ == "__main__":
    unittest.main()
