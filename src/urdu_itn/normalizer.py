"""Inverse text normalization for Urdu: spoken numbers -> written digits."""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from typing import List, Optional

from . import lexicon as L
from .parser import Parsed, parse_digit_run, parse_number

MODES = ("strict", "balanced", "broad", "all")

_PUNCT = set("۔،؟؛!?,.:;\"'“”‘’()[]{}…-–—/\\«»*•|")
_TOKEN = re.compile(r"\S+")
_URDU_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_DIGIT_TOKEN = re.compile(r"^[0-9٠-٩۰-۹][0-9٠-٩۰-۹,.:/%-]*$")
_RANGE_CONNECTORS = frozenset(L.fold(w) for w in ("سے", "اور", "یا"))
_AND = L.fold("اور")


@dataclass(frozen=True)
class Change:
    """One replacement made (or, in ``explain``, proposed) in the text."""

    start: int
    end: int
    original: str
    replacement: str
    rule: str


@dataclass
class _Tok:
    start: int  # offset of the core (without edge punctuation)
    end: int
    key: str
    lead: bool  # token starts with punctuation
    trail: bool  # token ends with punctuation


def _tokenize(text: str) -> List[_Tok]:
    toks: List[_Tok] = []
    for m in _TOKEN.finditer(text):
        raw = m.group()
        a = 0
        b = len(raw)
        while a < b and raw[a] in _PUNCT:
            a += 1
        while b > a and raw[b - 1] in _PUNCT:
            b -= 1
        core = raw[a:b]
        toks.append(_Tok(m.start() + a, m.start() + b, L.fold(core), a > 0, b < len(raw)))
    return toks


def _segments(toks: List[_Tok]) -> List[List[_Tok]]:
    """Split tokens wherever punctuation separates them."""
    segs: List[List[_Tok]] = []
    cur: List[_Tok] = []
    for t in toks:
        if not t.key:
            if cur:
                segs.append(cur)
                cur = []
            continue
        if cur and (cur[-1].trail or t.lead):
            segs.append(cur)
            cur = []
        cur.append(t)
    if cur:
        segs.append(cur)
    return segs


# ---------------------------------------------------------------- formatting


