# Data and licences

| what | where it is used | licence | in the repo? |
|---|---|---|---|
| npm `to-words` 7.7.2 (ur-PK locale) | oracle for number-word spellings (`tests/data/reference_words.tsv`, `tools/gen_reference.cjs`) | MIT | only its output (number words), not its code |
| npm `urdu-text-utils` 0.4.10 | second oracle, same file | MIT | only its output |
| ASLP-lab/UrduSpeech, subset `corpus/US-Std`, revision `16dd380cfd9049a3db7f06a98e878086916bf833` | real-transcript scan and review (`tools/scan_corpus.py`) | **not stated on the dataset card** (the Hugging Face metadata has no licence field) | **No.** Downloaded to `~/.cache/urdu-itn/` by the script; only aggregate counts and a few trimmed words of context are committed |

Per the dataset card, UrduSpeech transcripts were generated with Gemini, so they are realistic spoken-Urdu text but not gold text.

The number lexicon (`src/urdu_itn/lexicon.py`) marks which spellings were cross-checked (0–100 and the scale words, against both npm libraries) and which were added by the author without a second source.
