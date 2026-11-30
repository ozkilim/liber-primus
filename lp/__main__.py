"""python -m lp            table of segments
python -m lp 8          the ciphertext of segment 8 in Latin transliteration
python -m lp 4 solved   the reading of a solved segment"""
import sys

import lp
import lp.known as known

if len(sys.argv) == 1:
    print("seg  runes pages words  ioc   doublets(expected)  status")
    for s in lp.segments():
        c = s.idx
        d = sum(1 for a, b in zip(c, c[1:]) if a == b)
        print("%3d  %5d %5d %5d  %.2f  %4d (%5.1f)        %s" % (
            s.number, len(s), len(s.pages()), len(s.word_lengths), lp.ioc(c), d, (len(c) - 1) / 29.0,
            "solved: " + lp.SOLVED[s.number] if s.solved else "UNSOLVED"))
elif len(sys.argv) > 2:
    print(known.text(int(sys.argv[1])))
else:
    print(lp.segment(int(sys.argv[1])).show())
