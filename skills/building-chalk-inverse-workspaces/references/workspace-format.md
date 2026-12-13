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
| `graph` | `plots` and/or `series`, optional bounds and parameters | Editable Graph with native controls. |
| `table` | `headers` and `rows`, or `graph` and a range | Editable values or a linked function table. |
| `spacer` | Optional `height` in pixels | Breaks a Text box and reserves blank space, 48 px by default. |

Write LaTeX without enclosing dollar signs. Escape backslashes once for JSON. Use `rows` for multi-line work. The first row must contain math. A later `""` gives the student room to continue. Avoid mixing unrelated questions in one Math box.

```json
{"kind":"math","rows":["2x+4=10","2x=6","x=3"],"labels":["Given","Simplify","Conclusion"]}
```

`labels` takes one per row. Valid values are `""`, `Given`, `Simplify`, `Distribute`, `Combine like terms`, `Factor`, `Substitute`, `Apply formula`, `Balance`, `Check` and `Conclusion`. Labels describe what a student is doing. The site controls checking.

For readability, keep each visible prompt brief, move extra detail into a reveal, and break wide derivations into shorter rows. The builder reserves vertical room for phone wrapping. Exact rendering depends on fonts, device width and the chosen Chalk theme. Test unusually long equations or dense paragraphs in the app.

## Graphs and tables

Place these blocks in `boards[].blocks`. Use short, distinct IDs for source cards and put each source earlier on the same board. IDs follow the board ID character rules. The builder assigns IDs when omitted. Keep visible data sets small enough to read on a phone.

### Sample fixed functions

```json
[
  {"kind":"graph", "id":"compare", "plots":["x^2","2*x"], "x":[-3,3], "y":[-6,9]},
  {"kind":"table", "graph":"compare", "from":-2, "to":2, "step":0.5}
]
```

Chalk computes the values on import and updates the table when a student edits a curve. Let it evaluate the functions. Keep undefined values undefined. A linked table needs 1–11 Cartesian functions of x and a step directed toward the end. It stops at the last step inside the interval. Limit the grid to 200 rows. The table keeps this range when the student pans. Optional `headers` must give one name for x and one per curve. Omit `rows` for a linked table.

### Move a tangent

```json
{
  "kind":"graph",
  "plots":["x^2", "2*a*x-a^2"],
  "x":[-3,3], "y":[-5,9],
  "parameters":[{"name":"a","value":1,"min":-2,"max":2,"step":0.1}]
}
```

Here the line is tangent to the parabola at x = a. Check the point and slope when authoring a tangent. Up to eight sliders can use distinct single letters. Set values on the step grid from `min`. **Keep sliders separate from linked tables.** In V252 a slider changes the curve but leaves a linked table on its previous values. The builder refuses this combination.

### Plot observations

```json
[
  {"kind":"table", "id":"motion", "headers":["Time","Position"], "rows":[[0,"0.00"],[1,1],[2,null],[3,9]]},
  {"kind":"graph", "plots":["x^2"], "series":[{"table":"motion","x":"Time","y":"Position"}],
   "xLabel":"Time (s)", "yLabel":"Position (m)"}
]
```

Use one cell per header in every row. Numbers, strings and blanks are supported. Preserve display precision with a string such as `"0.00"`. Use `null` or `""` for a missing observation. The table supports up to 12 columns and 2,000 rows, subject to board height. Each header and cell allows up to 1,000 UTF-16 units.

A series uses the **exact header names** of two different columns in a manual table. Use numbers, decimal or scientific notation strings, and blanks. Only paired numbers draw points. Blanks leave gaps. Up to eight snapshots can share a graph with fitted or theoretical curves. Add `"connected":true` only if the order has meaning. To update plotted points after a cell edit, open Graph, choose **Refresh from source Table**, then **Save changes**.

### Graph options

- Default `mode` is `cartesian`. Use one expression per curve, e.g. `"sin(x)/x"`. Use radians, explicit multiplication and `^` for powers. Up to 200 curves are supported. Prefer a few short curves. Each expression has a 500 UTF-16 unit limit. The app parses the math and draws it. The helper checks structure and does not evaluate formulas.
- Set `x` and `y` to increasing numeric pairs for the viewing window. Default bounds are −10 to 10, or fitted to paired observations when a series is present. Use `xLabel` and `yLabel` for axis labels with units. `equalAxes` and `showDiscontinuities` are optional booleans.
- A named Cartesian curve can restrict its input domain. For example, `{"name":"h","expr":"sqrt(x)","domain":{"min":0,"max":4,"maxClosed":false}}` includes 0 and excludes 4. Numeric endpoints default to closed. Omit an endpoint for an unbounded side. Avoid names that conflict with variables, constants, other functions or sliders.
- Use `{"kind":"graph","mode":"parametric","plots":[{"x":"cos(t)","y":"sin(t)"}],"equalAxes":true}` for a unit circle, or `{"kind":"graph","mode":"polar","plots":["2*cos(3*t)"]}` for a rose. Both use `t` in the formula with a default range from 0 to 2π. Supply `"t":[0,3.141592653589793]` to restrict the parameter range.

## The workspace a student imports

The builder creates a version 2 backup with `title` (120 UTF-16 units), `tags` (up to 12, 30 units each), `tabs` (1–100), `activeTabId` pointing at a tab, `updatedAt` in UTC and `boardMigration.version` set to 1.

- Each tab stores `id` (1–100 ASCII letters, digits, periods, underscores or hyphens), `name` (30 UTF-16 units), `html`, `ink` with version 2 and an empty objects array, `height` and `boardVersion` 1.
- Board height is 528–52,800 px in steps of 8. Height grows to fit the initial layout. Split the content when it exceeds the maximum. An import file has a 64 MiB limit. Each tab has a separate limit of 67,108,864 UTF-16 units of HTML.
- The site uses positioned objects on the board. Plain paragraphs at the root invoke legacy content migration. Native Text boxes contain prose. Standalone equations use floating Math boxes. Equations inside a reveal stay inline in the guided content.

`validate FILE --generated` checks the builder's initial layout, including graph and table configuration, source links, vertical collisions and exposed reveals. `validate FILE` checks the outer structure for existing backups. Neither mode replaces the site's sanitizer, MathLive parser or a human review of the lesson. Keep copies of real backups before testing an import.
