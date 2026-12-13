# Workspace recipes and import files

## The recipe a tutor writes

A recipe has `boards`, optionally `title` and `tags`. The optional root field `layout` defaults to `portable`. For a desktop-only handout, use `"layout": "desktop"` for closer spacing. A compact handout can overlap on narrow devices. The first board opens first. Each board has a nonempty `blocks` list and can have a `name`, `id` and a minimum `height`. Give boards meaningful short names. The app renames the legacy tab name `Notes` to `Chalkboard`.

| Block kind | Fields | Result |
| --- | --- | --- |
| `heading` | `text`, optional `level` from 1 to 3 | Levels 1 and 2 use the site's supported h2. Level 3 makes a subheading. |
| `text` | `text` | Plain prose. Adjacent prose shares an editable Text box. |
| `bullet` | `items` | Nonempty list of plain strings. |
| `callout` | `text`, optional `label` | A bold label, defaulting to “Key idea”, and a sentence. |
| `math` | Either `latex` or `rows`, optional `labels` | One movable, editable Math box. Each row is one line. |
| `hint`, `next_step`, `explanation`, `answer` | `text` and/or one of `latex` or `rows` | An initially closed reveal button. Use a separate block for each button. |
| `spacer` | Optional `height` in pixels | Breaks a Text box and reserves blank space, 48 px by default. |

Write LaTeX without enclosing dollar signs. Escape backslashes once for JSON. Use `rows` for multi-line work. The first row must contain math. A later `""` gives the student room to continue. Avoid mixing unrelated questions in one Math box.

```json
{"kind":"math","rows":["2x+4=10","2x=6","x=3"],"labels":["Given","Simplify","Conclusion"]}
```

`labels` takes one per row. Valid values are `""`, `Given`, `Simplify`, `Distribute`, `Combine like terms`, `Factor`, `Substitute`, `Apply formula`, `Balance`, `Check` and `Conclusion`. Labels describe what a student is doing. The site controls checking.

For readability, keep each visible prompt brief, move extra detail into a reveal, and break wide derivations into shorter rows. The builder reserves vertical room for phone wrapping. Exact rendering depends on fonts, device width and the chosen Chalk theme. Test unusually long equations or dense paragraphs in the app.

## The workspace a student imports

The builder creates a version 2 backup with `title` (120 UTF-16 units), `tags` (up to 12, 30 units each), `tabs` (1–100), `activeTabId` pointing at a tab, `updatedAt` in UTC and `boardMigration.version` set to 1.

- Each tab stores `id` (1–100 ASCII letters, digits, periods, underscores or hyphens), `name` (30 UTF-16 units), `html`, `ink` with version 2 and an empty objects array, `height` and `boardVersion` 1.
- Board height is 528–52,800 px in steps of 8. Height grows to fit the initial layout. Split the content when it exceeds the maximum. An import file has a 64 MiB limit. Each tab has a separate limit of 67,108,864 UTF-16 units of HTML.
- The site uses positioned objects on the board. Plain paragraphs at the root invoke legacy content migration. Native Text boxes contain prose. Standalone equations use floating Math boxes. Equations inside a reveal stay inline in the guided content.

`validate FILE --generated` checks the builder's initial layout, including vertical collisions and exposed reveals. `validate FILE` checks the outer structure for existing backups. Neither mode replaces the site's sanitizer, MathLive parser or a human review of the lesson. Keep copies of real backups before testing an import.
