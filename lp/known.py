"""The solved segments, as code: `known.solve(n)` returns the plaintext indices of solved segment n.

These are the validation ladder. Any new attack should first be shown to recover one of these from its
ciphertext alone (for instance: does your key search find DIVINITY on segment 2?).
"""
import lp

# Positions of the F runes that are NOT encrypted (they are copied and use up no key).
CLEAR_F = {2: [48, 74, 84, 132, 159, 160, 250, 421, 443, 465, 514], 6: [49, 58], 17: [56]}

METHODS = {
    1: lambda c: lp.atbash(c),
    2: lambda c: lp.vigenere(c, lp.from_latin("DIVINITY"), CLEAR_F[2]),
    3: lambda c: list(c),
    4: lambda c: lp.shift(lp.atbash(c), 3),
    5: lambda c: list(c),
    6: lambda c: lp.vigenere(c, lp.from_latin("FIRFUMFERENFE"), CLEAR_F[6]),
    7: lambda c: list(c),
    17: lambda c: lp.totient_stream(c, CLEAR_F[17]),
    18: lambda c: list(c),
}


def solve(number, idx=None):
    """Plaintext of solved segment `number` (or the same method applied to another index list)."""
    return METHODS[number](lp.segment(number).idx if idx is None else idx)


def text(number):
    return lp.segment(number).show(solve(number))
