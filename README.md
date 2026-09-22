# Chalk Inverse Skills

Agent skills and deterministic helpers for creating **importable Chalk Inverse JSON artifacts**.

This repository currently ships two sibling skills:

1. **Building Chalk Inverse Workspaces** — turn homework, worked examples, notes, and STEM explanations into `.json` workspaces that can be opened with Chalk Inverse **File → Import**.
2. **Building Chalk Inverse Study Decks** — turn source material into `.json` flashcard decks that match Chalk Inverse's current deck interchange format and pass an educator-quality review instead of producing card-count-driven AI slop.

The builders intentionally target stable interchange surfaces rather than duplicating Chalk Inverse's entire internal application model.

## Quick start

Requirements: Python 3.10+; no third-party Python packages.

### Build a workspace

```bash
python scripts/build_workspace.py \
  examples/recipes/workspace-nh4cl.json \
  /tmp/nh4cl.json

python scripts/validate_workspace.py /tmp/nh4cl.json
```

### Build a study deck

```bash
python scripts/build_deck.py \
  examples/recipes/deck-thermochemistry.json \
  /tmp/thermochemistry.json

python scripts/validate_deck.py /tmp/thermochemistry.json
python scripts/lint_deck_quality.py /tmp/thermochemistry.json --strict
```

A finished deck must satisfy **both**:

- valid Chalk Inverse JSON
- worth studying

See [`card-quality.md`](skills/building-chalk-inverse-study-decks/references/card-quality.md).

## Install as an Agent Skills plugin

### OpenAI Codex

```bash
git clone https://github.com/rednzl12-prog/chalk-inverse-skills.git
cd chalk-inverse-skills
codex plugin marketplace add "$PWD"
```

The Codex manifest lives at `.codex-plugin/plugin.json`; the local marketplace helper is `.agents/plugins/marketplace.json`.

### Claude Code

```bash
claude plugin install https://github.com/rednzl12-prog/chalk-inverse-skills
```

Claude plugin metadata lives under `.claude-plugin/`.

### Other Agent Skills-compatible tools

Copy either folder under `skills/` into the tool's skill directory, or point the tool at this repository if it supports repository-backed Agent Skills.

## Repository layout

```text
skills/
  building-chalk-inverse-workspaces/
  building-chalk-inverse-study-decks/
scripts/
  build_workspace.py
  validate_workspace.py
  build_deck.py
  validate_deck.py
  lint_deck_quality.py
schemas/
examples/
tests/
```

## Why recipes instead of arbitrary HTML?

Chalk Inverse workspaces persist authored board HTML plus specialized object configs. The production application sanitizes and migrates that data. This repository's workspace builder deliberately exposes a much smaller structured surface—headings, text, bullets, callouts, and MathLive LaTeX—so an agent can reliably produce study boards without fabricating unsupported object internals.

Deck files are naturally more structured, so the deck builder maps directly to Chalk Inverse's current schema-1 card/block format.

## Current Chalk Inverse contracts tracked here

Workspace:

- board schema version `1`
- exported backup version `2`
- board height `528..52800`, 8 px steps
- import backup limit up to 100 tabs

Study deck:

- root `type: "chalk-inverse-deck"`
- `schema: 1`
- up to 500 cards
- up to 24 blocks per side
- text/math blocks up to 12,000 chars
- safe embedded raster image/drawing blocks up to 4 MB each
- total card content up to 8 MB
- deck JSON boundary 16 MB

The canonical runtime remains the main [`chalk-inverse`](https://github.com/rednzl12-prog/chalk-inverse) repository. When its persistence contract changes, update this repo's references, validators, schemas, examples, and tests together.

## Testing

```bash
python -m unittest discover -s tests -v
```

Then verify the checked-in examples:

```bash
python scripts/validate_workspace.py examples/workspaces/nh4cl-enthalpy.json
python scripts/validate_deck.py examples/decks/thermochemistry-essentials.json
python scripts/lint_deck_quality.py --strict examples/decks/thermochemistry-essentials.json
```

## License

MIT.
