"""Urdu number vocabulary and word lists.

Every spelling is stored *folded* (see :func:`fold`), so lookups are tolerant of
diacritics, Arabic/Urdu letter variants and zero-width characters.

Provenance of the number words
------------------------------
``UNIT_WORDS`` lists, for each value 0..99, the spellings in use.  The first
spelling of each value is the "reference" spelling.  For 0..100 the reference
spellings were cross-checked against two independent generators (the npm
packages ``to-words`` ur-PK and ``urdu-text-utils``); see
``tests/data/reference_words.tsv`` and ``docs/DATA.md``.  The remaining
spellings in each list are common variants added by the author of this
library and were *not* cross-checked against a native-speaker source.
"""

from __future__ import annotations

import re
import unicodedata

# --------------------------------------------------------------------------
# Folding
# --------------------------------------------------------------------------

# Diacritics, tatweel, zero-width and bidi marks.
_STRIP = re.compile("[\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u200b-\u200f\u2060\ufeff]")
_FOLD = str.maketrans(
    {
        "ي": "ی",  # Arabic yeh -> Urdu yeh
        "ى": "ی",
        "ې": "ی",
        "ك": "ک",  # Arabic kaf -> Urdu keheh
        "ه": "ہ",  # Arabic heh -> Urdu heh goal
        "ھ": "ہ",  # do-chashmi heh folds to heh (lookup only)
        "ۃ": "ہ",
        "ە": "ہ",
        "ۀ": "ہ",
        "أ": "ا",
        "إ": "ا",
        "ٱ": "ا",
    }
)


def fold(word: str) -> str:
    """Return the lookup key for ``word``."""
    word = unicodedata.normalize("NFC", word)
    word = _STRIP.sub("", word)
    return word.translate(_FOLD)


# --------------------------------------------------------------------------
# Numbers 0..99.  First spelling = reference spelling (cross-checked).
# --------------------------------------------------------------------------

UNIT_WORDS: dict[int, list[str]] = {
    0: ["صفر", "زیرو"],
    1: ["ایک"],
    2: ["دو"],
    3: ["تین"],
    4: ["چار"],
    5: ["پانچ"],
    6: ["چھ", "چھے"],
    7: ["سات"],
    8: ["آٹھ"],
    9: ["نو"],
    10: ["دس"],
    11: ["گیارہ"],
    12: ["بارہ"],
    13: ["تیرہ"],
    14: ["چودہ"],
    15: ["پندرہ"],
    16: ["سولہ"],
    17: ["سترہ"],
    18: ["اٹھارہ"],
    19: ["انیس"],
    20: ["بیس"],
    21: ["اکیس"],
    22: ["بائیس"],
    23: ["تئیس", "تیئس"],
    24: ["چوبیس"],
    25: ["پچیس"],
    26: ["چھبیس"],
    27: ["ستائیس"],
    28: ["اٹھائیس"],
    29: ["انتیس"],
    30: ["تیس"],
    31: ["اکتیس"],
    32: ["بتیس"],
    33: ["تینتیس", "تیتیس"],
    34: ["چونتیس"],
    35: ["پینتیس"],
    36: ["چھتیس"],
    37: ["سینتیس"],
    38: ["اڑتیس"],
    39: ["انتالیس"],
    40: ["چالیس"],
    41: ["اکتالیس"],
    42: ["بیالیس"],
    43: ["تینتالیس"],
    44: ["چوالیس"],
    45: ["پینتالیس"],
    46: ["چھیالیس"],
    47: ["سینتالیس"],
    48: ["اڑتالیس"],
    49: ["انچاس"],
    50: ["پچاس"],
    51: ["اکیاون", "اکاون", "اکاؤن"],
    52: ["باون", "باؤن"],
    53: ["ترپن", "تریپن"],
    54: ["چون"],
    55: ["پچپن"],
    56: ["چھپن"],
    57: ["ستاون", "ستاؤن"],
    58: ["اٹھاون", "اٹھاؤن"],
    59: ["انسٹھ"],
    60: ["ساٹھ"],
    61: ["اکسٹھ"],
    62: ["باسٹھ"],
    63: ["تریسٹھ", "ترسٹھ"],
    64: ["چونسٹھ", "چوسٹھ"],
    65: ["پینسٹھ"],
    66: ["چھیاسٹھ"],
    67: ["سڑسٹھ"],
    68: ["اڑسٹھ"],
    69: ["انہتر"],
    70: ["ستر"],
    71: ["اکہتر"],
    72: ["بہتر"],
    73: ["تہتر"],
    74: ["چوہتر"],
    75: ["پچھتر", "پچہتر"],
    76: ["چھہتر"],
    77: ["ستتر", "ستہتر"],
    78: ["اٹھہتر"],
    79: ["اناسی", "انیاسی"],
    80: ["اسی"],
    81: ["اکیاسی"],
    82: ["بیاسی"],
    83: ["تراسی"],
    84: ["چوراسی"],
    85: ["پچاسی"],
    86: ["چھیاسی"],
    87: ["ستاسی"],
    88: ["اٹھاسی"],
    89: ["نواسی"],
    90: ["نوے"],
    91: ["اکانوے"],
    92: ["بانوے"],
    93: ["ترانوے"],
    94: ["چورانوے"],
    95: ["پچانوے"],
    96: ["چھیانوے"],
    97: ["ستانوے"],
    98: ["اٹھانوے"],
    99: ["ننانوے", "نانوے", "نناوے"],
}

HUNDRED_WORDS = ["سو"]

# Indian/South-Asian place values, largest last.
SCALE_WORDS: dict[int, list[str]] = {
    10**3: ["ہزار"],
    10**5: ["لاکھ"],
    10**7: ["کروڑ"],
    10**9: ["ارب"],
    10**11: ["کھرب"],
    10**13: ["نیل"],
    10**15: ["پدم"],
}

