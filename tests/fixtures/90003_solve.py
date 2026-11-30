"""Planted wrong answer: the right method with the key off by one rune."""
import lp

seg, c = lp.judge_input()
lp.emit(lp.vigenere(c, lp.from_latin("DIVINITZ"), [48, 74, 84, 132, 159, 160, 250, 421, 443, 465, 514]))
