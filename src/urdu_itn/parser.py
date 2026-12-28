"""Parser for spoken Urdu numbers.

The grammar (tokens are already folded)::

    number  := group* chunk?            groups use strictly decreasing scales
    group   := chunk SCALE              e.g. پچیس ہزار
    chunk   := U [سو [U]]               e.g. دو سو پچاس, انیس سو پچانوے
             | سو                       bare hundred
             | ڈیڑھ|ڈھائی [سو]           1.5 / 2.5 (times a hundred or the scale)
             | سوا|ساڑھے|پونے U [سو]    N + 1/4, N + 1/2, N - 1/4
             | سوا|پونے سو|SCALE        1.25 / 0.75 times a hundred or the scale

``U`` is any word for 1..99.  Two unit words in a row without a hundred or a
scale between them (``دو تین``, ``بیس پچیس``) are *not* one number: in speech
they are approximations ("two or three"), so the parser stops after the first.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Optional, Sequence

from . import lexicon as L


@dataclass(frozen=True)
class Parsed:
    value: Fraction
    end: int  # index of the first token after the phrase
    has_scale: bool = False
    has_hundred: bool = False
    has_fraction: bool = False
    has_prefix_fraction: bool = False  # سوا / ساڑھے / پونے

    def length(self, start: int) -> int:
        return self.end - start


def _unit(tokens: Sequence[str], p: int) -> Optional[int]:
    if p < len(tokens):
        value = L.UNIT.get(tokens[p])
        if value is not None and 1 <= value <= 99:
            return value
    return None


def _chunk(tokens: Sequence[str], p: int):
    """Parse one chunk starting at ``p``.

    Returns ``(value, new_p, hundred, fraction, prefix_fraction)`` or ``None``.
    """
    n = len(tokens)
    if p >= n:
        return None
    t = tokens[p]

    if t in L.FIXED_FRAC:
        num, den = L.FIXED_FRAC[t]
        value = Fraction(num, den)
        p += 1
        hundred = False
        if p < n and tokens[p] == L.HUNDRED:
            value *= 100
            p += 1
            hundred = True
        return value, p, hundred, True, False

    if t in L.PREFIX_FRAC:
        delta_num, delta_den = L.PREFIX_FRAC[t]
        delta = Fraction(delta_num, delta_den)
        u = _unit(tokens, p + 1)
        if u is not None:
            value = u + delta
            p += 2
            hundred = False
            if p < n and tokens[p] == L.HUNDRED:
                value *= 100
                p += 1
                hundred = True
            return value, p, hundred, True, True
        if t in L.BARE_BASE and p + 1 < n:
            nxt = tokens[p + 1]
            base = 1 + delta
            if nxt == L.HUNDRED:
                return base * 100, p + 2, True, True, True
            if nxt in L.SCALE:
                return base, p + 1, False, True, True
        return None

    u = _unit(tokens, p)
    if u is not None:
        value = Fraction(u)
        p += 1
        hundred = False
        if p < n and tokens[p] == L.HUNDRED:
            value *= 100
            p += 1
            hundred = True
            tail = _unit(tokens, p)
            if tail is not None:
                value += tail
                p += 1
        return value, p, hundred, False, False

    if t == L.HUNDRED:
        return Fraction(100), p + 1, True, False, False

    return None


def parse_number(tokens: Sequence[str], start: int = 0, *, allow_bare_scale: bool = False) -> Optional[Parsed]:
    """Parse the longest number phrase starting at ``tokens[start]``.

    ``صفر`` is handled as the single-token number 0.  A bare scale word
    (``لاکھ`` on its own) is only accepted with ``allow_bare_scale=True``.
    """
    n = len(tokens)
    if start >= n:
        return None
    if L.UNIT.get(tokens[start]) == 0:
        return Parsed(Fraction(0), start + 1)

    p = start
    total = Fraction(0)
    prev_scale: Optional[int] = None
    used = False
    has_scale = has_hundred = has_fraction = has_prefix = False

    while p < n:
        chunk = _chunk(tokens, p)
        if chunk is None:
            if not used and allow_bare_scale and tokens[p] in L.SCALE:
                value, q, hundred, frac, prefix = Fraction(1), p, False, False, False
            else:
                break
        else:
            value, q, hundred, frac, prefix = chunk

        if q < n and tokens[q] in L.SCALE:
            scale = L.SCALE[tokens[q]]
            if prev_scale is not None and scale >= prev_scale:
                break
            total += value * scale
            prev_scale = scale
            p = q + 1
            used = True
            has_scale = True
            has_hundred |= hundred
            has_fraction |= frac
            has_prefix |= prefix
            continue

        if prev_scale is not None and value >= prev_scale:
            break
        total += value
        p = q
        used = True
        has_hundred |= hundred
        has_fraction |= frac
        has_prefix |= prefix
        break

    if not used:
        return None
    return Parsed(total, p, has_scale, has_hundred, has_fraction, has_prefix)


def parse_digit_run(tokens: Sequence[str], start: int):
    """Parse a spoken digit string (``صفر تین ڈبل صفر ...``).

    Returns ``(digits, end)`` or ``None``.  ``ڈبل`` / ``ٹرپل`` repeat the next digit.
    """
    n = len(tokens)
    p = start
    out: list[str] = []
    while p < n:
        t = tokens[p]
        if t in L.DIGIT:
            out.append(str(L.DIGIT[t]))
            p += 1
        elif (t in L.DOUBLE or t in L.TRIPLE) and p + 1 < n and tokens[p + 1] in L.DIGIT:
            times = 2 if t in L.DOUBLE else 3
            out.append(str(L.DIGIT[tokens[p + 1]]) * times)
            p += 2
        else:
            break
    if not out:
        return None
    return "".join(out), p
