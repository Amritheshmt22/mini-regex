"""Thompson construction: AST -> NFA, and NFA simulation.

An NFA here is a set of states with two kinds of edges: epsilon edges (free
moves) and character edges (consume one character that matches a predicate).
Because a state can have several outgoing character edges, the machine can be
in several states at once - the simulation carries a *set* of states forward
one character at a time, which is what removes backtracking entirely.

Building it is the easy part: each node type has one rule, and the rules
compose. That composition is the point of Thompson's construction - there is
no global analysis, just a fragment per node wired together.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from .parser import Alt, AnyChar, Char, CharClass, Concat, Empty, Option, Plus, Star

Predicate = Callable[[str], bool]


@dataclass
class State:
    eps: list[int] = field(default_factory=list)
    trans: list[tuple[Predicate, int]] = field(default_factory=list)
    accept: bool = False


class NFA:
    def __init__(self):
        self.states: list[State] = []
        self.start = self.add_state()
        self.accept = self.add_state()
        self.states[self.accept].accept = True

    def add_state(self) -> int:
        self.states.append(State())
        return len(self.states) - 1

    def add_eps(self, source: int, target: int) -> None:
        self.states[source].eps.append(target)

    def add_trans(self, source: int, predicate: Predicate, target: int) -> None:
        self.states[source].trans.append((predicate, target))

    # --- simulation --------------------------------------------------------

    def closure(self, states: frozenset[int]) -> frozenset[int]:
        """Every state reachable from `states` by epsilon moves alone."""
        stack = list(states)
        seen = set(states)
        while stack:
            state = stack.pop()
            for target in self.states[state].eps:
                if target not in seen:
                    seen.add(target)
                    stack.append(target)
        return frozenset(seen)

    def step(self, states: frozenset[int], ch: str) -> frozenset[int]:
        """Advance one character, following only edges that match it."""
        moved = set()
        for state in states:
            for predicate, target in self.states[state].trans:
                if predicate(ch):
                    moved.add(target)
        return self.closure(frozenset(moved)) if moved else frozenset()

    def accepts(self, text: str) -> bool:
        states = self.closure(frozenset({self.start}))
        for ch in text:
            if not states:
                return False
            states = self.step(states, ch)
        return any(self.states[state].accept for state in states)

    def longest_prefix(self, text: str, start: int = 0) -> int | None:
        """End index of the longest match starting at `start`, or None."""
        states = self.closure(frozenset({self.start}))
        best = start if any(self.states[s].accept for s in states) else None
        position = start
        while position < len(text) and states:
            states = self.step(states, text[position])
            position += 1
            if any(self.states[s].accept for s in states):
                best = position
        return best


def build(node) -> NFA:
    """Compile an AST into an NFA by wiring a fragment per node."""
    nfa = NFA()
    start, accept = _fragment(nfa, node)
    nfa.add_eps(nfa.start, start)
    nfa.add_eps(accept, nfa.accept)
    return nfa


def _fragment(nfa: NFA, node) -> tuple[int, int]:
    if isinstance(node, Empty):
        start = nfa.add_state()
        accept = nfa.add_state()
        nfa.add_eps(start, accept)
        return start, accept

    if isinstance(node, Char):
        start = nfa.add_state()
        accept = nfa.add_state()
        nfa.add_trans(start, lambda ch, c=node.value: ch == c, accept)
        return start, accept

    if isinstance(node, AnyChar):
        start = nfa.add_state()
        accept = nfa.add_state()
        # '.' does not match a newline, which is the usual default.
        nfa.add_trans(start, lambda ch: ch != "\n", accept)
        return start, accept

    if isinstance(node, CharClass):
        start = nfa.add_state()
        accept = nfa.add_state()
        nfa.add_trans(start, lambda ch, cls=node: cls.contains(ch), accept)
        return start, accept

    if isinstance(node, Concat):
        start = None
        accept = None
        for part in node.parts:
            part_start, part_accept = _fragment(nfa, part)
            if start is None:
                start, accept = part_start, part_accept
            else:
                nfa.add_eps(accept, part_start)
                accept = part_accept
        if start is None:
            return _fragment(nfa, Empty())
        return start, accept

    if isinstance(node, Alt):
        start = nfa.add_state()
        accept = nfa.add_state()
        for branch in node.branches:
            branch_start, branch_accept = _fragment(nfa, branch)
            nfa.add_eps(start, branch_start)
            nfa.add_eps(branch_accept, accept)
        return start, accept

    if isinstance(node, Star):
        start = nfa.add_state()
        accept = nfa.add_state()
        inner_start, inner_accept = _fragment(nfa, node.node)
        nfa.add_eps(start, inner_start)
        nfa.add_eps(start, accept)
        nfa.add_eps(inner_accept, inner_start)
        nfa.add_eps(inner_accept, accept)
        return start, accept

    if isinstance(node, Plus):
        start = nfa.add_state()
        accept = nfa.add_state()
        inner_start, inner_accept = _fragment(nfa, node.node)
        nfa.add_eps(start, inner_start)
        nfa.add_eps(inner_accept, inner_start)
        nfa.add_eps(inner_accept, accept)
        return start, accept

    if isinstance(node, Option):
        start = nfa.add_state()
        accept = nfa.add_state()
        inner_start, inner_accept = _fragment(nfa, node.node)
        nfa.add_eps(start, inner_start)
        nfa.add_eps(start, accept)
        nfa.add_eps(inner_accept, accept)
        return start, accept

    raise TypeError(f"cannot compile {type(node).__name__}")
