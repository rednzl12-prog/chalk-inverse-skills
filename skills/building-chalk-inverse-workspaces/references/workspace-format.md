# Chalk Inverse workspace format

This reference tracks the current Chalk Inverse workspace contract used by the builder.

## Root

A workspace is an object containing:

- `title`: string, up to 120 chars
- `tags`: up to 12 strings, 30 chars each
- `tabs`: non-empty array
- `activeTabId`: id of an existing tab
- `updatedAt`: ISO timestamp
- `backupVersion`: `2` for exported backup-style files
- `boardMigration`: `{ "version": 1 }` may be present

## Board/tab

Each current board uses:

```json
{
  "id": "board-example",
  "name": "Chalkboard",
  "html": "<p>...</p>",
  "ink": { "version": 2, "objects": [] },
  "height": 528,
  "boardVersion": 1
}
```

Current source constraints:

- ids: `[A-Za-z0-9._-]`, max 100 chars
- names: max 30 chars
- height: 528–52800 px, in 8 px steps
- board schema version: 1
- import backup: up to 100 tabs
- import backup file limit: 64 MiB
- import tab HTML boundary: 64 MiB

The production app performs additional HTML sanitization and drawing-object validation. The bundled builder intentionally emits only a small safe text/math subset.

## Generated HTML subset

The builder emits:

- `<h1>`, `<h2>`, `<h3>`
- `<p>`
- `<ul>`, `<li>`
- `<strong>`
- Chalk inline math:
  ```html
  <span class="inline-math" contenteditable="false">
    <math-field data-latex="..."></math-field>
  </span>
  ```

Do not use this repository as a general-purpose arbitrary Chalk object serializer.
