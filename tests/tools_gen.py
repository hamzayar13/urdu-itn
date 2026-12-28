"""A compact number-to-words generator used only for round-trip tests.

It shares the library's lexicon, so it checks the *grammar* (hundreds, scales,
ordering), not the spelling of the words; spelling is checked against the two
independent npm generators in ``tests/data/reference_words.tsv``.
"""

from urdu_itn import lexicon

UNIT_REF = {v: ws[0] for v, ws in lexicon.UNIT_WORDS.items()}
SCALES = sorted(((v, ws[0]) for v, ws in lexicon.SCALE_WORDS.items()), reverse=True)


def _below_1000(n):
    out = []
    if n >= 100:
        out += [UNIT_REF[n // 100], "سو"]
        n %= 100
    if n:
        out.append(UNIT_REF[n])
    return out


def to_words(n):
    if n == 0:
        return UNIT_REF[0]
    out = []
    for value, word in SCALES:
        if n >= value:
            q, n = divmod(n, value)
            out += to_words(q).split() + [word]
    out += _below_1000(n)
    return " ".join(out)
