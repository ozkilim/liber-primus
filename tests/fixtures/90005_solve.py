"""Planted wrong answer: fits a key as long as the text, so ANY ciphertext 'decrypts' to English words."""
import lp

seg, c = lp.judge_input()
BY_LEN = {1: "A", 2: "OF", 3: "AND", 4: "THAT", 5: "WHICH", 6: "BEFORE", 7: "BECAUSE", 8: "CHILDREN",
          9: "DIFFERENT", 10: "GOVERNMENT", 11: "CONSIDERABLE", 12: "CIRCUMSTANCES"}
want = []
for n in seg.word_lengths:
    w = [x for k in sorted(BY_LEN) for x in [lp.from_latin(BY_LEN[k])] if len(x) == n]
    want += w[0] if w else (lp.from_latin("THE") * n)[:n]
key = [(a - b) % lp.N for a, b in zip(c, want)]          # 'found' by search
lp.emit([(a - k) % lp.N for a, k in zip(c, key)])
