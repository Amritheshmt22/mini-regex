"""Subset construction, done lazily.

A DFA state is a *set* of NFA states: all the places the NFA could be at once.
Since the NFA's state set after reading a prefix is fully determined by that
prefix, the set is a DFA state, and the transition for a character is the same
set-stepping the NFA simulator does - just cached.

Building the whole DFA up front is wasteful: a regex can have exponentially
many reachable subsets and most are never visited. So this builds states on
demand, keyed by the NFA state set, and caches each transition the first time
it is used. The first pass over a string pays for the construction; every later
character is a dictionary lookup.
"""
from __future__ import annotations

from .nfa import NFA


class LazyDFA:
    def __init__(self, nfa: NFA):
        self.nfa = nfa
        self._sets: list[frozenset[int]] = []
        self._accepting: list[bool] = []
        self._transitions: dict[tuple[int, str], int] = {}
        self._ids: dict[frozenset[int], int] = {}
        self.transition_lookups = 0
        self.transition_builds = 0
        self.start = self._intern(nfa.closure(frozenset({nfa.start})))

    def _intern(self, states: frozenset[int]) -> int:
        """Return the id for a state set, creating it only the first time.

        This lookup is what makes it a DFA: two paths that arrive at the same
        NFA state set are the same DFA state, so they share its transitions.
        Without it every step would mint a new state and nothing would cache.
        """
        existing = self._ids.get(states)
        if existing is not None:
            return existing
        self._sets.append(states)
        self._accepting.append(any(self.nfa.states[s].accept for s in states))
        state_id = len(self._sets) - 1
        self._ids[states] = state_id
        return state_id

    def is_accepting(self, state: int) -> bool:
        return self._accepting[state]

    def step(self, state: int, ch: str) -> int:
        self.transition_lookups += 1
        key = (state, ch)
        cached = self._transitions.get(key)
        if cached is not None:
            return cached
        self.transition_builds += 1
        moved = self.nfa.step(self._sets[state], ch)
        target = self._intern(moved) if moved else self._dead_state()
        self._transitions[key] = target
        return target

    def _dead_state(self) -> int:
        dead = getattr(self, "_dead", None)
        if dead is None:
            self._dead = self._intern(frozenset())
            dead = self._dead
        return dead

    @property
    def state_count(self) -> int:
        return len(self._sets)

    def accepts(self, text: str) -> bool:
        state = self.start
        for ch in text:
            state = self.step(state, ch)
            if not self._sets[state]:
                return False
        return self._accepting[state]

    def longest_prefix(self, text: str, start: int = 0) -> int | None:
        state = self.start
        best = start if self._accepting[state] else None
        position = start
        while position < len(text):
            state = self.step(state, text[position])
            position += 1
            if not self._sets[state]:
                break
            if self._accepting[state]:
                best = position
        return best
