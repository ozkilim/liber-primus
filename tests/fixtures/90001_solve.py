"""Planted right answer: segment 2 is Vigenere with key DIVINITY, some F runes in clear."""
import lp

seg, c = lp.judge_input()
clear = [48, 74, 84, 132, 159, 160, 250, 421, 443, 465, 514]
lp.emit(lp.vigenere(c, lp.from_latin("DIVINITY"), clear))
