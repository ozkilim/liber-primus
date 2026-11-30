"""Attempt 2: difference statistics of neighbouring runes. Where does the doublet deficit come from?

Real-text part (unsolved segments 8, 9, 10, 12, 13, 14, 15, 16; pooled and per segment):
  * lag-1 difference histogram h[d] of (c[n+1] - c[n]) mod 29 over every usable consecutive pair; z_d against
    uniform; whether the deficit sits at d = 0 or is spread over other small differences (max |z| over d != 0);
  * same-rune counts at lags 2..30 (c[n+L] == c[n]); max |z| over the lags;
  * doublet ratio (same rune at lag 1, observed / expected) split by boundary type: inside a word, across a word
    break ('-', '.'), across a line break ('/', '&'), across a page break ('%'), and by third of the page;
  * controls: every statistic is recomputed on CONTROLS random shuffles of each segment's runes, with the
    boundary structure (which pairs are word/line/page neighbours) kept fixed.

Family part (planted test, and the family table):
  Plaintext = lp.known.solve(4) (778 runes, English). Each family encrypts it with a random key:
    stream_uniform   c = p + k_n, k_n uniform 0..28 i.i.d.
    stream_nonzero   c = p + k_n, k_n uniform 1..28 i.i.d.
    vigenere20       c = p + K, K a random uniform 20-rune key, repeated
    autokey_pt       c = p + k_n, k = 5 random primer runes, then k_n = p_(n-5)
    autokey_ct       c = p + k_n, k = 5 random primer runes, then k_n = c_(n-5)
    progressive      c = p + (a*n + b) mod 29, a in 1..28
    totient          c = p + (prime_(o+n) - 1) mod 29, o random in 0..2000 (the solved segment 17 stream)
    norepeat_exact   c = p + k_n, k_n chosen so that c_n != c_(n-1) (never a doublet)
    norepeat_0.2     as norepeat_exact, but a repeat is kept with probability 0.2 (doublet ratio about 0.2)
  Detector: doublet ratio of the ciphertext against 300 shuffles of that ciphertext. Flagged if the ratio is at or
  below the 1% quantile of the shuffles. Planted test passes if the detector flags the two norepeat families
  (their deficit is by construction) and no other family, in at least 90% and at most 10% of trials.

Scoring: no decryption is attempted here. The statistics are computed on the raw ciphertext, so clear F does not
enter (a clear F is an ordinary F in these counts).

Run:  PYTHONPATH=. python attempts/2_attack.py
"""
import math
import random

import lp
from lp import known

N = lp.N
UNSOLVED = [8, 9, 10, 12, 13, 14, 15, 16]
CONTROLS = 1000
PLANT_TRIALS = 20
PLANT_CONTROLS = 300
LAGS = range(2, 31)
CLASSES = ("word", "line", "page", "none")
SEED = 20260


def classify(pend):
    """Type of the boundary between two consecutive runes, from the delimiters seen between them."""
    if "%" in pend:
        return "page"
    if "&" in pend or "/" in pend:
        return "line"
    if pend & set("-.$§"):
        return "word"
    return "none"


