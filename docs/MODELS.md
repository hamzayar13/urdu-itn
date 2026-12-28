# Models

Version 0.1 contains **no trained model** and downloads none. Everything is a hand-written grammar (`parser.py`) and context rules (`normalizer.py`).

Why no learned component yet: deciding whether `دو` is "two" or "give" (or `اسی`: "80" or "this very") is the part a model could help with, but it needs sentences labelled by native speakers. The review labels in this repository were assigned by an AI and are too few and too uncertain to train or validate a classifier honestly. The planned route is in `ROADMAP.md`.
