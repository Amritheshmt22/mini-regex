# mini-regex

A regular expression engine in Python, built the way RE2 and grep are built:
parse the pattern, compile it to a Thompson NFA, then match by stepping a *set*
of states through the text - no backtracking, so no pathological cases. A lazy
DFA sits on top for speed. 39 tests, including 2,000+ random pattern/string
pairs cross-checked against Python's own `re`.

```
$ python3 -m miniregex "\d+" "order 42 shipped"
order 42 shipped  [6-8]

$ python3 examples/benchmark.py
text: 126658 characters

pattern                            nfa       dfa        re   matches
digits                          267.6ms     55.4ms      1.5ms   6667
email-ish                       604.1ms     85.9ms      1.5ms   1666
grouped alternation             296.4ms     49.3ms      2.6ms   1666
```

The DFA is 5-7x faster than NFA simulation, which is the point of the subset
construction. `re` is 30-180x faster again: it is a backtracking engine written
in C, and this is pure Python. The honest summary is that the DFA wins the
comparison that matters here (same answers, much less work) and loses to the
standard library, which is written in a faster language and does not scan every
start position.

## What it does

- **Syntax**: literals, `.`, `*`, `+`, `?`, `|`, groups `(...)`, classes
  `[a-z0-9_]`, negated classes `[^...]`, escapes `\d \w \s \D \W \S \n \t \r \\`,
  and the anchors `^` and `$` at the ends of the pattern.
- **API**: `miniregex.compile(pattern, engine="dfa")` giving `.fullmatch()`,
  `.search()` (returns a `(start, end)` span) and `.finditer()`; plus the
  module-level `fullmatch`, `search`, `finditer` helpers.
- **Two engines**: `engine="nfa"` steps a set of NFA states per character,
  `engine="dfa"` steps a lazily built DFA. Same language, same answers, very
  different cost.
- **CLI**: `python3 -m miniregex PATTERN TEXT...`, or read stdin to use it as a
  grep; `--count` prints just the number of matches.

## How it works

```
pattern ──parser──▶ AST ──Thompson──▶ NFA ──subset construction──▶ lazy DFA
                                      │                              │
                              step a set of states        step one state,
                              per character               cached transition
```

**Thompson construction.** Each AST node compiles to a fragment with one entry
and one exit state, and the fragments are wired together: concatenation links
one exit to the next entry, alternation adds a new entry with epsilon edges to
both branches, and `*` adds epsilon edges for "skip" and "repeat". There is no
global analysis - that composition is the whole trick, and it is why the code
has one small function per node type.

**Why there is no catastrophic backtracking.** A backtracking engine (like
Python's `re`) tries alternatives depth-first and can revisit the same position
exponentially many times: `(a+)+b` against a long run of `a`s is the classic
way to hang a regex engine. Here the machine is in a *set* of states at every
position, and the set has at most as many members as the pattern has states, so
the work is bounded by (text length × pattern size) no matter what the pattern
looks like. That is the real reason to build it this way.

**Subset construction, lazily.** A DFA state is a set of NFA states. Building
every reachable subset up front can be exponential in the pattern size and most
subsets are never visited, so `LazyDFA` interns sets on demand and caches each
`(state, character)` transition the first time it is used. After the first pass
a step is a dictionary lookup. The interning is what makes it a DFA at all: two
paths arriving at the same set are the same state and share its transitions.
(That detail was a real bug here - without the set→id map every step minted a
new state, nothing cached, and the "DFA" was slower than the NFA.)

**Leftmost-longest matching.** `search` tries each start position in order and,
at the first position that matches at all, keeps the longest match from there.
That is POSIX/RE2 behaviour. Python's `re` is leftmost-*first*: for `a|ab` on
`"ab"` this engine returns `(0, 2)` and `re` returns `(0, 1)`. The difference is
deliberate and there is a test that pins it.

## Key files

| File | What is inside |
| --- | --- |
| `miniregex/parser.py` | Recursive-descent parser and the AST node types, one function per precedence level. |
| `miniregex/nfa.py` | Thompson construction, epsilon closure, NFA simulation, `longest_prefix`. |
| `miniregex/dfa.py` | `LazyDFA`: subset construction with state interning and transition caching. |
| `miniregex/__init__.py` | `Regex` and the module-level helpers, plus anchor handling. |
| `miniregex/cli.py` | The command line front end. |
| `tests/test_parser.py` | 14 tests: precedence, groups, classes, escapes, error cases. |
| `tests/test_nfa.py` | 11 tests on the NFA directly. |
| `tests/test_dfa.py` | 5 tests, including DFA-vs-NFA agreement and that the cache actually hits. |
| `tests/test_against_re.py` | Differential tests: 2,000+ random pattern/string pairs against `re`. |
| `tests/test_cli.py` | 5 tests: exit codes, stdin, `--count`. |
| `examples/benchmark.py` | The comparison above. |

## How to run

Needs Python 3.10+. No dependencies.

```bash
python3 -m miniregex "\d+" "order 42 shipped"
python3 -m miniregex --count "[a-z]+" "one two three"
echo "one
two" | python3 -m miniregex "^t"

python3 -m unittest discover -s tests -t .
python3 examples/benchmark.py
```

## What I learned

- **Not backtracking is a design decision, not an optimisation.** Carrying a set
  of states makes the worst case predictable, which is why RE2 exists. The cost
  is that the engine cannot do backreferences, and the semantics become
  leftmost-longest instead of leftmost-first.
- **Interning is what makes subset construction work.** My first version built a
  new DFA state for every step, so the cache never hit and the "optimised"
  engine was slower than the simulator. A dict from state-set to id fixed it;
  the test asserting `lookups > builds` is what caught it.
- **Differential testing against `re` is worth more than any example list.**
  Random patterns over random short strings, 2,000+ comparisons, and only
  boolean questions so the two engines' different match choices do not muddy
  the result.
- **Anchors do not belong in the automaton.** `^` and `$` are about where a
  match may begin and end, so they are handled by the matcher and stripped
  before compilation - much simpler than encoding position in states.

## Limits and next steps

- No backreferences, no lookaround, no capture groups - an NFA/DFA engine cannot
  express them.
- `{n,m}` counted repetition is not implemented; only `*`, `+`, `?`.
- Anchors are supported only at the ends of the pattern, not per-branch.
- `search` scans every start position, which is O(n²) worst case; RE2 avoids it
  by running the DFA once and tracking the last accepting position.
- No Unicode character classes; `.` means "any character except newline".
- Next steps: `{n,m}` by expanding to copies, a single-pass search that tracks
  the last accept, and a compiled-DFA mode that writes the whole automaton out
  once so the first pass is not slower than later ones.

## AI assistance

Built with an AI pair programmer (Instinct) writing code, tests and this README
alongside me. The design decisions, the debugging (the interning bug above) and
running the tests and benchmark were done in the same session. Treat it as
AI-assisted work, not purely hand-written code.
