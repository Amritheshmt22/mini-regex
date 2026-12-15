import unittest

from miniregex.parser import Alt, AnyChar, Char, CharClass, Concat, Empty, Option, Plus, ParseError, Star, parse


class ParserTests(unittest.TestCase):
    def test_literal(self):
        self.assertEqual(parse("a"), Char("a"))

    def test_concatenation(self):
        node = parse("abc")
        self.assertIsInstance(node, Concat)
        self.assertEqual([part.value for part in node.parts], ["a", "b", "c"])

    def test_alternation_is_loosest(self):
        node = parse("ab|c")
        self.assertIsInstance(node, Alt)
        self.assertIsInstance(node.branches[0], Concat)
        self.assertEqual(node.branches[1], Char("c"))

    def test_repetition_binds_tightest(self):
        node = parse("ab*")
        self.assertIsInstance(node, Concat)
        self.assertIsInstance(node.parts[1], Star)

    def test_repetition_kinds(self):
        self.assertIsInstance(parse("a*"), Star)
        self.assertIsInstance(parse("a+"), Plus)
        self.assertIsInstance(parse("a?"), Option)

    def test_stacked_repetition(self):
        node = parse("a*?")
        self.assertIsInstance(node, Option)
        self.assertIsInstance(node.node, Star)

    def test_groups(self):
        node = parse("(ab)+")
        self.assertIsInstance(node, Plus)
        self.assertIsInstance(node.node, Concat)

    def test_empty_pattern(self):
        self.assertIsInstance(parse(""), Empty)

    def test_dot(self):
        self.assertIsInstance(parse("."), AnyChar)

    def test_classes(self):
        node = parse("[a-c0-9_]")
        self.assertIsInstance(node, CharClass)
        self.assertTrue(node.contains("b"))
        self.assertTrue(node.contains("7"))
        self.assertTrue(node.contains("_"))
        self.assertFalse(node.contains("z"))

    def test_negated_class(self):
        node = parse("[^0-9]")
        self.assertTrue(node.negated)
        self.assertTrue(node.contains("a"))
        self.assertFalse(node.contains("5"))

    def test_shorthand_classes(self):
        digit = parse(r"\d")
        self.assertTrue(digit.contains("5"))
        self.assertFalse(digit.contains("a"))
        word = parse(r"\w")
        self.assertTrue(word.contains("_"))
        space = parse(r"\s")
        self.assertTrue(space.contains(" "))

    def test_escaped_metacharacter(self):
        self.assertEqual(parse(r"\."), Char("."))
        self.assertEqual(parse(r"\*"), Char("*"))

    def test_literal_bracket_first_in_class(self):
        node = parse("[]]")
        self.assertTrue(node.contains("]"))

    def test_errors(self):
        for pattern in ["(ab", "a)", "*a", "[a-", "[z-a]", "\\", "a|*"]:
            with self.assertRaises(ParseError, msg=pattern):
                parse(pattern)


if __name__ == "__main__":
    unittest.main()
