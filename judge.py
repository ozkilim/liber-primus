"""The protected judge for the Liber Primus. Workers cannot edit this file (it is not in their allowed files).

  python judge.py results/N.json        check a result card; non-zero exit = the card is refused
  python judge.py --try attempts/N_solve.py SEG   what the judge would say about a solve script (no card needed;
                                        solved segments are allowed here, for practice)
  python judge.py --hash FILE           is FILE the page whose hash is printed on the "AN END" page?
  python judge.py --selftest            planted tests of the judge itself

What each verdict has to survive
--------------------------------
solved   The judge copies attempts/N_*.py and the `lp` package into an empty directory (no language model, no
         English text there) and runs `python N_solve.py SEG CIPHERFILE` itself, four times:
           1. on the real ciphertext of the claimed segment: the output must be English
              (>= 1.0 bits/rune over chance; and, when it has the ciphertext's length, >= 50% real words);
           2. on three control ciphertexts (the same runes shuffled, twice, and random runes): the output must
              NOT be English (< 0.5 bits/rune). A method that makes English out of anything has found nothing.
         And the evidence must outweigh the freedom the script had: total bits gained must exceed the bits of
         every literal constant in the script (keys, tables, position lists) by 150. A key as long as the text
         always "works"; this is what refuses it.
hash     The file hashes (SHA-512, SHA3-512, BLAKE2b, Whirlpool, ...) to the 512-bit value in the book.
lead     attempts/N_lead.py prints, as its last line, {"statistic","real","controls":[>=1000 numbers]} and the
         real value lies strictly beyond every control. The judge runs it. A lead is a measured oddity, not a
         reading; it goes on the board for a human.
dead     The card's `planted` entry says the attack recovered a planted message of the hypothesised kind.
         Without that, the honest verdict is `inconclusive`.
"""
import ast
import hashlib
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import lp  # noqa: E402
import lp_score  # noqa: E402

MIN_RUNES = 300          # a claim needs this much text; shorter segments cannot carry enough evidence
ENGLISH = 1.0            # bits/rune: solved pages score 1.2-2.2, wrong decryptions about -1.2
NOISE = 0.5              # a control output above this means the method manufactures English
WORDS = 0.5              # share of 3+ rune words that are English (solved pages: 0.9+, noise: 0.01)
MARGIN = 150             # bits by which evidence must exceed the script's literal constants
TIMEOUT = 180            # seconds per run of a solve script
LEAD_CONTROLS = 1000

BOOK_HASH = ("36367763ab73783c7af284446c59466b4cd653239a311cb7116d4618dee09a8425"
             "893dc7500b464fdaf1672d7bef5e891c6e2274568926a49fb4f45132c2a8b4")
HASHES = ["sha512", "sha3_512", "blake2b", "whirlpool"]


class Refused(Exception):
    pass


# ------------------------------------------------------------------ pieces
def literal_bits(paths):
    """Bits of freedom in the scripts' literal constants: 8 per character of a string, log2 per number."""
    total = 0.0
    for p in paths:
        with open(p, encoding="utf8") as f:
            tree = ast.parse(f.read())
        doc = set()
        for node in ast.walk(tree):                      # docstrings are free
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body:
                first = node.body[0]
                if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant):
                    doc.add(id(first.value))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Constant) or id(node) in doc:
                continue
            v = node.value
            if isinstance(v, bool) or v is None:
                total += 1
            elif isinstance(v, (bytes, str)):
                total += 8 * len(v)
            elif isinstance(v, int):
                total += math.log(abs(v) + 2, 2) + 1
            elif isinstance(v, float):
                total += 32
            else:
                total += 64
    return total


def scripts_of(solve_path):
    """All attempts/N_*.py files that belong to the same idea as solve_path."""
    d, name = os.path.split(os.path.abspath(solve_path))
    prefix = name.split("_", 1)[0] + "_"
    return sorted(os.path.join(d, f) for f in os.listdir(d) if f.startswith(prefix) and f.endswith(".py"))


