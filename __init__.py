"""mini-regex: a small regular expression engine built on a Thompson NFA.

    >>> import miniregex
    >>> miniregex.fullmatch(r"a(b|c)+d", "abcbcd")
    True
    >>> miniregex.search(r"[0-9]+", "order 42 shipped")
    (6, 8)

Two engines, same language:

    engine="nfa"  step a set of NFA states per character
    engine="dfa"  step a lazily built DFA (the default; usually much faster)

Matching is leftmost-longest, like POSIX and RE2, not leftmost-first like a
backtracking engine such as Python's `re`. That is a real semantic difference:
for `a|ab` on "ab" this engine matches "ab" and `re` matches "a".
"""
from __future__ import annotations

from .dfa import LazyDFA
from .nfa import build as _build_nfa
from .parser import ParseError, parse

__all__ = ["Regex", "compile", "fullmatch", "search", "finditer", "ParseError"]

ENGINES = ("dfa", "nfa")


class Regex:
    """A compiled pattern."""

    def __init__(self, pattern: str, engine: str = "dfa"):
        if engine not in ENGINES:
            raise ValueError(f"engine must be one of {ENGINES}")
        self.pattern = pattern
        self.engine = engine

        body, self.anchor_start, self.anchor_end = _split_anchors(pattern)
        self.ast = parse(body)
        self.nfa = _build_nfa(self.ast)
        self._dfa = LazyDFA(self.nfa) if engine == "dfa" else None

    # --- matching ----------------------------------------------------------

    def fullmatch(self, text: str) -> bool:
        """True when the whole of text matches."""
        if self.anchor_start and self.anchor_end:
            return self._accepts_from_start(text)
        return self._accepts_from_start(text)

    def _accepts_from_start(self, text: str) -> bool:
        if self._dfa is not None:
            return self._dfa.accepts(text)
        return self.nfa.accepts(text)

    def _longest_from(self, text: str, start: int) -> int | None:
        if self._dfa is not None:
            return self._dfa.longest_prefix(text, start)
        return self.nfa.longest_prefix(text, start)

    def search(self, text: str) -> tuple[int, int] | None:
        """Leftmost-longest match anywhere in text, as (start, end)."""
        starts = [0] if self.anchor_start else range(len(text) + 1)
        for start in starts:
            end = self._longest_from(text, start)
            if end is None:
                continue
            if self.anchor_end and end != len(text):
                continue
            return (start, end)
        return None

    def finditer(self, text: str) -> list[tuple[int, int]]:
        """Every non-overlapping match, left to right."""
        matches: list[tuple[int, int]] = []
        position = 0
        while position <= len(text):
            found = self.search(text[position:])
            if found is None:
                break
            start, end = found[0] + position, found[1] + position
            matches.append((start, end))
            position = end if end > start else end + 1
            if self.anchor_start:
                break
        return matches

    def __repr__(self) -> str:
        return f"Regex({self.pattern!r}, engine={self.engine!r})"


def _split_anchors(pattern: str):
    """Pull a leading ^ and a trailing $ off the pattern.

    Anchors are handled by the matcher rather than the NFA because they are
    about *where* a match may start and end, not about consuming a character.
    Only pattern-level anchors are supported, which covers the common cases.
    """
    anchor_start = pattern.startswith("^")
    body = pattern[1:] if anchor_start else pattern

    anchor_end = False
    if body.endswith("$") and not _is_escaped(body, len(body) - 1):
        anchor_end = True
        body = body[:-1]
    return body, anchor_start, anchor_end


def _is_escaped(text: str, index: int) -> bool:
    backslashes = 0
    position = index - 1
    while position >= 0 and text[position] == "\\":
        backslashes += 1
        position -= 1
    return backslashes % 2 == 1


def compile(pattern: str, engine: str = "dfa") -> Regex:  # noqa: A001 - deliberate
    return Regex(pattern, engine=engine)


def fullmatch(pattern: str, text: str, engine: str = "dfa") -> bool:
    return Regex(pattern, engine=engine).fullmatch(text)


def search(pattern: str, text: str, engine: str = "dfa") -> tuple[int, int] | None:
    return Regex(pattern, engine=engine).search(text)


def finditer(pattern: str, text: str, engine: str = "dfa") -> list[tuple[int, int]]:
    return Regex(pattern, engine=engine).finditer(text)
