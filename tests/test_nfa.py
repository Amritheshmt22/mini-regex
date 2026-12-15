import unittest

from miniregex.nfa import build
from miniregex.parser import parse


def compile_pattern(pattern):
    return build(parse(pattern))


class NfaTests(unittest.TestCase):
    def test_literal(self):
        nfa = compile_pattern("abc")
        self.assertTrue(nfa.accepts("abc"))
        self.assertFalse(nfa.accepts("ab"))
        self.assertFalse(nfa.accepts("abcd"))

    def test_star_matches_empty(self):
        nfa = compile_pattern("a*")
        self.assertTrue(nfa.accepts(""))
        self.assertTrue(nfa.accepts("aaaa"))
        self.assertFalse(nfa.accepts("b"))

    def test_plus_requires_one(self):
        nfa = compile_pattern("a+")
        self.assertFalse(nfa.accepts(""))
        self.assertTrue(nfa.accepts("a"))
        self.assertTrue(nfa.accepts("aaa"))

    def test_option(self):
        nfa = compile_pattern("colou?r")
        self.assertTrue(nfa.accepts("color"))
        self.assertTrue(nfa.accepts("colour"))
        self.assertFalse(nfa.accepts("colouur"))

    def test_alternation(self):
        nfa = compile_pattern("cat|dog")
        self.assertTrue(nfa.accepts("cat"))
        self.assertTrue(nfa.accepts("dog"))
        self.assertFalse(nfa.accepts("cow"))

    def test_nested_groups(self):
        nfa = compile_pattern("(ab|cd)+e")
        self.assertTrue(nfa.accepts("abe"))
        self.assertTrue(nfa.accepts("cdcde"))
        self.assertTrue(nfa.accepts("abcde"))  # ab + cd + e
        self.assertFalse(nfa.accepts("abe" + "cd"))  # 'e' must come last

    def test_class_and_dot(self):
        self.assertTrue(compile_pattern("[a-c]+").accepts("abcabc"))
        self.assertFalse(compile_pattern("[a-c]+").accepts("abcd"))
        self.assertTrue(compile_pattern("a.c").accepts("abc"))
        self.assertFalse(compile_pattern("a.c").accepts("a\nc"))

    def test_longest_prefix(self):
        nfa = compile_pattern("a+")
        self.assertEqual(nfa.longest_prefix("aaab"), 3)
        self.assertEqual(nfa.longest_prefix("baaa"), None)
        self.assertEqual(nfa.longest_prefix("baaa", 1), 4)

    def test_digit_pattern(self):
        nfa = compile_pattern(r"\d+\.\d+")
        self.assertTrue(nfa.accepts("3.14"))
        self.assertFalse(nfa.accepts("3."))
        # The match starts at index 3, so from index 0 there is nothing.
        self.assertEqual(nfa.longest_prefix("pi=3.14159 and more"), None)
        self.assertEqual(nfa.longest_prefix("pi=3.14159 and more", 3), 10)

    def test_empty_pattern_matches_empty_only(self):
        nfa = compile_pattern("")
        self.assertTrue(nfa.accepts(""))
        self.assertFalse(nfa.accepts("a"))


if __name__ == "__main__":
    unittest.main()
