# Chalk Inverse Skills

Portable agent skills and deterministic tools for creating files that import into [Chalk Inverse](https://chalkinverse.com).

The repository currently contains two sibling skills:

- **building-chalk-inverse-workspaces** — turn homework problems, worked solutions, notes, and explanations into importable Chalk Inverse workspace JSON.
- **building-chalk-inverse-study-decks** — turn source material into importable study decks with an explicit educator-quality standard designed to avoid AI flashcard slop.

The core design is **shared builders + validators, thin runtime packaging**. Codex, Claude Code, and other Agent Skills-compatible tools read the same skill bodies and produce the same interchange files.

## Quick start

Clone the repository and use the Python tools directly; they require only the Python standard library.

```bash
git clone https://github.com/rednzl12-prog/chalk-inverse-skills.git
cd chalk-inverse-skills

python scripts/build_workspace.py examples/recipes/workspace-nh4cl.json /tmp/nh4cl.json
python scripts/validate_workspace.py /tmp/nh4cl.json

python scripts/build_deck.py examples/recipes/deck-thermochemistry.json /tmp/thermochemistry.json
python scripts/validate_deck.py /tmp/thermochemistry.json
python scripts/lint_deck_quality.py /tmp/thermochemistry.json --strict
```

Expected gates:

```text
VALID Chalk Inverse workspace
VALID Chalk Inverse deck
QUALITY PASS
```

## Codex

The repository includes `.codex-plugin/plugin.json` and a local marketplace descriptor.

```bash
git clone https://github.com/rednzl12-prog/chalk-inverse-skills.git
cd chalk-inverse-skills
codex plugin marketplace add "$PWD"
```

Then install/enable the `chalk-inverse-skills` plugin from that marketplace and restart Codex if needed.

For a manual skill install, copy the desired `skills/<name>/` folder **and keep this repository's `scripts/` directory available**, because the skill intentionally uses the shared validators/builders instead of duplicating them.

## Claude Code

This repository includes `.claude-plugin/plugin.json` plus a marketplace descriptor. A typical install is:

```bash
claude plugin install https://github.com/rednzl12-prog/chalk-inverse-skills
```

Agent Skills-compatible clients can also load the skill folders under `skills/` directly.

## Workspace builder

The workspace builder accepts a recipe instead of arbitrary HTML. Supported block types are:

```text
heading  text  bullet  math  spacer
```

That keeps generated files small, inspectable, and inside a conservative subset of Chalk's authored-content model. See `skills/building-chalk-inverse-workspaces/references/workspace-format.md`.

## Study-deck builder

Chalk's current deck root is `type: "chalk-inverse-deck"`, `schema: 1`. Cards use front/back arrays of normalized blocks (`text`, `math`, embedded raster `image`/`drawing`, or known Chalk sticker ids).

The deck skill has **two gates**:

1. valid Chalk JSON
2. worth studying

The second gate is documented in `skills/building-chalk-inverse-study-decks/references/card-quality.md`. It emphasizes atomic retrieval, mechanisms, comparisons, applications, equation interpretation, misconceptions, shuffle independence, concise answers, and intentional rather than accidental redundancy.

The deterministic linter catches obvious slop such as duplicate fronts, shuffle-dependent cues, very long prose blocks, and decks dominated by shallow definition prompts. It is intentionally not a substitute for an educational judgment pass.

## Examples

- `examples/workspaces/nh4cl-enthalpy.json` — the NH4Cl enthalpy-of-solution worked problem.
- `examples/decks/thermochemistry-essentials.json` — a small conceptual thermochemistry deck demonstrating multiple retrieval types.
- `examples/recipes/` — the structured source recipes used to generate both examples.

## Validation and tests

```bash
python -m unittest discover -s tests -v
```

CI runs the same tests and validates the checked-in examples.

## Compatibility policy

The Chalk Inverse application source is the final authority. This project intentionally mirrors only the portable interchange contract it needs. When Chalk changes its document or deck schema, update the builders, references, schemas, examples, and tests together.
