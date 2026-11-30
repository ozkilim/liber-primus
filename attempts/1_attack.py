"""Attempt 1: baseline. Known methods and known keys on every unsolved segment, with controls.

Families searched (each on the whole ciphertext, no clear-F handling):
  affine    p = a*c + b                              (a = +-1, b = 0..28; covers atbash and every shift,
                                                      before and after; 58 maps)
  vigenere  p = a*c + e*K_n + b                      (K = each distinct 4+ rune word of the solved plaintexts,
                                                      forward; e = +-1 add/subtract; a, b as above)
  stream    p = a*c + e*phi(prime_{o+n}) + b         (o = 0..2000 start offset; phi(prime) = prime - 1)
Pre- and post-shifts/atbash are all absorbed into (a, b): composing two affine maps around a Vigenere
stream gives exactly this family.

Scoring: a fast copy of lp_score.total_bits (checked against lp_score.bits below) picks the top candidates on the
first PREF runes; the top few are rescored on the whole text with lp_score.bits; word_hits is reported for the best.

Planted test: a solved plaintext (lp.known.solve(4), 778 runes) is encrypted with a random solved-word key and with
a stream at offset 1337; the same search must return it exactly.
Controls: the same search on two random rune shuffles of each unsolved segment.

Run:  PYTHONPATH=. python attempts/1_attack.py
"""
import heapq
import math
import multiprocessing as mp
import random

import lp
import lp_score
from lp import known

N = lp.N
N3, NN = N ** 3, N ** 2
SOLVED_NUMS = [1, 2, 3, 4, 5, 6, 7, 17, 18]
UNSOLVED = [8, 9, 10, 12, 13, 14, 15, 16]
OFFSETS = 2001            # stream start offsets 0..2000
PREF = 150                # runes used to shortlist candidates
TOP = 12                  # shortlist size per family
TAB = None


