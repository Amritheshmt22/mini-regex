import contextlib
import io
import sys
import unittest

from miniregex.cli import main


def run_cli(argv, stdin_text=""):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        old_stdin = sys.stdin
        sys.stdin = io.StringIO(stdin_text)
        try:
            code = main(argv)
        finally:
            sys.stdin = old_stdin
    return code, out.getvalue()


class CliTests(unittest.TestCase):
    def test_matches_are_printed_with_spans(self):
        code, out = run_cli([r"\d+", "order 42"])
        self.assertEqual(code, 0)
        self.assertIn("6-8", out)

    def test_no_match_exits_1(self):
        code, out = run_cli([r"\d+", "no digits here"])
        self.assertEqual(code, 1)
        self.assertIn("no match", out)

    def test_bad_pattern_exits_2(self):
        code, _ = run_cli(["(", "text"])
        self.assertEqual(code, 2)

    def test_reads_stdin(self):
        code, out = run_cli([r"[a-z]+"], stdin_text="one\ntwo\n")
        self.assertEqual(code, 0)
        self.assertIn("0-3", out)

    def test_count_flag(self):
        code, out = run_cli(["--count", r"a", "aaa bbb"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "3")


if __name__ == "__main__":
    unittest.main()