def _fraction_text(value: Fraction) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    dec = Decimal(value.numerator) / Decimal(value.denominator)
    text = format(dec, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def _group(int_text: str, style: Optional[str]) -> str:
    sign = ""
    if int_text.startswith("-"):
        sign, int_text = "-", int_text[1:]
    if style in (None, "none") or len(int_text) <= 3:
        return sign + int_text
    if style == "international":
        out = f"{int(int_text):,}"
    elif style == "lakh":
        head, tail = int_text[:-3], int_text[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        out = ",".join(parts + [tail])
    else:
        raise ValueError(f"unknown group style: {style!r}")
    return sign + out


def _render_number(value: Fraction, group: Optional[str]) -> str:
    text = _fraction_text(value)
    if "." in text:
        whole, frac = text.split(".", 1)
        return _group(whole, group) + "." + frac
    return _group(text, group)


# ------------------------------------------------------------------- options


@dataclass(frozen=True)
class Options:
    mode: str = "balanced"
    digits: str = "ascii"  # "ascii" or "urdu"
    group: Optional[str] = None  # None, "international", "lakh"
    currency: str = "word"  # "word": 500 روپے   "rs": Rs 500
    percent: str = "word"  # "word": 50 فیصد    "symbol": 50%
    cnic_dashes: bool = True
    phone: str = "plain"  # "plain" or "dash"
    min_digit_run: int = 7

    def __post_init__(self):
        if self.mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}, got {self.mode!r}")
        if self.digits not in ("ascii", "urdu"):
            raise ValueError("digits must be 'ascii' or 'urdu'")
        if self.currency not in ("word", "rs"):
            raise ValueError("currency must be 'word' or 'rs'")
        if self.percent not in ("word", "symbol"):
            raise ValueError("percent must be 'word' or 'symbol'")
        if self.phone not in ("plain", "dash"):
            raise ValueError("phone must be 'plain' or 'dash'")


def _finish(text: str, opts: Options) -> str:
    return text.translate(_URDU_DIGITS) if opts.digits == "urdu" else text


# ------------------------------------------------------------------ policy


def _unit_class(key: str) -> Optional[str]:
    if key in L.MONEY:
        return "money"
    if key in L.PERCENT:
        return "percent"
    if key in L.CLOCK:
        return "clock"
    if key in L.MEASURE:
        return "measure"
    if key in L.TIMESPAN:
        return "timespan"
    return None


def _decide(seg: List[_Tok], i: int, parsed: Parsed, opts: Options):
    """Decide whether the phrase at ``i`` is converted.

    Returns ``(convert: bool, unit_class: Optional[str], reason: str)``.
    """
    length = parsed.length(i)
    nxt = seg[parsed.end].key if parsed.end < len(seg) else ""
    ucls = _unit_class(nxt)
    first = seg[i].key
    single = length == 1

    if opts.mode == "all":
        return True, ucls, "all"

    # A unit right after the phrase makes it a number, except for homographs
    # that are also ordinary words.
    if opts.mode == "strict" and ucls in ("timespan", "measure"):
        ucls_for_policy = None
    else:
        ucls_for_policy = ucls
    if ucls_for_policy is not None:
        if single and first in L.NO_TIMESPAN and ucls == "timespan":
            pass  # "ایک دن" / "اسی دن" / "بہتر سال": usually ordinary words, leave them
        elif single and first in L.NO_NUMBER_UNIT and nxt == L.NUMBER_UNIT:
            pass  # "اسی نمبر پر": "on that same number"
        elif single and first in L.SCALE and ucls not in ("money", "measure"):
            pass
        else:
            return True, ucls, f"unit:{ucls}"

    structural = length >= 2 and (
        parsed.has_scale or parsed.has_hundred or (parsed.has_fraction and not parsed.has_prefix_fraction)
    )
    if structural:
        return True, ucls, "structural"

    # broad: an isolated, unambiguous numeral such as "دس پروازیں", "پچاس تولے"
    if opts.mode == "broad" and single and first not in L.HOMOGRAPH and not parsed.has_fraction:
        value = parsed.value
        following = seg[parsed.end].key if parsed.end < len(seg) else ""
        following2 = seg[parsed.end + 1].key if parsed.end + 1 < len(seg) else ""
        ends_range = following in _RANGE_CONNECTORS and following2 in L.UNIT
        if 3 <= value <= 99 and following not in L.UNIT and following not in L.SCALE and not ends_range:
            return True, ucls, "isolated"
    return False, ucls, "bare"


# ------------------------------------------------------------------- engine


def _clock_text(value: Fraction) -> Optional[str]:
    if value < 0 or value > 24:
        return None
    hours = int(value)
    minutes = (value - hours) * 60
    if minutes.denominator != 1 or minutes not in (0, 15, 30, 45):
        return None
    if hours == 0:
        hours = 12  # "پونے ایک بجے" is 12:45
    return f"{hours}:{int(minutes):02d}" if minutes else str(hours)


def _scan(text: str, seg: List[_Tok], opts: Options) -> List[Change]:
    keys = [t.key for t in seg]
    out: List[Change] = []
    i = 0
    n = len(seg)
    while i < n:
        # --- spoken digit strings: phone numbers, CNIC ------------------
        run = parse_digit_run(keys, i)
        if run is not None:
            digits, end = run
            if len(digits) >= opts.min_digit_run and not _is_counting(digits):
                rendered = _digits_text(digits, opts)
                out.append(
                    Change(seg[i].start, seg[end - 1].end, text[seg[i].start : seg[end - 1].end], _finish(rendered, opts), "digits")
                )
                i = end
                continue

        # --- number phrases ---------------------------------------------
        parsed = parse_number(keys, i, allow_bare_scale=True)
        if parsed is None:
            i += 1
            continue

        # "اسی ارب دس سال" is 80 billion + "ten years", not 80,000,000,010 years:
        # a lone small word after the last scale belongs to a following time span.
        if (
            parsed.has_scale
            and parsed.end - i >= 2
            and parsed.end < n
            and keys[parsed.end] in L.TIMESPAN
            and keys[parsed.end - 1] in L.UNIT
            and keys[parsed.end - 2] in L.SCALE
        ):
            parsed = parse_number(keys[: parsed.end - 1], i, allow_bare_scale=True)

        convert, ucls, reason = _decide(seg, i, parsed, opts)
        end = parsed.end
        start_tok = i
        prefix = ""

        # "20 لاکھ روپے": a digit is already there, the scale word belongs to it.
        if i > 0 and _DIGIT_TOKEN.match(keys[i - 1]):
            i = end
            continue

        # "دو تین دن": two numerals side by side are an approximation, so the
        # second one is left alone (otherwise we would print "دو 3 دن").
        after_numeral = opts.mode != "all" and i > 0 and (keys[i - 1] in L.UNIT or keys[i - 1] in L.FIXED_FRAC)
        if after_numeral:
            i = end
            continue

        # clock: "ساڑھے تین بجے", "تین بج کر دس منٹ"
        clock = _try_clock(text, seg, keys, parsed)
        if clock is not None:
            rendered, clock_end = clock
            out.append(Change(seg[i].start, seg[clock_end - 1].end, text[seg[i].start : seg[clock_end - 1].end], _finish(rendered, opts), "clock"))
            i = clock_end
            continue

        value = parsed.value

        # decimal: "تین اعشاریہ چودہ", "پانچ اعشاریہ صفر دو" (always a number)
        decimal = None
        if end < n and keys[end] in L.DECIMAL and value.denominator == 1:
            decimal = _decimal_tail(keys, end + 1)
        if decimal is not None:
            if i > 0 and keys[i - 1] in L.NEGATIVE:
                prefix, start_tok = "-", i - 1
            frac_digits, end2 = decimal
            rendered = prefix + _group(str(value.numerator), opts.group) + "." + frac_digits
            out.append(Change(seg[start_tok].start, seg[end2 - 1].end, text[seg[start_tok].start : seg[end2 - 1].end], _finish(rendered, opts), "decimal"))
            i = end2
            continue

        if not convert:
            i = end
            continue

        # negative sign
        if i > 0 and keys[i - 1] in L.NEGATIVE:
            prefix = "-"
            start_tok = i - 1

        # ranges: "آٹھ سے دس منٹ" -> "8 سے 10 منٹ" (the first number shares the unit)
        rng = _range_left(keys, i, out, seg) if opts.mode != "all" else None
        if rng is not None:
            q_start, q_parsed = rng
            if (q_start > 0 and keys[q_start - 1] in L.UNIT) or (parsed.has_scale and not q_parsed.has_scale):
                # a list ("چھ سات اور آٹھ فروری") or a shared scale ("چالیس سے پچاس لاکھ"):
                # converting only some of the numbers would be worse than none.
                i = end
                continue
            q_text = _render_number(q_parsed.value, opts.group)
            q_end_tok = q_start + q_parsed.length(q_start)
            out.append(
                Change(seg[q_start].start, seg[q_end_tok - 1].end, text[seg[q_start].start : seg[q_end_tok - 1].end], _finish(q_text, opts), "number:range")
            )

        rendered = prefix + _render_number(value, opts.group)
        change_end = seg[end - 1].end

        # unit rewriting
        if ucls == "percent" and opts.percent == "symbol" and end < n:
            rendered += "%"
            change_end = seg[end].end
            end += 1
        elif ucls == "money" and opts.currency == "rs" and end < n:
            rendered = "Rs " + rendered
            change_end = seg[end].end  # the unit word is absorbed into "Rs"
            end += 1

        out.append(Change(seg[start_tok].start, change_end, text[seg[start_tok].start : change_end], _finish(rendered, opts), f"number:{reason}"))
        i = end
    return out


def _range_left(keys, i, out, seg):
    """If ``keys[i]`` is the right half of "N سے M" / "N اور M", return N's (start, parsed)."""
    if i < 2 or keys[i - 1] not in _RANGE_CONNECTORS:
        return None
    for q_start in range(max(0, i - 6), i - 1):
        q = parse_number(keys, q_start)
        if q is None or q.end != i - 1:
            continue
        if q_start > 0 and _DIGIT_TOKEN.match(keys[q_start - 1]):
            return None
        if keys[i - 1] == _AND and q.length(q_start) == 1 and keys[q_start] == L.EK:
            return None  # "ایک اور دن" = "another day"
        if out and out[-1].end > seg[q_start].start:
            return None  # already converted
        return q_start, q
    return None


def _is_counting(digits: str) -> bool:
    """True for 1234567 / 7654321 style counting runs, which are not phone numbers."""
    if len(set(digits)) == 1:
        return False
    asc = all((int(b) - int(a)) % 10 == 1 for a, b in zip(digits, digits[1:]))
    desc = all((int(a) - int(b)) % 10 == 1 for a, b in zip(digits, digits[1:]))
    return asc or desc


def _digits_text(digits: str, opts: Options) -> str:
    if len(digits) == 13 and opts.cnic_dashes:
        return f"{digits[:5]}-{digits[5:12]}-{digits[12]}"
    if opts.phone == "dash" and len(digits) == 11 and digits.startswith("03"):
        return f"{digits[:4]}-{digits[4:]}"
    return digits


def _decimal_tail(keys: List[str], p: int):
    run = parse_digit_run(keys, p)
    if run is not None:
        return run
    parsed = parse_number(keys, p)
    if parsed is not None and parsed.value.denominator == 1 and parsed.value >= 10 and parsed.length(p) == 1:
        return str(int(parsed.value)), parsed.end
    return None


def _try_clock(text: str, seg, keys, parsed: Parsed):
    n = len(seg)
    end = parsed.end
    # "N بجے"
    if end < n and keys[end] in L.CLOCK:
        clock = _clock_text(parsed.value)
        if clock is not None and parsed.value > 0:
            return f"{clock} {text[seg[end].start:seg[end].end]}", end + 1
    # "N بج کر M منٹ" / "N بجکر M منٹ"
    if parsed.value.denominator == 1 and 0 <= parsed.value <= 24:
        j = end
        if j < n and keys[j] == L.BAJKAR:
            j += 1
        elif j + 1 < n and keys[j] == L.BAJ and keys[j + 1] == L.KAR:
            j += 2
        else:
            return None
        minutes = parse_number(keys, j)
        if minutes is None or minutes.value.denominator != 1 or not (0 <= minutes.value <= 59):
            return None
        k = minutes.end
        if k < n and keys[k] in L.MINUTE:
            k += 1
        return f"{int(parsed.value)}:{int(minutes.value):02d}", k
    return None


def explain(text: str, **options) -> List[Change]:
    """Return every replacement ``normalize`` would make, in text order."""
    opts = Options(**options)
    text = text if isinstance(text, str) else str(text)
    changes: List[Change] = []
    for seg in _segments(_tokenize(text)):
        for ch in _scan(text, seg, opts):
            changes.append(ch)
    changes.sort(key=lambda c: c.start)
    return changes


def normalize(text: str, **options) -> str:
    """Convert spoken-form numbers in Urdu ``text`` to written digits.

    Options (all keyword-only): ``mode`` ("strict", "balanced", "broad", "all"),
    ``digits`` ("ascii", "urdu"), ``group`` (None, "international", "lakh"),
    ``currency`` ("word", "rs"), ``percent`` ("word", "symbol"),
    ``cnic_dashes`` (bool), ``phone`` ("plain", "dash"), ``min_digit_run`` (int).
    """
    changes = explain(text, **options)
    if not changes:
        return text
    pieces = []
    last = 0
    for ch in changes:
        pieces.append(text[last : ch.start])
        pieces.append(ch.replacement)
        last = ch.end
    pieces.append(text[last:])
    return "".join(pieces)
