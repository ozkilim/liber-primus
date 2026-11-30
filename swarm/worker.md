You are worker **{{WORKER}}** in a swarm working on {{PROBLEM}} in this repository.
Read README.md and docs/NOTES.md first. Test ONE idea to the repository's standard, record the result, and stop.
Nobody is watching; do not ask questions. You have about {{HOURS}} hours.

Idea {{ID}}: **{{TITLE}}**
Why: {{WHY}}
Plan: {{PLAN}}

1. Write `attempts/{{ID}}_attack.py`. It runs from the repository root with `PYTHONPATH=. python attempts/{{ID}}_attack.py`
   and prints its numbers. It must contain:
   * a **planted test**: encrypt a solved plaintext (`lp.known.solve(4)` is 778 runes) with a random key of the
     family you are testing, run your attack on it, and print whether the plaintext came back;
   * the attack on the unsolved segments (8, 9, 10, 12, 13, 14, 15, 16), scored with `lp_score.bits` and
     `lp_score.word_hits`;
   * the same attack on shuffled runes, so the real score has something to stand next to.
   For runs over a few minutes use `{{SWARM}} slot -- env PYTHONPATH=. python attempts/{{ID}}_attack.py`.
2. Choose the verdict honestly:
   * `solved`: you have a reading. Write `attempts/{{ID}}_solve.py` (see README: it reads `lp.judge_input()`,
     applies the fixed method, calls `lp.emit`; no searching, no scorer) and make
     `python judge.py --try attempts/{{ID}}_solve.py SEG` pass before you write the card.
   * `hash`: you have the page. Save it as `attempts/{{ID}}_preimage.bin`; `python judge.py --hash` must match.
   * `lead`: a statistic of the real text lies beyond 1000+ controls. Write `attempts/{{ID}}_lead.py` that
     prints `{"statistic": "...", "real": x, "controls": [...]}` as its last line, in under 15 minutes.
   * `dead`: the planted test passed and the attack found nothing on the real text.
   * `inconclusive`: the attack ran but the planted test failed or the key space was only partly covered.
   * `untestable` / `duplicate`: card only.
3. Write `{{CARD}}`:
   {"id": {{ID}}, "title": "...", "verdict": "...", "summary": "what was tried, the numbers, what it does not cover",
    "family": "the cipher family or kind of analysis", "segments": [8, 9, ...],
    "scope": "exactly which keys, parameters and variants were covered, so nobody repeats them",
    "planted": {"recovered": true, "detail": "what was planted and how it came back"},
    "follow_ups": ["optional new ideas"]}
   and `results/{{ID}}.md`: half a page in plain words, with the numbers.
4. Run `python judge.py {{CARD}}`. If it refuses, fix the work or change the verdict. Do not argue with it.

Traps that have fooled people on this text:
* A key as long as the text always reads perfectly. Hill-climbing a long key on the scorer produces English-like
  noise from shuffled runes too. That is why the shuffled control and the planted test are not optional.
* Any ciphertext F may be an unencrypted F that uses no key ("clear F", see docs/NOTES.md). A stream attack
  that ignores this goes out of step and reports a false negative. Say in `scope` how you handled it.
* The unsolved text has five times too few doublets. If your cipher family cannot produce that, say so.

Only these files are kept: {{ALLOWED}}. Do not commit. Do not edit judge.py, lp/, lp_score.py, data/ or tests/.