def build_tab():
    """Quadgram table: T[q0*29^3+q1*29^2+q2*29+q3] = log2 P(q3|q0q1q2) / (1/29), same formula as lp_score."""
    m = lp_score._model()
    al = lp_score.ALPHA
    tri = [0] * (N ** 3)
    for k, v in m["tri"].items():
        tri[k[0] * NN + k[1] * N + k[2]] = v
    quad = [0] * (N ** 4)
    for k, v in m["quad"].items():
        quad[k[0] * N3 + k[1] * NN + k[2] * N + k[3]] = v
    base = math.log(N, 2)
    return [math.log2((qc + al) / (tri[i // N] + al * N)) + base for i, qc in enumerate(quad)]


def tab():
    global TAB
    if TAB is None:
        TAB = build_tab()
    return TAB


def fscore(p, T):
    """Mean bits per rune, the same quantity as lp_score.bits."""
    return sum(T[w * N3 + x * NN + y * N + z] for w, x, y, z in zip(p, p[1:], p[2:], p[3:])) / (len(p) - 3)


def key_words():
    words, seen = [], set()
    for n in SOLVED_NUMS:
        seg = lp.segment(n)
        for w in seg.words(known.solve(n)):
            if len(w) >= 4 and w not in seen:
                seen.add(w)
                words.append((lp.to_latin(list(w)), list(w)))
    return words


KEYS = key_words()
PHI = [(p - 1) % N for p in lp.primes(OFFSETS + 4000)]     # phi(prime) = prime - 1


def keystream(fam, desc, n):
    if fam == "affine":
        return [0] * n
    if fam == "vigenere":
        L = dict(KEYS)[desc]
        return [L[i % len(L)] for i in range(n)]
    return PHI[desc:desc + n]


def candidates(fam, n):
    if fam == "affine":
        yield "none", None
    elif fam == "vigenere":
        for name, _ in KEYS:
            yield name, None
    else:
        for o in range(OFFSETS):
            yield o, None


def decrypt(c, K, e, a, b):
    return [(a * x + e * k + b) % N for x, k in zip(c, K)]


def search(c, seg_no):
    """Run every family on ciphertext c. Returns {family: result}."""
    T = tab()
    n = len(c)
    out = {}
    for fam in ("affine", "vigenere", "stream"):
        es = (1,) if fam == "affine" else (1, -1)
        heap, cnt = [], 0
        for desc, _ in candidates(fam, n):
            K = keystream(fam, desc, min(n, PREF))
            for e in es:
                Ke = K if e == 1 else [(-k) % N for k in K]
                for a in (1, -1):
                    base = [((a * x) + k) % N for x, k in zip(c[:PREF], Ke)]
                    for b in range(N):
                        p = [(v + b) % N for v in base]
                        s = fscore(p, T)
                        cnt += 1
                        item = (s, cnt, desc, e, a, b)
                        if len(heap) < TOP:
                            heapq.heappush(heap, item)
                        elif s > heap[0][0]:
                            heapq.heapreplace(heap, item)
        best = None
        for s, _, desc, e, a, b in heap:
            p = decrypt(c, keystream(fam, desc, n), e, a, b)
            bits = lp_score.bits(p)
            if best is None or bits > best["bits"]:
                best = {"bits": bits, "desc": desc, "e": e, "a": a, "b": b, "plain": p,
                        "tried": cnt}
        out[fam] = best
    seg = lp.segment(seg_no)
    for fam in out:
        out[fam]["word_hits"] = lp_score.word_hits(seg, out[fam]["plain"])
    return out


def job(args):
    label, c, seg_no = args
    return label, search(c, seg_no)


def name_of(fam, desc):
    if fam == "vigenere":
        return "key %s" % desc
    if fam == "stream":
        return "phi-stream offset %d" % desc
    return "no key"


def main():
    p0 = known.solve(4)
    rng = random.Random(20260)
    # planted: vigenere with a random solved-word key, and the phi stream from offset 1337
    kname, kidx = rng.choice(KEYS)
    K_v = [kidx[i % len(kidx)] for i in range(len(p0))]
    c_v = [(x + k) % N for x, k in zip(p0, K_v)]
    c_s = [(x + k) % N for x, k in zip(p0, PHI[1337:1337 + len(p0)])]
    jobs = [("planted_vig", c_v, 4), ("planted_stream", c_s, 4)]
    for s in UNSOLVED:
        seg = lp.segment(s)
        jobs.append(("seg%d" % s, list(seg.idx), s))
        for k in (0, 1):
            sh = list(seg.idx)
            random.Random(1000 * s + k).shuffle(sh)
            jobs.append(("shuf%d_%d" % (s, k), sh, s))
    print("keys: %d solved-words of 4+ runes; stream offsets: %d; families: affine, vigenere, stream"
          % (len(KEYS), OFFSETS))
    T = tab()
    sample = lp.segment(8).idx
    print("scorer check: fast %.4f  lp_score %.4f" % (fscore(sample, T), lp_score.bits(sample)))
    print("planted vigenere key: %s ; planted stream offset: 1337 ; plaintext: %d runes"
          % (kname, len(p0)))
    print("doublets planted vig: %d, planted stream: %d (chance %.1f)"
          % (sum(a == b for a, b in zip(c_v, c_v[1:])), sum(a == b for a, b in zip(c_s, c_s[1:])),
             (len(p0) - 1) / 29.0))

    with mp.Pool() as pool:
        res = dict(pool.map(job, jobs))

    rec_v = res["planted_vig"]["vigenere"]["plain"] == p0
    rec_s = res["planted_stream"]["stream"]["plain"] == p0
    print("\nPLANTED vigenere: recovered=%s  best=%s  bits=%.3f" % (rec_v, name_of("vigenere", res["planted_vig"]["vigenere"]["desc"]), res["planted_vig"]["vigenere"]["bits"]))
    print("PLANTED stream:   recovered=%s  best=%s  bits=%.3f" % (rec_s, name_of("stream", res["planted_stream"]["stream"]["desc"]), res["planted_stream"]["stream"]["bits"]))

    print("\nseg  family    real_bits  word_hits  best_key                 shuf_bits(max of 2)  shuf_word_hits")
    summary = {}
    for s in UNSOLVED:
        seg = lp.segment(s)
        c = list(seg.idx)
        doub = sum(a == b for a, b in zip(c, c[1:]))
        print("seg %d: %d runes, doublets %d (chance %.1f)" % (s, len(c), doub, (len(c) - 1) / 29.0))
        for fam in ("affine", "vigenere", "stream"):
            r = res["seg%d" % s][fam]
            shuf = [res["shuf%d_%d" % (s, k)][fam] for k in (0, 1)]
            sb = max(shuf, key=lambda q: q["bits"])
            print("       %-9s %8.3f   %6.3f   %-24s %8.3f   %6.3f   (%s)" % (
                fam, r["bits"], r["word_hits"], name_of(fam, r["desc"])[:24], sb["bits"], sb["word_hits"],
                name_of(fam, sb["desc"])))
            summary.setdefault(s, {})[fam] = (r["bits"], r["word_hits"])
    best_overall = max(((res["seg%d" % s][f]["bits"], s, f) for s in UNSOLVED for f in ("affine", "vigenere", "stream")))
    print("\nbest real bits over all segments and families: %.3f (segment %d, %s)" % best_overall)
    print("best shuffled bits over all: %.3f" % max(res["shuf%d_%d" % (s, k)][f]["bits"]
                                                    for s in UNSOLVED for k in (0, 1)
                                                    for f in ("affine", "vigenere", "stream")))


if __name__ == "__main__":
    main()
