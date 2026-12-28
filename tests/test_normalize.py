"""End-to-end behaviour of normalize(): policy, entities, formatting, safety."""

import pytest

from urdu_itn import explain, normalize


@pytest.mark.parametrize(
    "src,expected",
    [
        ("پچیس ہزار روپے", "25000 روپے"),
        ("دو ہزار پچیس میں", "2025 میں"),
        ("ڈھائی سو روپے", "250 روپے"),
        ("سو روپے", "100 روپے"),
        ("لاکھ روپے", "100000 روپے"),
        ("اسی روپے", "80 روپے"),
        ("بہتر روپے", "72 روپے"),
        ("انیس سو پچانوے", "1995"),
        ("ایک کروڑ تئیس لاکھ پینتالیس ہزار چھ سو اٹھہتر", "12345678"),
        ("سوا دو لاکھ روپے", "225000 روپے"),
        ("ڈیڑھ گھنٹہ", "1.5 گھنٹہ"),
        ("دو دن بعد", "2 دن بعد"),
        ("پانچ کلو آٹا", "5 کلو آٹا"),
        ("پچاس فیصد", "50 فیصد"),
        ("منفی پانچ ہزار", "-5000"),
    ],
)
def test_numbers(src, expected):
    assert normalize(src) == expected


@pytest.mark.parametrize(
    "src,expected",
    [
        ("ساڑھے تین بجے", "3:30 بجے"),
        ("سوا پانچ بجے ملتے ہیں", "5:15 بجے ملتے ہیں"),
        ("پونے چھ بجے", "5:45 بجے"),
        ("پونے ایک بجے", "12:45 بجے"),
        ("ڈیڑھ بجے", "1:30 بجے"),
        ("ڈھائی بجے", "2:30 بجے"),
        ("دو بجے", "2 بجے"),
        ("ایک بجے", "1 بجے"),
        ("تین بج کر دس منٹ", "3:10"),
        ("دس بجکر پندرہ منٹ پر", "10:15 پر"),
    ],
)
def test_clock_times(src, expected):
    assert normalize(src) == expected


@pytest.mark.parametrize(
    "src",
    [
        "اس کے سوا کچھ نہیں",  # سوا = "except", not 1.25
        "اسی لیے آیا",  # اسی = "this very", not 80
        "یہ بہتر ہے",  # بہتر = "better", not 72
        "مجھے پانی دو",  # دو = "give", not 2
        "ایک آدمی آیا",  # ایک = "a", not 1
        "ایک دن میں نے",  # article, not a count
        "آپ سو جائیں",  # سو = "sleep"
        "دو تین دن",  # approximation
        "پچیس تیس روپے",  # range
        "چار پانچ بجے",  # range
        "ٹھیک ہے خود کو ہم بدلتے ہیں",
        "",
        "   ",
    ],
)
def test_ordinary_words_are_left_alone(src):
    assert normalize(src) == src


def test_phone_cnic_and_digit_runs():
    phone = "صفر تین صفر صفر ایک دو تین چار پانچ چھ سات"
    assert normalize(phone) == "03001234567"
    # ڈبل / ٹرپل repeat the next digit: "صفر تین ڈبل صفر" is 0300
    assert normalize("صفر تین ڈبل صفر ایک دو تین چار پانچ چھ سات") == "03001234567"
    assert normalize("نمبر ہے صفر تین ڈبل صفر ایک دو تین چار پانچ چھ") == "نمبر ہے 0300123456"
    assert normalize("ٹرپل ایک دو تین چار پانچ چھ") == "11123456"
    assert normalize(phone, phone="dash") == "0300-1234567"
    # 13 spoken digits -> CNIC layout 35202-1234567-1
    cnic = "تین پانچ دو صفر دو ایک دو تین چار پانچ چھ سات ایک"
    assert normalize(cnic) == "35202-1234567-1"
    assert normalize(cnic, cnic_dashes=False) == "3520212345671"


def test_counting_runs_and_short_digit_runs_are_not_phone_numbers():
    src = "ایک دو تین چار پانچ چھ سات"
    assert normalize(src) == src
    assert normalize("تین چار پانچ") == "تین چار پانچ"


def test_decimals():
    assert normalize("تین اعشاریہ چودہ") == "3.14"
    assert normalize("پانچ اعشاریہ صفر دو") == "5.02"
    assert normalize("منفی دو اعشاریہ پانچ") == "-2.5"


def test_formatting_options():
    assert normalize("پچیس ہزار روپے", digits="urdu") == "۲۵۰۰۰ روپے"
    assert normalize("پچیس ہزار روپے", group="international") == "25,000 روپے"
    assert normalize("سوا لاکھ روپے", group="lakh") == "1,25,000 روپے"
    assert normalize("بارہ کروڑ روپے", group="lakh") == "12,00,00,000 روپے"
    assert normalize("پانچ سو روپے", currency="rs") == "Rs 500"
    assert normalize("پچاس فیصد", percent="symbol") == "50%"


def test_punctuation_and_surrounding_text_are_preserved():
    assert normalize("قیمت پچیس ہزار۔") == "قیمت 25000۔"
    assert normalize("(دو سو) روپے، اور") == "(200) روپے، اور"
    assert normalize("Hello OK دو سو روپے 25") == "Hello OK 200 روپے 25"
    assert normalize("پچیس، ہزار روپے") == "پچیس، 1000 روپے"  # punctuation splits phrases
    assert normalize("line one\nدو سو روپے\n") == "line one\n200 روپے\n"


