# Results

All numbers below were produced by the scripts in `tools/` and the tests in `tests/`. Re-run them to check.

## 1. Number words against independent generators

`tests/data/reference_words.tsv` holds 4,767 numbers (every number 0–2000, 350 seeded random numbers for each length from 3 to 11 digits, and the boundary values; see `tools/gen_reference.cjs`), each written out by two independent generators: npm `to-words` (ur-PK locale, MIT) and `urdu-text-utils` (MIT).

- Phrases parsed correctly: **9,534 of 9,534** (both generators, all rows).
- The two generators spell 317 of the numbers differently from each other. The differences found: `تریسٹھ`/`ترسٹھ` (63), `پچھتر`/`پچہتر` (75), `ننانوے`/`نانوے` (99), and 10¹¹ as `ایک سو ارب` versus `ایک کھرب`. The parser accepts both spellings of each.

## 2. Exhaustive grammar check

`python tools/exhaustive_check.py 10000000`: every n in 0 … 9,999,999 is written out by `tests/tools_gen.py` and parsed back. Mismatches: **0** (173 s). The generator shares the library's lexicon, so this checks the grammar (hundreds, scales, ordering), not word spellings.

## 3. Real transcripts

Source: `ASLP-lab/UrduSpeech` at revision `16dd380cfd9049a3db7f06a98e878086916bf833`, subset `corpus/US-Std` (21 transcript files, short and long clips).

- 32,588 utterances, 607,704 words.
- 192 utterances (0.6%) already contain an ASCII digit.

Changes made per mode (`docs/corpus_stats.json`):

| mode | utterances changed | conversions | of which clock times |
|---|---|---|---|
| strict | 470 | 700 | 90 |
| balanced | 957 | 1,382 | 90 |
| broad | 1,296 | 2,026 | 90 |
| all | 5,450 | 9,105 | 95 |

Occurrences of the words that are also ordinary words, and how many each mode converted (single-token conversions only):

| word | occurrences | balanced | broad | all |
|---|---|---|---|---|
| ایک | 4,352 | 47 | 47 | 4,265 |
| دو | 1,337 | 129 | 137 | 1,234 |
| سو | 544 | 35 | 35 | 266 |
| اسی | 587 | 2 | 2 | 574 |
| بہتر | 145 | 0 | 0 | 145 |
| نو | 133 | 20 | 20 | 110 |
| سوا | 65 | 0 | 0 | 0 |
| دس | 167 | 55 | 55 | 135 |
| بیس | 100 | 19 | 22 | 89 |
| انیس | 26 | 0 | 0 | 17 |
| نواسی | 3 | 0 | 0 | 2 |
| چون | 3 | 3 | 3 | 3 |

`all` mode turns 4,265 of the 4,352 occurrences of `ایک` into "1" and 574 of 587 `اسی` into "80". Most of those are the article or "this very"; that is why it is not the default.

## 4. Manual review of conversions

I (Claude) reviewed random samples of the conversions and labelled each one. These are not native-speaker labels. Details and the wrong cases are in `docs/annotations/review_rounds.json`.

| sample | n | correct | 95% interval |
|---|---|---|---|
| balanced, round 1 (before any fix) | 150 | 148 | 95.3–99.6% |
| balanced, round 2 (after round-1 fixes) | 100 | 95 | 88.8–97.8% |
| balanced, round 3 (after round-2 fixes) | 100 | 99 | 94.6–99.8% |
| broad-only extras | 100 | 95 | 88.8–97.8% |

The rounds are not independent: each fix answered errors found in the previous round, and the fixes after round 3 and after the broad review were not re-sampled. Treat "99/100" as "the last review found one error in 100", not as a guaranteed accuracy.

What `all` mode adds on top of `balanced`, 100 sampled: about 59 ordinary words or names, about 15 real numbers, about 10 approximate pairs/idioms, about 16 ambiguous.

Rough coverage: with 15% (9.3–23.3%) of the ~7,700 `all`-only conversions being real numbers, `balanced` finds roughly 55% of the genuine numerals (43–66%), and `broad` roughly 80%.
