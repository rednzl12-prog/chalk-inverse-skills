# AGENTS.md

This repository packages Agent Skills and deterministic helpers for Chalk Inverse JSON interchange.

Before changing schemas or validators, verify the corresponding contract in the current `rednzl12-prog/chalk-inverse` source. Treat the production app as authoritative.

Keep the two quality gates distinct:

1. **Machine validity** — the file matches Chalk Inverse's accepted interchange constraints.
2. **Educational quality** — study decks satisfy `skills/building-chalk-inverse-study-decks/references/card-quality.md`.

Do not weaken validation merely to make an example pass. Do not add arbitrary workspace HTML/object generation without verifying the live Chalk sanitizer/object model. Run `python -m unittest discover -s tests -v` and validate/lint checked-in examples before committing.
