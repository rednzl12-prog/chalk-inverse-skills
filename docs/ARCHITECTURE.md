# Architecture

`chalk-inverse-skills` intentionally has two layers.

## Agent layer

The `skills/` folders teach an agent when and how to turn user material into a Chalk artifact. The study-deck skill carries educational judgment that cannot be reduced to schema checks: atomicity, cue quality, card-type balance, misconception handling, and deck-level signal-to-noise.

## Deterministic layer

The repository commands under `scripts/` handle the following constraints.

- structured recipe → workspace JSON
- structured recipe → deck JSON
- workspace structure validation
- deck structure/content validation
- heuristic deck-quality warnings

This separation prevents prose instructions from becoming the only guard against malformed JSON while also preventing a schema validator from being mistaken for a pedagogy evaluator.

The main Chalk Inverse runtime is authoritative. This repository should track stable import/export boundaries rather than mirror every internal UI object.

## Workspace compatibility

The standalone [Python file](../skills/building-chalk-inverse-workspaces/scripts/chalk_workspace.py) lives alongside the workspace skill. The repository CLIs import the same code. A tutor can run one attachment without a checkout, a package install or network access.

V252 served on 2026-12-13 accepted the old backup envelope but migrated loose text into overlapping boxes. The builder now mirrors the small native subset used by the site's Learn boards. When the website changes, check these paths at the **deployed** revision of [chalk-inverse](https://github.com/rednzl12-prog/chalk-inverse).

| Production source | Check |
| --- | --- |
| `board-model.js` | Board schema version, height limits and step |
| `app.js` | `normalizeDocument`, `sanitizeAndNormalizeHtml`, `migrateDirectFlowContent`, `wireGuidedBlock`, import and export limits |
| `learning-board.js` | Text box markup, MathLive row separators and labels, hidden practice content |

The builder escapes all recipe strings, estimates room for wrapped text on narrow screens and uses the site's auto-width behavior for Math boxes. Geometry checks cover the initial saved positions. Rendering, math syntax and reveal growth also need a browser check. Neither JSON Schema nor a successful import toast proves that the result is usable.

## Browser regression check

With Node.js and Playwright available, run `node tests/workspace_browser.cjs` from the repository root. It reads only checked-in examples, opens the live site in fresh Chromium contexts with service workers disabled, exercises every tab at 1280 and 375 px, opens the guided content, checks field errors and overlap, edits text and math on desktop, then exports and imports again. The test never uses your browser profile.

Set `CHALK_URL` to a local instance for offline testing. `PLAYWRIGHT_MODULE` and `CHROME_PATH` can point at existing installations. The regular Python CI suite runs without network or browser dependencies. Run the browser check again when updating the builder for another site release.
