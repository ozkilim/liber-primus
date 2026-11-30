"""lp: the Liber Primus toolkit (runes, the text, the classical ciphers Cicada is known to have used).

Everything works on *indices*: a rune is an int 0..28, its position in the Gematria Primus.

    import lp
    seg = lp.segment(8)                 # an unsolved segment
    seg.idx                             # [int, ...] the ciphertext runes, in reading order
    lp.to_latin(seg.idx)                # 'UEANGS...' transliteration (no word breaks)
    seg.show(plain_idx)                 # same-length index list -> Latin text with the book's word breaks
    lp.vigenere(seg.idx, lp.from_latin("DIVINITY"))

This package holds no English text and no language model on purpose: the judge copies it next to an attempt's
solve script and runs both in an empty directory. Scoring lives in `lp_score.py` at the repository root.
"""
import os
import re

RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ"
LATIN = ["F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J", "EO", "P", "X", "S", "T", "B", "E", "M",
         "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA"]
PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101,
          103, 107, 109]                    # the gematria value of each rune
N = 29
_R2I = {r: i for i, r in enumerate(RUNES)}

# Latin -> rune index. Longest match first. C/K and S/Z and U/V share a rune; Q is written C(W); IO = IA.
_L2I = {s: i for i, s in enumerate(LATIN)}
_L2I.update({"K": 5, "Z": 15, "V": 1, "IO": 27, "Q": 5})
_DIGRAPHS = ("TH", "EO", "NG", "OE", "AE", "IA", "IO", "EA")


def to_idx(runes):
    """Rune string -> indices (everything that is not one of the 29 runes is dropped)."""
    return [_R2I[c] for c in runes if c in _R2I]


def to_runes(idx):
    return "".join(RUNES[i % N] for i in idx)


def to_latin(idx):
    return "".join(LATIN[i % N] for i in idx)


def from_latin(text):
    """English/Latin text -> indices, the way Cicada spells: greedy digraphs, K=C, V=U, Z=S, QU=CW, IO=IA, ING=NG."""
    t = re.sub(r"[^A-Z]", "", text.upper()).replace("QU", "CW")
    out, i = [], 0
    while i < len(t):
        if t[i:i + 3] == "ING":          # the book spells ING with the single NG rune: THNGS, WARNNG
            out.append(21)
            i += 3
        elif t[i:i + 2] in _DIGRAPHS:
            out.append(_L2I[t[i:i + 2]])
            i += 2
        else:
            out.append(_L2I[t[i]])
            i += 1
    return out


def words_from_latin(text):
    """English text -> list of words, each a tuple of indices."""
    return [tuple(from_latin(w)) for w in re.findall(r"[A-Za-z']+", text) if from_latin(w)]


# ---------------------------------------------------------------- the text
_DATA = os.environ.get("LP_DATA") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "runes_master.txt")
_DELIMS = "-.&$§/%"

# Which of the 18 segments of the master transcription the community has read, and how.
# Segment numbers are positions in the file (split on '$'), 1-based; pages are the transcription's '%' pages.
SOLVED = {1: "atbash", 2: "vigenere DIVINITY, clear F at some places", 3: "plain runes", 4: "atbash then shift 3",
          5: "plain runes", 6: "vigenere FIRFUMFERENFE, clear F at some places", 7: "plain runes",
          17: "prime-totient stream: p = c - (prime_n - 1), clear F at some places", 18: "plain runes"}


class Segment(object):
    """One '$'-delimited segment of the book."""

    def __init__(self, number, raw):
        self.number = number
        self.raw = raw
        self.tokens = []                     # ('r', index) or ('d', delimiter char) or ('t', latin text)
        for line in raw.split("\n"):
            had_rune = any(c in _R2I for c in line)
            if not had_rune and re.search(r"[A-Za-z0-9]", line):
                self.tokens.append(("t", line.strip()))
                continue
            for c in line:
                if c in _R2I:
                    self.tokens.append(("r", _R2I[c]))
                elif c in _DELIMS:
                    self.tokens.append(("d", c))
        self.idx = [v for k, v in self.tokens if k == "r"]
        self.solved = number in SOLVED

    def __len__(self):
        return len(self.idx)

    @property
    def clear_text(self):
        """Latin/number lines that stand unencrypted in this segment (magic squares, the hash, ...)."""
        return [v for k, v in self.tokens if k == "t"]

    @property
    def word_lengths(self):
        """Lengths of the words in reading order (word breaks are given in clear in the book)."""
        return [len(w) for w in self.words(self.idx)]

    def words(self, idx):
        """Cut a same-length index list at this segment's word breaks -> list of tuples."""
        if len(idx) != len(self.idx):
            raise ValueError("need %d indices, got %d" % (len(self.idx), len(idx)))
        out, cur, it = [], [], iter(idx)
        for k, v in self.tokens:
            if k == "r":
                cur.append(next(it))
            elif k == "d" and v in "-.&$§%" and cur:      # '/' is only a line break: words run across it
                out.append(tuple(cur))
                cur = []
            elif k == "t" and cur:
                out.append(tuple(cur))
                cur = []
        if cur:
            out.append(tuple(cur))
        return out

    def show(self, idx=None):
        """Latin text with the book's word breaks ('.' ends a clause). Default: the ciphertext itself."""
        idx = self.idx if idx is None else idx
        if len(idx) != len(self.idx):
            return to_latin(idx)
        out, it = [], iter(idx)
        for k, v in self.tokens:
            if k == "r":
                out.append(LATIN[next(it) % N])
            elif k == "d" and v == "-":
                out.append(" ")
            elif k == "d" and v == ".":
                out.append(". ")
            elif k == "d" and v in "&%":
                out.append("\n")
            elif k == "t":
                out.append("\n[" + v + "]\n")
        return re.sub(r"\n+", "\n", "".join(out)).strip()

    def pages(self):
        """The segment's ciphertext cut at page breaks -> list of index lists."""
        out, cur = [], []
        for k, v in self.tokens:
            if k == "r":
                cur.append(v)
            elif k == "d" and v == "%" and cur:
                out.append(cur)
                cur = []
        if cur:
            out.append(cur)
        return out


