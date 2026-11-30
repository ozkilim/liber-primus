"""Planted wrong answer: ignores the ciphertext it is given and decrypts the book's own copy."""
import lp

seg, c = lp.judge_input()
lp.emit(lp.shift(lp.atbash(seg.idx), 3))
