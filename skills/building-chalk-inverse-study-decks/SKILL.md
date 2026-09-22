---
name: building-chalk-inverse-study-decks
description: Use when creating, converting, improving, or validating Chalk Inverse flashcards, study decks, notecards, or deck JSON from notes, chapters, lectures, problem sets, formulas, or reference material.
---

# Building Chalk Inverse Study Decks

## Overview

Create **importable Chalk Inverse deck `.json` files** that are both schema-valid and worth studying. A deck is not complete merely because it imports.

## Required workflow

1. Identify the learning structure in the source: core ideas, relationships, equations, distinctions, mechanisms, procedures, exceptions, misconceptions, and representative applications.
2. Author a structured deck recipe.
3. Build:
   ```bash
   python scripts/build_deck.py recipe.json deck.json
   ```
4. Validate:
   ```bash
   python scripts/validate_deck.py deck.json
   ```
5. Run quality lint:
   ```bash
   python scripts/lint_deck_quality.py deck.json --strict
   ```
6. Review the whole deck against `references/card-quality.md`.
7. Give the user the actual `.json` file.

## Core rule

**A flashcard should test a useful act of recall, not merely preserve a piece of text.**

Prefer fewer excellent cards over quota-driven paraphrase spam. Do not chop a source every N sentences, convert every heading into “What is…?”, or copy textbook paragraphs onto backs.

Use `math` blocks for symbolic relationships. Keep every card self-contained after shuffle.

## References

- `references/deck-format.md` — interchange schema and limits
- `references/card-quality.md` — educator-quality authoring contract
