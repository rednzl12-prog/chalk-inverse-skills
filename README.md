# Chalk Inverse Skills

Agent skills and deterministic helpers for creating **importable Chalk Inverse JSON artifacts**.

This repository currently ships two sibling skills:

1. **Building Chalk Inverse Workspaces** — turn homework, worked examples, notes, and STEM explanations into `.json` workspaces that can be opened with Chalk Inverse **File → Import**.
2. **Building Chalk Inverse Study Decks** — turn source material into `.json` flashcard decks that match Chalk Inverse's current deck interchange format and pass an educator-quality review instead of producing card-count-driven AI slop.

The builders intentionally target stable interchange surfaces rather than duplicating Chalk Inverse's entire internal application model.

## Study with a tutor

**[Open the ChatGPT tutor guide](docs/CHATGPT.md)** for the single-file attachment and a prompt you can copy. To try the result immediately, download the [Calculus I practice workspace](examples/workspaces/calculus-final.json) and use **File → Import** at [Chalk Inverse](https://chalkinverse.com/).

**Version 0.3.0** targets Chalk Inverse V252. In addition to editable text, Math boxes and guided practice, the [workspace builder](skills/building-chalk-inverse-workspaces/references/workspace-format.md#graphs-and-tables) supports Cartesian, polar and parametric graphs, adjustable parameters, editable data tables and linked function values.

A linked table updates after you edit its source formula. A graph of measured points keeps a snapshot until you choose **Refresh from source Table**. V252 leaves a linked table unchanged during on-card slider moves, so the builder accepts linked tables for fixed functions only.

If you use the single-file helper in a tutor chat, replace the old attachment when you update. Existing recipes can be rebuilt to use the native layout.

## Quick start

Requirements: Python 3.10+; no third-party Python packages.

### Build a workspace

```bash
python scripts/build_workspace.py examples/recipes/workspace-calc-final.json practice.json
python scripts/validate_workspace.py practice.json --generated
```

Edit the [recipe](examples/recipes/workspace-calc-final.json) to change the questions. Import the resulting `practice.json`. See the [block reference](skills/building-chalk-inverse-workspaces/references/workspace-format.md) and [recipe schema](schemas/workspace-recipe.schema.json). For the outer structure of an existing website export use `validate_workspace.py FILE` without `--generated`.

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
codex plugin marketplace add rednzl12-prog/chalk-inverse-skills
codex plugin add chalk-inverse-skills@chalk-inverse-skills
```

For a local clone, use the absolute repository path instead of the GitHub name in the first command. If you already copied the workspace skill by hand, replace the whole folder including `scripts/` and `references/`. Use a single installation to avoid loading stale instructions.

### Claude Code

```bash
claude plugin install https://github.com/rednzl12-prog/chalk-inverse-skills
```

Claude plugin metadata lives under `.claude-plugin/`.

### Other Agent Skills-compatible tools

The [workspace skill](skills/building-chalk-inverse-workspaces) is self-contained. Copy the entire folder into your skills directory. The study-deck tools still use the repository-level `scripts/` folder.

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

Chalk Inverse workspaces persist authored board HTML plus specialized object configs. The production application sanitizes and migrates that data. This repository's workspace builder deliberately exposes a much smaller structured surface—text, MathLive LaTeX, guided reveals, native graphs and tables—so an agent can reliably produce study boards without fabricating unsupported object internals.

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
python scripts/validate_workspace.py examples/workspaces/nh4cl-enthalpy.json --generated
python scripts/validate_workspace.py examples/workspaces/calculus-final.json --generated
python scripts/validate_deck.py examples/decks/thermochemistry-essentials.json
python scripts/lint_deck_quality.py --strict examples/decks/thermochemistry-essentials.json
```

For a real browser check, run `node tests/workspace_browser.cjs` with Python, Playwright and Chromium installed. It opens the deployed site in disposable browser contexts. See the [test notes](docs/ARCHITECTURE.md).

## License

MIT.