def load(path=None):
    """All segments, as {number: Segment}."""
    with open(path or _DATA, encoding="utf8") as f:
        text = f.read()
    parts = text.split("$")
    parts[0] = ""                                    # the header that explains the delimiters
    parts[1] = parts[1].split("Page     : %", 1)[-1] if "Page     : %" in parts[1] else parts[1]
    return {i: Segment(i, p) for i, p in enumerate(parts) if i and any(c in _R2I for c in p)}


_CACHE = {}


def segment(number):
    if "all" not in _CACHE:
        _CACHE["all"] = load()
    return _CACHE["all"][number]


def segments():
    if "all" not in _CACHE:
        _CACHE["all"] = load()
    return [_CACHE["all"][k] for k in sorted(_CACHE["all"])]


def unsolved():
    return [s for s in segments() if not s.solved]


# ---------------------------------------------------------------- number helpers
def primes(count):
    """The first `count` primes."""
    out, n = [], 2
    while len(out) < count:
        if all(n % p for p in out if p * p <= n):
            out.append(n)
        n += 1
    return out


def phi(n):
    """Euler's totient."""
    result, m, p = n, n, 2
    while p * p <= m:
        if m % p == 0:
            while m % p == 0:
                m //= p
            result -= result // p
        p += 1
    if m > 1:
        result -= result // m
    return result


# ---------------------------------------------------------------- ciphers (all return plaintext indices)
def atbash(idx):
    return [N - 1 - c for c in idx]


def shift(idx, k):
    return [(c + k) % N for c in idx]


def stream(idx, key_at, clear=(), sign=-1):
    """General running-key decryption: p = c + sign*key_at(n), n counting only encrypted runes.

    `clear` is a set of positions (in idx) whose rune is not encrypted: it is copied and uses up no key. This is
    how the solved pages treat some F runes.
    """
    clear, out, n = set(clear), [], 0
    for pos, c in enumerate(idx):
        if pos in clear:
            out.append(c)
        else:
            out.append((c + sign * key_at(n)) % N)
            n += 1
    return out


def vigenere(idx, key, clear=(), sign=-1):
    """key: index list (use from_latin). p = c - key."""
    return stream(idx, lambda n: key[n % len(key)], clear, sign)


def totient_stream(idx, clear=(), sign=-1):
    """The method of the last solved page: key_n = phi(prime_n) = prime_n - 1."""
    ps = primes(len(idx) + 1)
    return stream(idx, lambda n: ps[n] - 1, clear, sign)


def clear_f_positions(idx, plain_guess):
    """Positions where the ciphertext rune is F and the given decryption does NOT also give F there.

    Helper for the 'clear F' quirk: decrypt once, see where a ciphertext F breaks the text, mark those clear.
    """
    return [i for i, (c, p) in enumerate(zip(idx, plain_guess)) if c == 0 and p != 0]


def ioc(idx):
    """Index of coincidence x 29 (1.0 = flat/random, about 1.8 = English in runes)."""
    n = len(idx)
    if n < 2:
        return 0.0
    cnt = [0] * N
    for c in idx:
        cnt[c] += 1
    return N * sum(c * (c - 1) for c in cnt) / float(n * (n - 1))


def emit(idx):
    """Print a plaintext the way the judge reads it (one line of runes)."""
    print(to_runes(idx))


def judge_input(argv=None):
    """For a solve script: -> (Segment, ciphertext indices the judge wants decrypted).

    The judge runs `python attempts/N_solve.py SEGMENT CIPHERFILE`. CIPHERFILE is usually the segment's own
    runes, but the judge also passes control ciphertexts, so decrypt what is in the file, not `segment().idx`.
    Run by hand without CIPHERFILE to decrypt the real segment.
    """
    import sys
    argv = sys.argv if argv is None else argv
    seg = segment(int(argv[1]))
    if len(argv) > 2:
        with open(argv[2], encoding="utf8") as f:
            return seg, to_idx(f.read())
    return seg, list(seg.idx)
