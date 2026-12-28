# Roadmap

1. **Native-speaker review** of the lexicon variants and of the rule decisions. Nothing else should be trusted for money or legal text before this.
2. A **labelled set of ambiguous words** (`ایک دو سو اسی بہتر نو دس`) from native speakers, then test whether a small learned classifier beats the context rules. Only ship it if it does, with the numbers.
3. Dates (`نو مئی` → `9 مئی`), ordinals (`پہلا`), and `N لاکھ` forms with digits already present.
4. Roman Urdu number words, and mixed Urdu/English speech (`ٹو تھاؤزنڈ`).
5. Streaming API for ASR pipelines; PyPI release.
