"""Rebuild the judge's language model (data/model.json.gz) from public-domain English.

    python tools/build_model.py big.txt emerson.txt

Sources used for the committed model (sha256 in data/SOURCE.md):
  https://norvig.com/big.txt                              (Project Gutenberg books, concatenated)
  https://aleph.pglaf.org/2/9/4/2944/2944-0.txt           (Emerson, Essays: First Series)
The text is spelled the way the book spells (lp.from_latin), word breaks dropped, and counted as rune 4-grams
and 3-grams. The solved pages of the Liber Primus are deliberately NOT in the model: they are the held-out test
that calibrates the judge. Words seen at least 3 times form the vocabulary.
"""
import collections
import gzip
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lp  # noqa: E402

quad, tri, vocab = collections.Counter(), collections.Counter(), collections.Counter()
for path in sys.argv[1:]:
    text = open(path, encoding="utf8", errors="ignore").read()
    for para in re.split(r"\n\s*\n", text):
        words = [lp.from_latin(w) for w in re.findall(r"[A-Za-z]+", para)]
        words = [w for w in words if w]
        for w in words:
            vocab[lp.to_runes(w)] += 1
        s = [c for w in words for c in w]
        for i in range(len(s) - 3):
            quad[lp.to_runes(s[i:i + 4])] += 1
            tri[lp.to_runes(s[i:i + 3])] += 1
out = {"quad": dict(quad), "tri": dict(tri), "vocab": sorted(w for w, c in vocab.items() if c >= 3)}
os.makedirs("data", exist_ok=True)
with gzip.GzipFile("data/model.json.gz", "wb", mtime=0) as f:
    f.write(json.dumps(out, ensure_ascii=False, sort_keys=True).encode("utf8"))
print("quadgrams %d  trigrams %d  vocabulary %d  runes %d" % (len(quad), len(tri), len(out["vocab"]), sum(quad.values())))
