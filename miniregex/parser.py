"""Regex parser: pattern text -> AST.

The grammar is small and the precedence is the usual one:

    alternation   a|b        loosest
    concatenation ab
    repetition    a* a+ a?   tightest, applies to the previous atom
    atom          literal, ., (group), [class], escape, ^, $

Writing one function per level is what makes `ab|c*` parse as `(ab)|(c*)`
without a precedence table.
"""
from __future__ import annotations

from dataclasses import dataclass


class ParseError(Exception):
    """The pattern is not valid."""


# --- AST -------------------------------------------------------------------

@dataclass(frozen=True)
class Char:
    value: str


@dataclass(frozen=True)
class AnyChar:
    pass


@dataclass(frozen=True)
class CharClass:
    ranges: tuple[tuple[str, str], ...]
    negated: bool = False

    def contains(self, ch: str) -> bool:
        inside = any(low <= ch <= high for low, high in self.ranges)
        return not inside if self.negated else inside


@dataclass(frozen=True)
class Concat:
    parts: tuple


@dataclass(frozen=True)
class Alt:
    branches: tuple


@dataclass(frozen=True)
class Star:
    node: object


@dataclass(frozen=True)
class Plus:
    node: object


@dataclass(frozen=True)
class Option:
    node: object


@dataclass(frozen=True)
class Empty:
    pass


# Shorthand classes, so \d and [0-9] become the same node.
DIGIT = CharClass((("0", "9"),))
WORD = CharClass((("a", "z"), ("A", "Z"), ("0", "9"), ("_", "_")))
SPACE = CharClass(((" ", " "), ("\t", "\t"), ("\n", "\n"), ("\r", "\r")))


class Parser:
    def __init__(self, pattern: str):
        self.pattern = pattern
        self.pos = 0

    # --- helpers -----------------------------------------------------------

    def peek(self) -> str | None:
        return self.pattern[self.pos] if self.pos < len(self.pattern) else None

    def advance(self) -> str:
        ch = self.pattern[self.pos]
        self.pos += 1
        return ch

    def eat(self, ch: str) -> bool:
        if self.peek() == ch:
            self.pos += 1
            return True
        return False

    def error(self, message: str) -> ParseError:
        return ParseError(f"{message} at position {self.pos} in {self.pattern!r}")

    # --- grammar -----------------------------------------------------------

    def parse(self):
        node = self.parse_alt()
        if self.pos != len(self.pattern):
            raise self.error(f"unexpected {self.peek()!r}")
        return node

    def parse_alt(self):
        branches = [self.parse_concat()]
        while self.eat("|"):
            branches.append(self.parse_concat())
        return branches[0] if len(branches) == 1 else Alt(tuple(branches))

    def parse_concat(self):
        parts = []
        while True:
            ch = self.peek()
            if ch is None or ch in "|)":
                break
            parts.append(self.parse_repeat())
        if not parts:
            return Empty()
        return parts[0] if len(parts) == 1 else Concat(tuple(parts))

    def parse_repeat(self):
        node = self.parse_atom()
        while True:
            ch = self.peek()
            if ch == "*":
                self.advance()
                node = Star(node)
            elif ch == "+":
                self.advance()
                node = Plus(node)
            elif ch == "?":
                self.advance()
                node = Option(node)
            else:
                return node

    def parse_atom(self):
        ch = self.peek()
        if ch is None:
            raise self.error("expected an expression")

        if ch == "(":
            self.advance()
            node = self.parse_alt()
            if not self.eat(")"):
                raise self.error("missing ')'")
            return node
        if ch == "[":
            return self.parse_class()
        if ch == ".":
            self.advance()
            return AnyChar()
        if ch == "\\":
            return self.parse_escape()
        if ch in "*+?":
            raise self.error(f"nothing to repeat before {ch!r}")
        if ch in "|)":
            raise self.error(f"unexpected {ch!r}")

        self.advance()
        return Char(ch)

    def parse_class(self):
        self.advance()  # [
        negated = self.eat("^")
        ranges: list[tuple[str, str]] = []

        # A ']' straight after '[' (or '[^') is a literal.
        first = True
        while True:
            ch = self.peek()
            if ch is None:
                raise self.error("missing ']'")
            if ch == "]" and not first:
                self.advance()
                break
            first = False

            if ch == "\\":
                node = self.parse_escape()
                if isinstance(node, CharClass):
                    ranges.extend(node.ranges)
                    continue
                if isinstance(node, Char):
                    low = high = node.value
                else:
                    raise self.error("unsupported escape inside a class")
            else:
                low = self.advance()

            if self.peek() == "-" and self.pos + 1 < len(self.pattern) and self.pattern[self.pos + 1] != "]":
                self.advance()  # -
                high = self.advance()
                if high < low:
                    raise self.error(f"reversed range {low!r}-{high!r}")
            else:
                high = low
            ranges.append((low, high))

        if not ranges:
            raise self.error("empty character class")
        return CharClass(tuple(ranges), negated)

    def parse_escape(self):
        self.advance()  # backslash
        ch = self.peek()
        if ch is None:
            raise self.error("trailing backslash")
        self.advance()

        shorthand = {
            "d": DIGIT, "D": CharClass(DIGIT.ranges, True),
            "w": WORD, "W": CharClass(WORD.ranges, True),
            "s": SPACE, "S": CharClass(SPACE.ranges, True),
        }
        if ch in shorthand:
            return shorthand[ch]

        literals = {"n": "\n", "t": "\t", "r": "\r", "0": "\0"}
        return Char(literals.get(ch, ch))


def parse(pattern: str):
    """Parse a pattern into an AST, raising ParseError when it is malformed."""
    return Parser(pattern).parse()
