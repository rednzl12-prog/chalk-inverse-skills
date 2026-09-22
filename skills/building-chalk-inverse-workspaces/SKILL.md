---
name: building-chalk-inverse-workspaces
description: Use when creating, converting, or validating an importable Chalk Inverse workspace JSON file from homework, notes, worked examples, STEM explanations, or structured study material.
---

# Building Chalk Inverse Workspaces

## Overview

Create **actual importable `.json` workspace files** for Chalk Inverse. Prefer the bundled structured recipe builder over hand-writing Chalk's persisted HTML.

## Workflow

1. Turn the user's material into a structured recipe with one or more boards.
2. Use only supported recipe block kinds: `heading`, `text`, `math`, `bullet`, `callout`.
3. Keep equations in `math` blocks as LaTeX instead of ASCII when practical.
4. Build:
   ```bash
   python scripts/build_workspace.py recipe.json output.json
   ```
5. Validate:
   ```bash
   python scripts/validate_workspace.py output.json
   ```
6. Give the user the resulting `.json` file, not just a pasted JSON snippet.

## Authoring rules

- Preserve the original problem and the reasoning used to solve it.
- Make the board readable after import; use short sections rather than giant paragraphs.
- Distinguish signed enthalpies, magnitudes, units, assumptions, and conventions explicitly when relevant.
- Do not invent arbitrary HTML, scripts, URLs, or unsupported board-object payloads.
- For diagrams or object types not covered by the safe builder, state that the builder currently targets text/math study boards rather than fabricating unsupported persisted object configs.
- Use multiple boards only when the material benefits from separation.

## References

Read `references/workspace-format.md` when working near schema limits or manually inspecting an export.
