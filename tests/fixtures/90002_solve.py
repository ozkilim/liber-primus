"""Planted right answer for segments 4 (atbash, shift 3) and 5 (plain runes)."""
import lp

seg, c = lp.judge_input()
lp.emit(lp.shift(lp.atbash(c), 3) if seg.number != 5 else c)
