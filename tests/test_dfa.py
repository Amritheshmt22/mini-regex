import unittest

from miniregex.dfa import LazyDFA
from miniregex.nfa import build
from miniregex.parser import parse


def build_dfa(pattern):
    return LazyDFA(build(parse(pattern)))


class DfaTests(unittest.TestCase):
    def test_matches_nfa_on_corpus(self):
        patterns = ["a*", "a+b", "(ab|cd)+", "[a-c]+d?", "a.c", "(a|b)*c"]
        texts = ["", "a", "aa", "ab", "abc", "cdcd", "abcd", "xyz", "c", "aaac"]
        for pattern in patterns:
            nfa = build(parse(pattern))
            dfa = build_dfa(pattern)
            for text in texts:
                self.assertEqual(
                    dfa.accepts(text), nfa.accepts(text),
                    f"pattern {pattern!r} text {text!r}",
                )

    def test_transitions_are_cached(self):
        dfa = build_dfa("[a-z]+")
        dfa.accepts("abcdefghij" * 10)
        self.assertGreater(dfa.transition_lookups, dfa.transition_builds)
        self.assertLessEqual(dfa.state_count, 4)

    def test_dead_state_stops_matching(self):
        dfa = build_dfa("abc")
        self.assertFalse(dfa.accepts("xbc"))
        self.assertFalse(dfa.accepts("abx"))

    def test_longest_prefix(self):
        dfa = build_dfa("[0-9]+")
        self.assertEqual(dfa.longest_prefix("123abc"), 3)
        self.assertEqual(dfa.longest_prefix("abc"), None)

    def test_state_count_is_small_for_simple_patterns(self):
        self.assertLessEqual(build_dfa("ab").state_count, 4)


if __name__ == "__main__":
    unittest.main()
