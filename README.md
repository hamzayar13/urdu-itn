# urdu-itn

Inverse text normalization for Urdu: turns the way people *say* numbers into the way people *write* them.

```
قیمت پچیس ہزار روپے ہے                       →  قیمت 25000 روپے ہے
ساڑھے تین بجے ملتے ہیں                       →  3:30 بجے ملتے ہیں
ڈھائی لاکھ کی موٹر سائیکل                    →  250000 کی موٹر سائیکل
سوا دو سو روپے                               →  225 روپے
انیس سو پچانوے میں                           →  1995 میں
صفر تین صفر صفر ایک دو تین چار پانچ چھ سات   →  03001234567
تین اعشاریہ چودہ                             →  3.14
اسی لیے اسی روپے دیے                         →  اسی لیے 80 روپے دیے      (اسی = "this very" / 80)
اس کے سوا کچھ نہیں                           →  اس کے سوا کچھ نہیں        (سوا = "except" / 1.25)
مجھے پانی دو                                 →  مجھے پانی دو             (دو = "give" / 2)
```

Urdu speech recognizers write numbers as words (`پچیس ہزار`), but forms, invoices, subtitles and search want digits. The hard part is not `پچیس ہزار`; it is the words that are *also* ordinary words (`ایک` "a/one", `دو` "give/two", `سو` "sleep/100", `اسی` "this very/80", `بہتر` "better/72", `سوا` "except/¼ more") and the Pakistani spoken idioms (`ساڑھے`, `پونے`, `ڈیڑھ`, `ڈھائی`, `ڈبل صفر`). This library handles both, in running sentences, with no dependencies.