# Fixed fractional numbers: value is the multiplier of the following hundred
# or scale word ("ڈیڑھ سو" = 150, "ڈھائی لاکھ" = 250000).
FIXED_FRACTIONS: dict[str, tuple[int, int]] = {
    "ڈیڑھ": (3, 2),
    "ڈیڈھ": (3, 2),
    "ڈھائی": (5, 2),
}

# Prefix fractions that modify the number that follows:
#   سوا N = N + 1/4, ساڑھے N = N + 1/2, پونے N = N - 1/4
# and, for سوا / پونے only, may stand directly before سو / a scale word
# (سوا سو = 125, پونے لاکھ = 75000).
PREFIX_FRACTIONS: dict[str, tuple[int, int]] = {
    "سوا": (1, 4),
    "ساڑھے": (1, 2),
    "ساڑے": (1, 2),
    "ساڈھے": (1, 2),  # Punjabi / colloquial spelling, seen in real transcripts
    "پونے": (-1, 4),
}
BARE_BASE_PREFIXES = {"سوا", "پونے"}

DOUBLE_WORDS = ["ڈبل"]
TRIPLE_WORDS = ["ٹرپل"]

NEGATIVE_WORDS = ["منفی", "مائنس"]
DECIMAL_WORDS = ["اعشاریہ"]

# --------------------------------------------------------------------------
# Words that make a preceding number word almost certainly a number.
# --------------------------------------------------------------------------

MONEY_UNITS = ["روپے", "روپیہ", "روپیے", "روپئے", "روپیوں", "ڈالر", "ڈالرز", "ریال", "درہم", "پاؤنڈ", "یورو", "پیسے", "پیسہ"]
PERCENT_UNITS = ["فیصد", "پرسنٹ", "پرسینٹ"]
CLOCK_UNITS = ["بجے"]
MEASURE_UNITS = [
    "کلو", "کلوگرام", "کلومیٹر", "میٹر", "گرام", "لیٹر", "ڈگری", "فٹ", "انچ", "میل",
    "ایکڑ", "مرلے", "مرلہ", "کنال", "ٹن", "نمبر", "نمبروں",
]
TIMESPAN_UNITS = [
    "منٹ", "سیکنڈ", "گھنٹے", "گھنٹہ", "گھنٹوں", "دن", "دنوں", "ہفتے", "ہفتہ", "ہفتوں",
    "مہینے", "مہینہ", "مہینوں", "ماہ", "سال", "سالوں", "برس", "برسوں", "صدی",
]

# Number words that are also ordinary words or names: ایک "a", دو "give", سو "sleep",
# اسی "this very", بہتر "better", نو "new", سوا "except", نواسی "granddaughter" (also 89),
# انیس (a common given name, also 19), دس (Punjabi "tell"; English "this" in Urdu script),
# بیس ("base").  Homographs still convert next to a unit word ("دس منٹ"), just not bare.  A bare occurrence of one of these
# is never converted in the default mode; it needs a unit or a multi-word number.
HOMOGRAPHS = ["ایک", "دو", "سو", "اسی", "بہتر", "نو", "چون", "سوا", "نواسی", "انیس", "دس", "بیس"]


# Homographs that, even right before a time-span word, are usually the ordinary
# word: "اسی دن" = "that very day" (not 80 days), "بہتر سال" = "a better year".
NO_TIMESPAN_WORDS = ["ایک", "اسی", "بہتر", "نواسی", "انیس"]
# ... and "اسی نمبر" / "بہتر نمبر" read as "that same number" / "better marks".
NO_NUMBER_UNIT_WORDS = ["اسی", "بہتر"]


def _keys(words) -> frozenset[str]:
    return frozenset(fold(w) for w in words)


def _build_unit_table() -> dict[str, int]:
    table: dict[str, int] = {}
    for value, spellings in UNIT_WORDS.items():
        for spelling in spellings:
            key = fold(spelling)
            if key in table and table[key] != value:
                raise ValueError(f"lexicon collision: {spelling!r} -> {table[key]} and {value}")
            table[key] = value
    return table


UNIT: dict[str, int] = _build_unit_table()
DIGIT: dict[str, int] = {k: v for k, v in UNIT.items() if v <= 9}
HUNDRED = fold(HUNDRED_WORDS[0])
SCALE: dict[str, int] = {fold(w): v for v, ws in SCALE_WORDS.items() for w in ws}
FIXED_FRAC = {fold(k): v for k, v in FIXED_FRACTIONS.items()}
PREFIX_FRAC = {fold(k): v for k, v in PREFIX_FRACTIONS.items()}
BARE_BASE = frozenset(fold(w) for w in BARE_BASE_PREFIXES)
DOUBLE = _keys(DOUBLE_WORDS)
TRIPLE = _keys(TRIPLE_WORDS)
NEGATIVE = _keys(NEGATIVE_WORDS)
DECIMAL = _keys(DECIMAL_WORDS)

MONEY = _keys(MONEY_UNITS)
PERCENT = _keys(PERCENT_UNITS)
CLOCK = _keys(CLOCK_UNITS)
MEASURE = _keys(MEASURE_UNITS)
TIMESPAN = _keys(TIMESPAN_UNITS)
HOMOGRAPH = _keys(HOMOGRAPHS)
EK = fold("ایک")
NO_TIMESPAN = _keys(NO_TIMESPAN_WORDS)
NO_NUMBER_UNIT = _keys(NO_NUMBER_UNIT_WORDS)
NUMBER_UNIT = fold("نمبر")

BAJ = fold("بج")
KAR = fold("کر")
BAJKAR = fold("بجکر")
MINUTE = _keys(["منٹ", "منٹس"])
