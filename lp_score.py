"""English-in-runes scoring, shared by the judge and by workers' searches.

    import lp, lp_score
    lp_score.bits(idx)          # mean bits per rune gained over random (about 0 = noise, about 1.5+ = English)
    lp_score.total_bits(idx)    # the same, summed: how much evidence the text carries
    lp_score.word_hits(seg, idx)  # share of the segment's words (3+ runes) that are English words

The model is rune 4-grams from public-domain English (tools/build_model.py); the solved pages are not in it.
"""
import gzip
import json
import math
import os

import lp

_M = {}
ALPHA = 0.1


def _model():
    if not _M:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "model.json.gz")
        with gzip.open(path) as f:
            raw = json.loads(f.read().decode("utf8"))
        _M["quad"] = {tuple(lp.to_idx(k)): v for k, v in raw["quad"].items()}
        _M["tri"] = {tuple(lp.to_idx(k)): v for k, v in raw["tri"].items()}
        _M["vocab"] = set(tuple(lp.to_idx(w)) for w in raw["vocab"])
    return _M


def total_bits(idx):
    """Sum over runes of log2( P(rune | previous three) / (1/29) ). Positive = more English than chance."""
    m = _model()
    quad, tri, base = m["quad"], m["tri"], math.log(lp.N, 2)
    s = 0.0
    for i in range(3, len(idx)):
        q = tuple(idx[i - 3:i + 1])
        p = (quad.get(q, 0) + ALPHA) / (tri.get(q[:3], 0) + ALPHA * lp.N)
        s += math.log(p, 2) + base
    return s


def bits(idx):
    return total_bits(idx) / max(1, len(idx) - 3)


def word_hits(seg, idx, min_len=3):
    """Share of words of at least `min_len` runes that are in the vocabulary (needs a same-length plaintext)."""
    vocab = _model()["vocab"]
    ws = [w for w in seg.words(idx) if len(w) >= min_len]
    return sum(1 for w in ws if w in vocab) / float(len(ws)) if ws else 0.0


def is_word(word_idx):
    return tuple(word_idx) in _model()["vocab"]