**Status: v0.1 prototype.** Rule-based, pure Python (3.9+), 109 tests. Not a learned model. See [what is new and what is not](#what-is-new-and-what-is-not) and [limits](#limits-read-this).

## Use

```bash
pip install .            # no dependencies
urdu-itn "ڈیڑھ ہزار روپے"          # 1500 روپے
echo "پانچ سو روپے" | urdu-itn --currency rs      # Rs 500
urdu-itn --json "ساڑھے تین بجے"     # every change, with the rule that made it
```

```python
from urdu_itn import normalize, explain, parse

normalize("دو ہزار پچیس میں")                      # '2025 میں'
normalize("پچیس ہزار روپے", digits="urdu", group="international")   # '۲۵,۰۰۰ روپے'
parse("سوا دو لاکھ")                                # 225000   (None if it is not entirely one number)
explain("دو سو روپے")                               # [Change(start=0, end=5, original='دو سو', replacement='200', rule='number:unit:money')]
```

### What it converts

| Spoken | Written | Notes |
|---|---|---|
| `پچیس ہزار پانچ سو` | `25500` | 0–99, `سو`, `ہزار`, `لاکھ`, `کروڑ`, `ارب`, `کھرب`, `نیل`, `پدم` |
| `ڈیڑھ سو`, `ڈھائی ہزار` | `150`, `2500` | 1.5 and 2.5 times a hundred or a scale |
| `سوا دو لاکھ`, `ساڑھے تین سو`, `پونے چار ہزار` | `225000`, `350`, `3750` | ¼ more, ½ more, ¼ less |
| `ساڑھے تین بجے`, `پونے ایک بجے`, `تین بج کر دس منٹ` | `3:30 بجے`, `12:45 بجے`, `3:10` | clock times |
| `ڈبل صفر تین ڈبل صفر ایک دو تین چار پانچ` | `0030012345` | spoken digit strings of 7+ digits; `ڈبل`/`ٹرپل` repeat the next digit; a 13-digit string becomes a CNIC, `35202-1234567-1` |
| `تین اعشاریہ چودہ`, `منفی پانچ ہزار` | `3.14`, `-5000` | decimals, negatives |

Python options: `digits="urdu"` (۰–۹), `group="international"|"lakh"`, `currency="rs"`, `percent="symbol"`, `phone="dash"`, `cnic_dashes=False`. The CLI has the same options except `--cnic_dashes`.

### Modes

| mode | converts | when to use |
|---|---|---|
| `strict` | multi-word numbers (`دو سو`, `ایک ہزار`), money, percent, clock times | you cannot tolerate a wrong digit |
| `balanced` *(default)* | strict + a number right before a unit word (`دو دن`, `پانچ کلو`) | normal use |
| `broad` | balanced + isolated unambiguous numerals (`سات پروازیں`, `پچاس تولے`) | you want more coverage and accept a few more mistakes |
| `all` | every number word, including the ambiguous ones | experiments only: **most of what it adds is wrong** (see below) |

## How well does it work?

Measured on real Urdu transcripts: 32,588 utterances / 607,704 words of the `US-Std` subset of [ASLP-lab/UrduSpeech](https://huggingface.co/datasets/ASLP-lab/UrduSpeech) (pinned revision; only 192 utterances, 0.6%, contain a digit, so the numbers are written as words, which is exactly the input this tool is for). Full numbers in [docs/RESULTS.md](docs/RESULTS.md).

| check | result |
|---|---|
| Number words vs two independent generators (npm `to-words` ur-PK and `urdu-text-utils`), 4,767 numbers up to 10¹¹ | **0 failures** in 9,534 phrases |
| Every number 0 – 9,999,999 round-trips through the grammar | **0 mismatches** (self-consistency, same lexicon) |
| `balanced` conversions on real transcripts, last review round (n=100) | **99 correct** (95% interval 94.6–99.8%) |
| `balanced` conversions, three rounds in order: 148/150, 95/100, 99/100 | each round found real bugs, all fixed (see below) |
| `broad`-only extra conversions (n=100) | 95 correct before the last fixes |
| what `all` mode adds on top of `balanced` (n=100) | about 59 ordinary words or names, about 15 real numbers, about 10 approximations, about 16 ambiguous |

Real bugs the transcript review found, now fixed and covered by tests: `اسی دن` ("that very day") became "80 days"; `بہتر سال` became "72 years"; `20 لاکھ` became "20 100000"; `ساڈھے سات سو` (Punjabi spelling) lost its half; `اسی ارب دس سال` fused the "ten" of "ten years" into the number; Punjabi `دس` ("tell") and English "this" written as `دس` became 10; `نواسی` ("granddaughter") and the name `انیس` are now treated as ambiguous words too. The list is in [docs/annotations/review_rounds.json](docs/annotations/review_rounds.json).

**Rough coverage estimate:** the `all`-only sample suggests about 15% (9–23%) of the ~7,700 conversions that only `all` mode makes are real numbers. That puts `balanced` at roughly 55% of the genuine numerals in this speech (plausible range 43–66%) and `broad` at roughly 80%. It is a coarse estimate from one 100-item sample.

## What is new and what is not

- **Not new:** inverse text normalization (NVIDIA NeMo; `indic-punct`, which does not cover Urdu); Urdu digits→words libraries; a words→number function for isolated phrases (the JS package `urdutools` has `wordsToNumber`).
- **What this adds, as far as I could find on 2026-12-19:** an open-source, dependency-free Urdu ITN that works *inside running sentences*, with handling of the words that are also ordinary words, the Pakistani spoken idioms (`سوا/ساڑھے/پونے/ڈیڑھ/ڈھائی`, clock times, `ڈبل/ٹرپل` phone digits, CNIC), and a published error analysis on real speech transcripts. I did not find another with all of these; that is not proof that none exists.
- **Not a model.** Version 0.1 is a hand-written grammar plus context rules. There is no learned component, and I make no claim that one would do better. A learned disambiguator needs labelled data from native speakers, which I did not have ([docs/MODELS.md](docs/MODELS.md)).

## Limits (read this)

- **The review labels are mine (an AI's), not a native-speaker linguist's.** The accuracy numbers are indicative. A native speaker should review `tests/data` and the lexicon before this is used where a wrong digit has a cost.
- The number words 0–100 and the scale words were cross-checked against two independent generators. The extra spelling variants (e.g. `اکاون`, `ساڈھے`) were added by me and were not cross-checked.
- The transcripts come from an LLM-assisted pipeline (per the dataset card), so they are not gold text. The dataset card states no licence, so no transcript text is in this repository: `tools/scan_corpus.py` downloads it and only counts are committed.
- Not handled yet: dates (`نو مئی` stays as words), ordinals (`پہلا`), Roman Urdu. A phrase glued to digits already in the text (`20 لاکھ`) is left alone. Two numbers side by side (`دو تین دن`, `تین چار دن`) are deliberately left alone because they mean "a few".
- `ایک` is converted only as part of a larger number or next to a unit (`ایک کلو`, `ایک ہزار`); `وہ ایک آدمی تھا` is left as written. That is on purpose (it is the article in about 99% of its 4,352 occurrences here), but it means some real "1"s are missed.

## Reproduce

```bash
pip install -e . pytest && pytest                  # 109 tests
python tools/exhaustive_check.py 10000000          # ~3 minutes
python tools/scan_corpus.py                        # downloads the transcripts, writes docs/corpus_stats.json
node tools/gen_reference.cjs                       # needs: npm install to-words urdu-text-utils (regenerates the oracle fixture)
```

Licence: MIT. See [docs/DATA.md](docs/DATA.md) for the data and licences, [ROADMAP.md](ROADMAP.md) for what is next.