def run_solver(sandbox, script_name, seg_number, cipher_idx):
    """Run the solve script on one ciphertext inside the sandbox -> plaintext indices (or Refused)."""
    cpath = os.path.join(sandbox, "cipher.txt")
    with open(cpath, "w", encoding="utf8") as f:
        f.write(lp.to_runes(cipher_idx) + "\n")
    env = {"PATH": os.environ.get("PATH", ""), "PYTHONPATH": sandbox, "PYTHONIOENCODING": "utf8",
           "HOME": sandbox, "LANG": "en_US.UTF-8"}
    try:
        r = subprocess.run([sys.executable, script_name, str(seg_number), cpath], cwd=sandbox, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        raise Refused("solve script ran longer than %d s; it must apply a found method, not search" % TIMEOUT)
    if r.returncode != 0:
        raise Refused("solve script failed: %s" % r.stderr.decode("utf8", "replace")[-400:])
    lines = [ln for ln in r.stdout.decode("utf8", "replace").splitlines() if lp.to_idx(ln)]
    if not lines:
        raise Refused("solve script printed no runes (print the plaintext with lp.emit)")
    return lp.to_idx(lines[-1])


def check_solver(solve_path, seg_number, allow_solved=False, quiet=False):
    """The whole 'solved' test for one segment. Returns a report dict; raises Refused."""
    seg = lp.segment(seg_number)
    if seg.solved and not allow_solved:
        raise Refused("segment %d is already solved; a claim must be about an unsolved segment" % seg_number)
    if len(seg) < MIN_RUNES and not allow_solved:
        raise Refused("segment %d has only %d runes; too short to judge" % (seg_number, len(seg)))
    files = scripts_of(solve_path)
    sandbox = tempfile.mkdtemp(prefix="lpjudge_")
    try:
        shutil.copytree(os.path.join(ROOT, "lp"), os.path.join(sandbox, "lp"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        for f in files:
            shutil.copy(f, sandbox)
        name = os.path.basename(solve_path)
        plain = run_solver(sandbox, name, seg_number, seg.idx)
        n = len(seg)
        if not (0.5 * n <= len(plain) <= 1.5 * n):
            raise Refused("plaintext has %d runes for a ciphertext of %d" % (len(plain), n))
        b, tot = lp_score.bits(plain), lp_score.total_bits(plain)
        hits = lp_score.word_hits(seg, plain) if len(plain) == n else None
        report = {"segment": seg_number, "runes": n, "bits_per_rune": round(b, 3), "total_bits": round(tot, 1),
                  "word_hits": None if hits is None else round(hits, 3)}
        if b < ENGLISH:
            raise Refused("output is not English: %.2f bits/rune (need %.1f; noise is about -1.2)" % (b, ENGLISH))
        if hits is not None and hits < WORDS:
            raise Refused("only %.0f%% of the words are English words (need %.0f%%)" % (100 * hits, 100 * WORDS))
        rng = random.Random(3301 + seg_number)
        controls = []
        for kind in ("shuffle", "shuffle", "random"):
            c = list(seg.idx)
            if kind == "shuffle":
                rng.shuffle(c)
            else:
                c = [rng.randrange(lp.N) for _ in c]
            out = run_solver(sandbox, name, seg_number, c)
            cb = lp_score.bits(out)
            controls.append(round(cb, 3))
            if cb >= NOISE:
                raise Refused("control failed: fed a %s ciphertext the script still printed English-like text "
                              "(%.2f bits/rune). It must decrypt the runes in CIPHERFILE with a fixed method; "
                              "a method that turns anything into English has found nothing." % (kind, cb))
        report["controls"] = controls
        lit = literal_bits(files)
        report["literal_bits"] = round(lit, 1)
        if tot < lit + MARGIN:
            raise Refused("evidence %.0f bits does not outweigh the script's constants (%.0f bits + %d margin): "
                          "the key is too large for the text it explains" % (tot, lit, MARGIN))
        report["latin"] = seg.show(plain)[:600] if len(plain) == n else lp.to_latin(plain)[:600]
        return report
    finally:
        shutil.rmtree(sandbox, ignore_errors=True)


def hash_matches(data):
    """Name of the hash function under which `data` is the book's page, or None."""
    for h in HASHES + sorted(set(hashlib.algorithms_available) - set(HASHES)):
        try:
            d = hashlib.new(h, data)
            hexd = d.hexdigest(64) if h.startswith("shake") else d.hexdigest()
        except Exception:
            continue
        if hexd == BOOK_HASH:
            return h
    return None


def check_lead(path):
    try:
        r = subprocess.run([sys.executable, path], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=900, env=dict(os.environ, PYTHONPATH=ROOT, PYTHONIOENCODING="utf8"))
    except subprocess.TimeoutExpired:
        raise Refused("lead script ran longer than 900 s")
    if r.returncode != 0:
        raise Refused("lead script failed: %s" % r.stderr.decode("utf8", "replace")[-400:])
    try:
        ev = json.loads(r.stdout.decode("utf8", "replace").strip().splitlines()[-1])
        real, controls = float(ev["real"]), [float(x) for x in ev["controls"]]
    except Exception:
        raise Refused('lead script must print {"statistic": ..., "real": x, "controls": [...]} as its last line')
    if len(controls) < LEAD_CONTROLS:
        raise Refused("a lead needs at least %d controls, got %d" % (LEAD_CONTROLS, len(controls)))
    if any(math.isnan(x) for x in controls + [real]):
        raise Refused("NaN in the evidence")
    if not (real > max(controls) or real < min(controls)):
        raise Refused("real value %.4g is inside the control range [%.4g, %.4g]" % (real, min(controls), max(controls)))
    return {"statistic": ev.get("statistic", ""), "real": real, "control_min": min(controls),
            "control_max": max(controls), "n_controls": len(controls)}


# ------------------------------------------------------------------ the card
CARD_KEYS = ("family", "segments", "scope")


def check_card(card_path):
    with open(card_path, encoding="utf8") as f:
        card = json.load(f)
    v, i = card["verdict"], card["id"]
    if v in ("duplicate", "untestable"):
        return {}
    missing = [k for k in CARD_KEYS if not card.get(k)]
    if missing:
        raise Refused("card lacks %s" % ", ".join(missing))
    segs = card["segments"]
    if not isinstance(segs, list) or not all(isinstance(s, int) and 1 <= s <= 18 for s in segs):
        raise Refused("`segments` must be a list of segment numbers (1..18)")
    att = os.path.join(os.path.dirname(os.path.abspath(card_path)), "..", "attempts")
    if v == "solved":
        path = os.path.join(att, "%s_solve.py" % i)
        if not os.path.exists(path):
            raise Refused("a solved claim needs attempts/%s_solve.py" % i)
        reports, errors = [], []
        for s in segs:
            try:
                reports.append(check_solver(path, s))
            except Refused as e:
                errors.append("segment %d: %s" % (s, e))
        if not reports:
            raise Refused("no claimed segment passes. " + " | ".join(errors))
        return {"solved": reports, "refused": errors}
    if v == "hash":
        path = os.path.join(att, "%s_preimage.bin" % i)
        if not os.path.exists(path):
            raise Refused("a hash claim needs attempts/%s_preimage.bin" % i)
        with open(path, "rb") as f:
            h = hash_matches(f.read())
        if not h:
            raise Refused("the file does not hash to the book's value under any available function")
        return {"hash": h}
    if v == "lead":
        path = os.path.join(att, "%s_lead.py" % i)
        if not os.path.exists(path):
            raise Refused("a lead needs attempts/%s_lead.py" % i)
        return {"lead": check_lead(path)}
    if v == "dead":
        pl = card.get("planted") or {}
        if pl.get("recovered") is not True or not pl.get("detail"):
            raise Refused("`dead` needs planted = {\"recovered\": true, \"detail\": ...}: show the attack finds a "
                          "planted message of this kind. If it cannot, the verdict is `inconclusive`.")
    return {}


# ------------------------------------------------------------------ selftest
def selftest():
    import lp.known as known
    fx = os.path.join(ROOT, "tests", "fixtures")
    # 1. the library reads every solved segment
    for n in sorted(known.METHODS):
        seg = lp.segment(n)
        p = known.solve(n)
        assert lp_score.bits(p) > ENGLISH, (n, lp_score.bits(p))
        assert lp_score.word_hits(seg, p) > WORDS, (n, lp_score.word_hits(seg, p))
    # 2. every unsolved segment, as it stands, is noise to the scorer
    for seg in lp.unsolved():
        if len(seg) >= MIN_RUNES:
            assert lp_score.bits(seg.idx) < 0, seg.number
            assert lp_score.word_hits(seg, seg.idx) < 0.1, seg.number
    assert sorted(s.number for s in lp.unsolved() if len(s) >= MIN_RUNES) == [8, 9, 10, 12, 13, 14, 15, 16]
    # 3. planted right answers pass the full judge (on solved segments, as stand-ins)
    for name, n in (("90001_solve.py", 2), ("90002_solve.py", 4), ("90002_solve.py", 5)):
        rep = check_solver(os.path.join(fx, name), n, allow_solved=True)
        assert rep["bits_per_rune"] > 1.5, rep
    # 4. planted wrong answers are refused, each for its own reason
    wrong = [("90003_solve.py", 2, "not English"),          # right method, key off by one
             ("90004_solve.py", 4, "control failed"),        # prints canned English whatever it is fed
             ("90005_solve.py", 4, "control failed"),        # climbs to English from any ciphertext
             ("90006_solve.py", 2, "constants"),             # a key as long as the text
             ("90007_solve.py", 4, "no runes"),              # garbage
             ("90002_solve.py", 8, "not English")]           # a real method on a segment it does not solve
    for name, n, why in wrong:
        try:
            check_solver(os.path.join(fx, name), n, allow_solved=True)
        except Refused as e:
            assert why in str(e), (name, why, str(e))
        else:
            raise AssertionError("%s on segment %d should have been refused" % (name, n))
    # 5. a claim on a solved segment is refused outright; the hash check works on a known value
    try:
        check_solver(os.path.join(fx, "90001_solve.py"), 2)
        raise AssertionError("solved segment accepted")
    except Refused:
        pass
    assert hash_matches(b"not the page") is None
    assert len(BOOK_HASH) == 128 and BOOK_HASH[:26] in "".join(lp.segment(17).clear_text).replace("/", "")
    assert "".join(lp.segment(17).clear_text).replace("/", "") == BOOK_HASH
    # 6. the transcription is the one the judge was calibrated on
    with open(os.path.join(ROOT, "lp", "runes_master.txt"), "rb") as f:
        assert hashlib.sha256(f.read()).hexdigest() == TRANSCRIPTION_SHA256, "lp/runes_master.txt was changed"
    print("judge ok")


TRANSCRIPTION_SHA256 = "e21743ccd9a07f3845d52a329c61b9fa69e9ca6a44ee3ba0db8f28a0d7065004"


if __name__ == "__main__":
    try:
        if sys.argv[1] == "--selftest":
            selftest()
        elif sys.argv[1] == "--try":
            print(json.dumps(check_solver(sys.argv[2], int(sys.argv[3]), allow_solved=True), indent=1, ensure_ascii=False))
        elif sys.argv[1] == "--hash":
            with open(sys.argv[2], "rb") as f:
                h = hash_matches(f.read())
            print("MATCH under %s" % h if h else "no match")
            sys.exit(0 if h else 1)
        else:
            out = check_card(sys.argv[1])
            if out:
                print(json.dumps(out, indent=1, ensure_ascii=False))
    except Refused as e:
        sys.exit("REFUSED: %s" % e)
