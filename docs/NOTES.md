# What is known

Two kinds of statement are kept apart here. **Measured** means computed from this repository's data (rerun it).
**Reported** means community lore written from memory when this repository was set up: treat it as a pointer,
check it before building on it, and correct this file's claims in your result notes when they are wrong.

## The solved segments (measured: `lp.known`, `judge.py --selftest`)

| Segment | Content | Method |
|---|---|---|
| 1 | A WARNING | atbash on the gematria (index i -> 28 - i) |
| 2 | WELCOME ... | Vigenere, key DIVINITY, subtract; 11 plaintext F runes are left in clear and use no key |
| 3 | SOME WISDOM, word list | plain runes; then a 3x3 number square |
| 4 | A KOAN (the master) | atbash then shift 3 |
| 5 | THE LOSS OF DIVINITY | plain runes |
| 6 | A KOAN (the I) | Vigenere, key FIRFUMFERENFE (CIRCUMFERENCE with C written F), 2 clear F |
| 7 | AN INSTRUCTION | plain runes; then a 5x5 number square |
| 17 | AN END, the hash | key stream phi(prime_n) = prime_n - 1, subtract; 1 clear F; the stream runs on across the hash lines |
| 18 | PARABLE | plain runes |

Things the solved pages teach about the author's habits:

* Keys are thematic words from the text itself (DIVINITY, CIRCUMFERENCE), or number-theoretic streams
  ("THE PRIMES ARE SACRED. THE TOTIENT FUNCTION IS SACRED").
* Sections open with a short title, then a clause break: A WARNING, WELCOME, SOME WISDOM, A KOAN, AN
  INSTRUCTION, AN END, PARABLE, KNOW THIS. Word lengths of the first words of an unsolved segment are a crib test.
* "Clear F": some plaintext F runes are not encrypted and do not advance the key. In an unsolved segment any
  ciphertext F may be one of these. This multiplies every stream hypothesis by a set of skip positions.
* Spelling is loose (WIDSOM, BELEIUE), so a correct reading need not be 100% dictionary words.

## The unsolved segments (measured)

| Segment | Runes | Pages | Words | IoC x29 | Doublets (expected by chance) |
|---|---|---|---|---|---|
| 8 | 729 | 3 | 160 | 0.99 | 4 (25.1) |
| 9 | 1145 | 5 | 259 | 1.00 | 6 (39.4) |
| 10 | 1729 | 7 | 385 | 1.00 | 9 (59.6) |
| 12 | 1894 | 8 | 439 | 1.00 | 10 (65.3) |
| 13 | 1021 | 4 | 227 | 0.99 | 11 (35.2) |
| 14 | 1524 | 7 | 352 | 0.99 | 13 (52.5) |
| 15 | 1589 | 7 | 357 | 1.00 | 12 (54.8) |
| 16 | 3316 | 15 | 747 | 1.00 | 21 (114.3) |

* **Flat.** The index of coincidence is 1.00: rune frequencies are uniform. No monoalphabetic or short-period
  substitution does that. English in runes has IoC about 1.8.
* **Too few doublets.** The same rune twice in a row happens about five times less often than chance, in every
  unsolved segment (86 in total where 446 are expected). The solved pages do not show this. Whatever the cipher
  is, it almost never maps to "same rune as the previous one". This is the best structural clue there is. Any
  proposed cipher should explain it; any test for a cipher family can use it as a first filter.
* Word lengths look like English word lengths (the breaks are in clear).
* Segment 16 carries 32 lines of two-character base-60-looking tokens in clear; segment 11 a 4x4 number square;
  segments 3 and 7 number squares whose rows are palindromic.

## Reported (from memory, unverified)

* Exhaustively tried by the community without success: Vigenere with dictionary keys and with every word of the
  solved text, forward and reversed, add and subtract, with atbash and shifts before and after; the prime and
  totient streams from many starting offsets; Fibonacci and other integer sequences as key streams; autokey
  with short primers; running keys from texts Cicada has used before (the Mabinogion, Agrippa, Blake, Liber AL,
  King James). The clear-F rule makes each of these less exhaustive than people assume.
* The doublet deficit has made people suspect an autokey-like or progressive cipher, or a deliberate
  post-processing step. Nobody has produced a mechanism that reproduces both the flat frequencies and the
  deficit *and* decrypts anything.
* Some of the page images carry hidden data recovered with outguess; the unsolved pages are said to carry none.
  The page images are not in this repository.
* The 2016 Cicada message said the book is still to be solved and warned against false paths.
* The hash on the AN END page: 512 bits; the function is not stated. The page it refers to has never been
  found. Candidates are onion pages, so brute force over content is hopeless; a `hash` win would have to come
  from decrypted text that names or contains the page.

## What a serious attack looks like

1. State the cipher family and its key space.
2. Plant: encrypt a solved segment's plaintext (`lp.known.solve(4)`, 778 runes) with a random key from that
   family. Show the attack recovers it. If the family is meant to explain the doublet deficit, show the planted
   ciphertext has the deficit too.
3. Run on the unsolved segments. Report the best score next to the score of the same search on shuffled runes.
4. Write the card. If step 2 failed, the verdict is `inconclusive`, not `dead`.