def test_modes():
    assert normalize("ایک دن", mode="all") == "1 دن"
    assert normalize("دو تین دن", mode="all") == "2 3 دن"
    assert normalize("سو", mode="all") == "100"
    # strict only converts structural phrases and money / percent / clock
    assert normalize("دو دن", mode="strict") == "دو دن"
    assert normalize("پانچ کلو", mode="strict") == "پانچ کلو"
    assert normalize("دو سو", mode="strict") == "200"
    assert normalize("دو روپے", mode="strict") == "2 روپے"
    with pytest.raises(ValueError):
        normalize("دو", mode="nope")


def test_idempotent():
    samples = [
        "پچیس ہزار روپے اور ساڑھے تین بجے",
        "صفر تین صفر صفر ایک دو تین چار پانچ چھ سات",
        "اسی لیے اسی روپے",
        "تین اعشاریہ چودہ",
    ]
    for s in samples:
        once = normalize(s)
        assert normalize(once) == once


def test_explain_reports_each_change_with_a_rule():
    src = "دو سو روپے اور ساڑھے تین بجے"
    changes = explain(src)
    assert [c.replacement for c in changes] == ["200", "3:30 بجے"]
    assert changes[0].original == "دو سو"
    assert changes[0].rule.startswith("number")
    assert changes[1].rule == "clock"
    # applying them by hand reproduces normalize()
    out, last = [], 0
    for c in changes:
        out += [src[last : c.start], c.replacement]
        last = c.end
    out.append(src[last:])
    assert "".join(out) == normalize(src)


def test_diacritics_and_variants_in_running_text():
    assert normalize("پَچّیس ہَزار روپے") == "25000 روپے"
    assert normalize("پچ\u200cیس ہزار روپے") == "25000 روپے"
    assert normalize("ترسٹھ روپے") == "63 روپے"


def test_existing_digits_are_never_combined_with_words():
    # "20 لاکھ" already is a number; we must not print "20 100000"
    assert normalize("جرمانہ 20 لاکھ روپے تک") == "جرمانہ 20 لاکھ روپے تک"
    assert normalize("20 دو سو روپے") == "20 دو سو روپے"
    assert normalize("۲۰ لاکھ روپے") == "۲۰ لاکھ روپے"


def test_ranges_are_converted_together_or_not_at_all():
    assert normalize("آٹھ سے دس منٹ") == "8 سے 10 منٹ"
    assert normalize("سولہ سے سترہ سال") == "16 سے 17 سال"
    assert normalize("پانچ اور چھ سال") == "5 اور 6 سال"
    assert normalize("تین کلو اور دو لیٹر") == "3 کلو اور 2 لیٹر"
    # shared scale word: 40 or 40 lakh?  ambiguous, so both stay as words
    assert normalize("چالیس سے پچاس لاکھ روپے") == "چالیس سے پچاس لاکھ روپے"


def test_found_on_real_transcripts_homograph_before_time_span():
    # found while reviewing real transcripts: these are ordinary words
    assert normalize("اسی دن آؤ گی") == "اسی دن آؤ گی"  # "the same day"
    assert normalize("اسی سال") == "اسی سال"
    assert normalize("اسی نمبر پر") == "اسی نمبر پر"
    assert normalize("بہتر سال") == "بہتر سال"
    # ... but with money/percent/measure units they are numbers
    assert normalize("اسی روپے") == "80 روپے"
    assert normalize("اسی فیصد") == "80 فیصد"
    assert normalize("بہتر کلو") == "72 کلو"
    assert normalize("اسی کلو") == "80 کلو"


def test_a_small_word_after_the_last_scale_can_belong_to_a_time_span():
    assert normalize("اسی ارب دس سال میں") == "80000000000 10 سال میں"
    assert normalize("اسی ارب دس روپے") == "80000000010 روپے"
    assert normalize("دو ہزار پانچ سو سال") == "2500 سال"


def test_broad_mode_converts_isolated_unambiguous_numerals_only():
    assert normalize("سات پروازیں روانہ ہوئیں") == "سات پروازیں روانہ ہوئیں"  # default is precision-first
    assert normalize("سات پروازیں روانہ ہوئیں", mode="broad") == "7 پروازیں روانہ ہوئیں"
    assert normalize("پچاس تولے", mode="broad") == "50 تولے"
    # still never touches ordinary words or names, approximations or lists
    for s in ["ایک پڑھی لکھی لڑکی", "انیس بھائی آئے", "نواسی سے ملے", "تین چار لگتے ہیں", "چھ سات اور آٹھ فروری", "دو طرفہ تعلقات", "ڈیڑھ ہوشیار"]:
        assert normalize(s, mode="broad") == s, s


def test_found_on_real_transcripts_code_switching_homographs():
    # Punjabi "دس" = "tell", English "this" written in Urdu script, "بیس" = "base"
    for s in ["مینوں اے دس تینوں منڈا کیسا لگا اے", "دس از دا بیسٹ اپشن", "بیس البیس وہ اسے اٹھا کر"]:
        assert normalize(s, mode="broad") == s, s
    assert normalize("دس منٹ", mode="broad") == "10 منٹ"  # next to a unit it is a number
    assert normalize("ڈھائی تین سیکنڈ", mode="broad") == "ڈھائی تین سیکنڈ"  # approximation, not "ڈھائی 3"
