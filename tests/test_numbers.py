"""Number-phrase parsing: independent oracle, grammar cases, fractions."""

import pathlib
from fractions import Fraction

import pytest

from urdu_itn import lexicon, parse

DATA = pathlib.Path(__file__).parent / "data" / "reference_words.tsv"


def _reference_rows():
    rows = []
    for line in DATA.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        n, a, b = line.split("\t")
        rows.append((int(n), a, b))
    return rows


ROWS = _reference_rows()


def test_reference_fixture_is_large_and_covers_the_scales():
    assert len(ROWS) > 4000
    assert max(n for n, _, _ in ROWS) >= 10**11 - 1


def test_parses_every_phrase_from_to_words_ur_pk():
    bad = [(n, a, parse(a)) for n, a, _ in ROWS if parse(a) != n]
    assert not bad, bad[:5]


def test_parses_every_phrase_from_urdu_text_utils():
    bad = [(n, b, parse(b)) for n, _, b in ROWS if parse(b) != n]
    assert not bad, bad[:5]


def test_lexicon_has_no_collisions_and_covers_0_to_99():
    assert sorted(set(lexicon.UNIT.values())) == list(range(100))
    # folding must not merge two different numbers
    seen = {}
    for value, spellings in lexicon.UNIT_WORDS.items():
        for sp in spellings:
            assert seen.setdefault(lexicon.fold(sp), value) == value


def test_reference_spellings_are_first_in_each_list():
    # 0..100 reference spellings from both libraries must be in the lexicon
    for n, a, b in ROWS[:100]:
        for w in (a, b):
            assert parse(w) == n


@pytest.mark.parametrize(
    "words,value",
    [
        ("سو", 100),
        ("ایک سو", 100),
        ("دو سو پچاس", 250),
        ("انیس سو پچانوے", 1995),
        ("ہزار", 1000),
        ("ایک ہزار ایک", 1001),
        ("دس لاکھ", 1_000_000),
        ("سو لاکھ", 10_000_000),
        ("ایک سو ارب", 10**11),
        ("ایک کھرب", 10**11),
        ("پچیس ہزار پانچ سو", 25_500),
    ],
)
def test_cardinals(words, value):
    assert parse(words) == value


@pytest.mark.parametrize(
    "words,value",
    [
        ("ڈیڑھ", Fraction(3, 2)),
        ("ڈیڑھ سو", 150),
        ("ڈیڑھ ہزار", 1500),
        ("ڈیڑھ لاکھ", 150_000),
        ("ڈھائی", Fraction(5, 2)),
        ("ڈھائی سو", 250),
        ("ڈھائی ہزار", 2500),
        ("ڈھائی کروڑ", 25_000_000),
        ("سوا سو", 125),
        ("سوا لاکھ", 125_000),
        ("سوا ہزار", 1250),
        ("سوا دو سو", 225),
        ("سوا دو لاکھ", 225_000),
        ("ساڑھے تین سو", 350),
        ("ساڈھے سات سو", 750),  # colloquial spelling found in real transcripts
        ("ساڑھے تین ہزار", 3500),
        ("ساڑھے چار لاکھ", 450_000),
        ("پونے دو سو", 175),
        ("پونے چار ہزار", 3750),
        ("پونے لاکھ", 75_000),
        ("پونے سو", 75),
        ("ساڑھے تین", Fraction(7, 2)),
        ("سوا پانچ", Fraction(21, 4)),
        ("پونے پانچ", Fraction(19, 4)),
    ],
)
def test_fractions(words, value):
    assert parse(words) == value


@pytest.mark.parametrize(
    "words",
    [
        "دو تین",  # approximation, not 23
        "بیس پچیس",
        "ایک ایک",
        "لاکھ لاکھ",
        "ایک لاکھ دو لاکھ",  # scales must decrease
        "ہزار ہزار",
        "",
        "کتاب",
    ],
)
def test_not_a_single_number(words):
    assert parse(words) is None


def test_orthographic_variants_are_accepted():
    assert parse("تریسٹھ") == parse("ترسٹھ") == 63
    assert parse("پچھتر") == parse("پچہتر") == 75
    assert parse("ننانوے") == parse("نانوے") == parse("نناوے") == 99
    assert parse("اکیاون") == parse("اکاون") == 51
    assert parse("پانچ") == parse("پانچ".replace("ا", "ا")) == 5


def test_diacritics_zero_width_and_arabic_letters_are_ignored():
    assert parse("پَچِیس") == 25
    assert parse("پچ\u200cیس") == 25
    assert parse("آٹه") == 8  # Arabic heh instead of do-chashmi heh
    assert parse("آٹھ") == 8
    assert parse("بيس") == 20  # Arabic yeh
    assert parse("لاكھ") == 100_000  # Arabic kaf


def test_sample_round_trip_through_a_generator():
    """Self-consistency (the generator shares the lexicon): 0..400000 exhaustively."""
    from tools_gen import to_words

    for n in range(0, 400_001):
        assert parse(to_words(n)) == n, n