def pair_info(seg):
    """One entry per consecutive rune pair: (boundary class, third of the page 0..2) or None if clear text sits
    between the two runes (such pairs are dropped)."""
    bins = []
    for pg in seg.pages():
        bins += [j * 3 // len(pg) for j in range(len(pg))]
    assert len(bins) == len(seg.idx)
    info, pend, skip, n = [], set(), False, 0
    for kind, v in seg.tokens:
        if kind == "r":
            if n > 0:
                info.append(None if skip else (classify(pend), bins[n - 1]))
            pend, skip, n = set(), False, n + 1
        elif kind == "d":
            pend.add(v)
        else:
            skip = True
    return info


def raw_counts(idx, info):
    """Counts for one ciphertext. Pooling = adding these dicts."""
    hist = [0] * N
    dbl = {c: [0, 0] for c in CLASSES}
    third = [[0, 0] for _ in range(3)]
    pairs = 0
    for i, x in enumerate(info):
        if x is None:
            continue
        cl, th = x
        d = (idx[i + 1] - idx[i]) % N
        hist[d] += 1
        pairs += 1
        dbl[cl][0] += 1
        if d == 0:
            dbl[cl][1] += 1
        if cl != "page":
            third[th][0] += 1
            if d == 0:
                third[th][1] += 1
    lag = {L: sum(1 for a, b in zip(idx, idx[L:]) if a == b) for L in LAGS}
    lagpairs = {L: len(idx) - L for L in LAGS}
    return {"pairs": pairs, "hist": hist, "dbl": dbl, "third": third, "lag": lag, "lagpairs": lagpairs}


def merge(raws):
    out = {"pairs": 0, "hist": [0] * N, "dbl": {c: [0, 0] for c in CLASSES},
           "third": [[0, 0] for _ in range(3)], "lag": {L: 0 for L in LAGS}, "lagpairs": {L: 0 for L in LAGS}}
    for r in raws:
        out["pairs"] += r["pairs"]
        for d in range(N):
            out["hist"][d] += r["hist"][d]
        for c in CLASSES:
            out["dbl"][c][0] += r["dbl"][c][0]
            out["dbl"][c][1] += r["dbl"][c][1]
        for t in range(3):
            out["third"][t][0] += r["third"][t][0]
            out["third"][t][1] += r["third"][t][1]
        for L in LAGS:
            out["lag"][L] += r["lag"][L]
            out["lagpairs"][L] += r["lagpairs"][L]
    return out


def ratio(k):
    """Doublet ratio of one class: doublets / (pairs / 29). 1.0 = chance."""
    return (k[1] * N / float(k[0])) if k[0] else float("nan")


def summarize(s):
    """Named statistics. R_* are doublet ratios (1.0 = chance); z_* are standard scores."""
    E = s["pairs"] / float(N)
    sd = math.sqrt(E * (1 - 1.0 / N)) if E else 1.0
    z = [(h - E) / sd for h in s["hist"]]
    out = {
        "R_all": s["hist"][0] / E if E else float("nan"),
        "z_d0": z[0],
        "max_abs_z_d_nonzero": max(abs(z[d]) for d in range(1, N)),
        "chi2_29_cells": sum(v * v for v in z),
    }
    lag_z = []
    for L in LAGS:
        El = s["lagpairs"][L] / float(N)
        lag_z.append((s["lag"][L] - El) / math.sqrt(El * (1 - 1.0 / N)))
    out["max_abs_z_lag_2_30"] = max(abs(v) for v in lag_z)
    for c in CLASSES:
        out["R_" + c] = ratio(s["dbl"][c])
    for t in range(3):
        out["R_third%d" % t] = ratio(s["third"][t])
    out["R_none_over_word"] = out["R_none"] / out["R_word"] if out["R_word"] else float("nan")
    return out, z, lag_z


def doublet_ratio(idx):
    """Planted-test statistic: same rune at lag 1, observed / (n-1)/29."""
    d = sum(1 for a, b in zip(idx, idx[1:]) if a == b)
    return d / ((len(idx) - 1) / float(N))


def diff_zmax(idx):
    """Largest |z| over the lag-1 differences d != 0: is the deficit confined to d = 0 or is the histogram bent?"""
    E = (len(idx) - 1) / float(N)
    h = [0] * N
    for a, b in zip(idx, idx[1:]):
        h[(b - a) % N] += 1
    sd = math.sqrt(E * (1 - 1.0 / N))
    return max(abs(h[d] - E) / sd for d in range(1, N))


def ioc29(idx):
    n = len(idx)
    cnt = [0] * N
    for c in idx:
        cnt[c] += 1
    return N * sum(f * (f - 1) for f in cnt) / float(n * (n - 1))


# ---------------------------------------------------------------- families


def enc_stream_uniform(p, rng):
    return [(x + rng.randrange(N)) % N for x in p]


def enc_stream_nonzero(p, rng):
    return [(x + rng.randrange(1, N)) % N for x in p]


def enc_vigenere20(p, rng):
    key = [rng.randrange(N) for _ in range(20)]
    return [(x + key[i % 20]) % N for i, x in enumerate(p)]


def enc_autokey_pt(p, rng):
    k = [rng.randrange(N) for _ in range(5)]
    out = []
    for i, x in enumerate(p):
        ki = k[i] if i < 5 else p[i - 5]
        out.append((x + ki) % N)
    return out


def enc_autokey_ct(p, rng):
    k = [rng.randrange(N) for _ in range(5)]
    out = []
    for i, x in enumerate(p):
        ki = k[i] if i < 5 else out[i - 5]
        out.append((x + ki) % N)
    return out


def enc_progressive(p, rng):
    a, b = rng.randrange(1, N), rng.randrange(N)
    return [(x + a * i + b) % N for i, x in enumerate(p)]


def enc_totient(p, rng):
    o = rng.randrange(2001)
    ps = lp.primes(o + len(p) + 1)
    return [(x + ps[o + i] - 1) % N for i, x in enumerate(p)]


def make_norepeat(accept_repeat):
    def enc(p, rng):
        out, prev = [], None
        for x in p:
            while True:
                c = (x + rng.randrange(N)) % N
                if prev is None or c != prev or rng.random() < accept_repeat:
                    break
            out.append(c)
            prev = c
        return out
    return enc


FAMILIES = [
    ("stream_uniform", enc_stream_uniform, False),
    ("stream_nonzero", enc_stream_nonzero, False),
    ("vigenere20", enc_vigenere20, False),
    ("autokey_pt", enc_autokey_pt, False),
    ("autokey_ct", enc_autokey_ct, False),
    ("progressive", enc_progressive, False),
    ("totient", enc_totient, False),
    ("norepeat_exact", make_norepeat(0.0), True),
    ("norepeat_0.2", make_norepeat(0.2), True),
]


def quantile_low(vals, x):
    """Fraction of control values at or below x."""
    return sum(1 for v in vals if v <= x) / float(len(vals))


def main():
    rng = random.Random(SEED)
    segs = {n: lp.segment(n) for n in UNSOLVED}
    infos = {n: pair_info(segs[n]) for n in UNSOLVED}
    idxs = {n: segs[n].idx for n in UNSOLVED}

    # ---- real text
    real_raw = {n: raw_counts(idxs[n], infos[n]) for n in UNSOLVED}
    real, z_real, lagz_real = summarize(merge(real_raw.values()))
    print("== Real text, pooled over segments %s ==" % UNSOLVED)
    total = sum(len(idxs[n]) for n in UNSOLVED)
    pairs = sum(r["pairs"] for r in real_raw.values())
    doublets = sum(r["hist"][0] for r in real_raw.values())
    print("runes %d, usable pairs %d, doublets %d (expected %.1f), IoC x29 %.3f" % (
        total, pairs, doublets, pairs / float(N),
        sum(ioc29(idxs[n]) * len(idxs[n]) for n in UNSOLVED) / float(total)))
    print("z by difference d (lag 1), d=0..28:")
    print(" ".join("%d:%+.1f" % (d, z_real[d]) for d in range(N)))

    # ---- controls: shuffle each segment's runes, keep its boundary structure
    ctrl = {k: [] for k in real}
    ctrl_seg = {n: [] for n in UNSOLVED}
    for _ in range(CONTROLS):
        raws = []
        for n in UNSOLVED:
            sh = list(idxs[n])
            rng.shuffle(sh)
            r = raw_counts(sh, infos[n])
            raws.append(r)
            ctrl_seg[n].append(summarize(r)[0]["R_all"])
        s, _, _ = summarize(merge(raws))
        for k in s:
            ctrl[k].append(s[k])

    print("\n== Statistic: real vs %d shuffles (pooled). p_low / p_high: share of controls at or below / above real ==" % CONTROLS)
    print("%-24s %9s %9s %9s %9s %9s  %s" % ("statistic", "real", "ctrl mean", "ctrl 1%", "ctrl 99%", "p_low/p_hi", "beyond"))
    beyond = []
    for k in real:
        cv = [v for v in ctrl[k] if not (isinstance(v, float) and math.isnan(v))]
        if not cv:
            continue
        s_cv = sorted(cv)
        m = sum(cv) / len(cv)
        q1, q99 = s_cv[int(0.01 * len(s_cv))], s_cv[int(0.99 * len(s_cv))]
        plo = quantile_low(cv, real[k])
        phi = sum(1 for v in cv if v >= real[k]) / float(len(cv))
        flag = "yes" if (plo <= 0.001 or phi <= 0.001) else "no"
        if flag == "yes":
            beyond.append(k)
        print("%-24s %9.3f %9.3f %9.3f %9.3f %4.3f/%4.3f  %s" % (
            k, real[k], m, q1, q99, plo, phi, flag))

    print("\n== Per segment: doublet ratio (1.0 = chance) against that segment's own shuffles ==")
    for n in UNSOLVED:
        r = summarize(real_raw[n])[0]["R_all"]
        cv = ctrl_seg[n]
        print("segment %2d  R %.3f  ctrl mean %.3f  p_low %.3f  doublets %d (expected %.1f)" % (
            n, r, sum(cv) / len(cv), quantile_low(cv, r), real_raw[n]["hist"][0],
            real_raw[n]["pairs"] / float(N)))

    # ---- planted test and family table (on solved segment 4, 778 runes)
    print("\n== Families: planted on known.solve(4) (%d runes), %d trials each. Detector: doublet ratio at or below the "
          "1%% quantile of %d shuffles AND flat differences d != 0 (max|z| within the shuffles' 99%%) ==" % (
              len(known.solve(4)), PLANT_TRIALS, PLANT_CONTROLS))
    plain = known.solve(4)
    print("%-16s %8s %8s %8s %8s  %s" % ("family", "R mean", "IoC x29", "max|z|d", "signature%", "expected"))
    passed = True
    for name, enc, deficit in FAMILIES:
        rs, ios, zs, hits = [], [], [], 0
        for _ in range(PLANT_TRIALS):
            c = enc(plain, rng)
            r = doublet_ratio(c)
            z = diff_zmax(c)
            rs.append(r)
            ios.append(ioc29(c))
            zs.append(z)
            sh_r, sh_z = [], []
            for _ in range(PLANT_CONTROLS):
                sc = list(c)
                rng.shuffle(sc)
                sh_r.append(doublet_ratio(sc))
                sh_z.append(diff_zmax(sc))
            deficit_seen = quantile_low(sh_r, r) <= 0.01
            flat_seen = z <= sorted(sh_z)[int(0.99 * len(sh_z))]
            if deficit_seen and flat_seen:
                hits += 1
        rate = hits / float(PLANT_TRIALS)
        ok = (rate >= 0.9) if deficit else (rate <= 0.1)
        passed = passed and ok
        print("%-16s %8.3f %8.3f %8.2f %7.0f%%  %s %s" % (
            name, sum(rs) / len(rs), sum(ios) / len(ios), sum(zs) / len(zs), 100 * rate,
            "signature" if deficit else "no signature", "" if ok else "<- MISMATCH"))

    print("\nPlanted test (detector flags exactly the families with a deficit): %s" % ("PASS" if passed else "FAIL"))
    print("Real text: statistics beyond all %d controls: %s" % (CONTROLS, ", ".join(beyond) if beyond else "none"))


if __name__ == "__main__":
    main()
