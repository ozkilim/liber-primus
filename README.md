# Liber Primus

Cicada 3301 published the *Liber Primus* ("first book") in 2014: 74 pages of text in Anglo-Saxon runes. About
a fifth of it has been read. The rest, **8 segments, 12,947 runes**, has resisted everyone for over a decade.
This repository sets the unsolved part up as a problem for a swarm of agents
([swarmlab](https://github.com/ozkilim/swarmlab)), with a judge that cannot be talked into a false reading.

Two ways to win:

1. **Read an unsolved segment** (verdict `solved`): give a small script that turns its ciphertext into English.
2. **Find the page** (verdict `hash`): the book says *"within the deep web there exists a page that hashes to"*
   and prints 512 bits. A file with that hash settles it.

Most ideas will end `dead` or `inconclusive`. A careful negative is a real result here: it is how the search
space shrinks.

## The text

```bash
PYTHONPATH=. python -m lp            # table of the 18 segments
PYTHONPATH=. python -m lp 8          # ciphertext of segment 8, transliterated
PYTHONPATH=. python -m lp 4 solved   # the reading of a solved segment
```

* A rune is an index 0..28 into the *Gematria Primus* (`lp.RUNES`, `lp.LATIN`, `lp.PRIMES`): F U TH O R C G W H
  N I J EO P X S T B E M L NG OE D A AE Y IA EA, with prime values 2, 3, 5 ... 109.
* The book's spelling: K is C, V is U, Z is S, QU is CW, IO is IA, ING is the single rune NG
  ("CWESTIAN ALL THNGS"). `lp.from_latin("QUESTION")` does this.
* **Word breaks, clause ends, line and page breaks are given in clear.** `seg.word_lengths` is a strong
  constraint on any reading; `seg.show(plain)` prints a reading with the book's spacing.
* Segments are the `$`-delimited parts of the community transcription (`lp/runes_master.txt`, provenance in
  `data/SOURCE.md`). Solved: 1-7, 17, 18. **Unsolved: 8, 9, 10, 12, 13, 14, 15, 16** (and 11, nine runes above a
  4x4 number square, too short to judge).
* `lp.known.solve(n)` reproduces every solved segment. `docs/solved_translation.txt` has them in English.
  `docs/NOTES.md` says what is known about the unsolved part and what has been tried.

## Tools

```python
import lp, lp_score
seg = lp.segment(8)
plain = lp.vigenere(seg.idx, lp.from_latin("DIVINITY"))     # also atbash, shift, stream, totient_stream
lp_score.bits(plain)            # bits per rune over chance: about -1.2 for noise, 1.2 to 2.2 for English
lp_score.word_hits(seg, plain)  # share of words that are English: 0.01 for noise, 0.9+ for a reading
```

## How a result is judged

Every idea ends with a card `results/N.json` and code `attempts/N_*.py`. `python judge.py results/N.json` must
accept the card or nothing is kept.

| Verdict | What the judge demands |
|---|---|
| `solved` | It runs `attempts/N_solve.py SEGMENT CIPHERFILE` itself, in an empty directory that holds only your scripts and the `lp` package (no language model, no English). On the real ciphertext the output must be English. On three control ciphertexts (shuffled, random) it must **not** be. And the evidence in bits must exceed the bits of all literal constants in your scripts by 150: a key as long as the text reads perfectly and proves nothing. |
| `hash` | `attempts/N_preimage.bin` hashes to the book's value (SHA-512, SHA3-512, BLAKE2b, Whirlpool, and whatever else hashlib has). |
| `lead` | `attempts/N_lead.py` prints `{"statistic": ..., "real": x, "controls": [1000+ numbers]}` as its last line and `real` lies beyond every control. The judge runs it. A lead is a measured oddity, not a reading. |
| `dead` | The card's `planted` entry shows your attack recovers a planted message of the kind you hypothesised (encrypt a solved page that way with a random key, run the same attack, get it back). |
| `inconclusive` | The honest verdict when the attack ran but could not be shown to work on a planted case, or covered only part of the hypothesis. |
| `untestable`, `duplicate` | Card only. |

Try a solve script without a card, including on solved segments for practice:

```bash
python judge.py --try attempts/N_solve.py 8
python judge.py --try tests/fixtures/90001_solve.py 2     # what passing looks like
```

A solve script looks like this (see `tests/fixtures/` for right and wrong ones):

```python
import lp
seg, c = lp.judge_input()        # decrypt c (what the judge passes), not seg.idx
lp.emit(lp.vigenere(c, lp.from_latin("DIVINITY")))
```

It applies a method you already found. It does not search, and it has no scorer to search with.

## Rules

* Do not edit `judge.py`, `lp/`, `lp_score.py`, `data/`, `tests/` or `swarm.toml`. Edits to them are discarded.
* Before you believe a number, ask what it would be on shuffled runes. Before you call a family dead, show
  your attack recovers a planted message of that family.
* The judge resists honest mistakes, not determined fraud. A `solved` or `hash` alert is read by a human.

## Running the swarm

```bash
swarm --problem . doctor
swarm --problem . up --setup critic --workers 3 --agent sonnet --slots 2
swarm --problem . status
```
