---
name: building-chalk-inverse-workspaces
description: Use when someone wants a Chalk Inverse or ChalkInverse board, workspace, practice set, worked solution, or importable JSON file from problems, notes, or a tutoring session. Supports editable Math boxes, graphs, function plots, sliders, value tables, data points and guided practice.
---

# Build a Chalk Inverse workspace

Deliver a working `.json` file that the learner can open in [Chalk Inverse](https://chalkinverse.com/) with **File → Import**. Use the Python script inside this skill. It needs only Python 3.10+.

## Author the lesson

Preserve the learner's actual question, notation, constraints and units. Check each answer independently. A validator cannot tell whether a derivative, sign, domain or explanation is correct.

- For practice, give one short prompt and one editable Math box per problem. End `rows` with an empty string for the learner. Put a useful first move behind `hint`, an optional worked line behind `next_step` and the reasoning and result behind `answer`. Honor requests to omit answers.
- For a worked example, put related equations in successive rows of a single Math box. Put explanations in plain text or a callout. Keep equations short for narrow screens. Split a long review into named boards.
- For plots or data, read [Graphs and tables](references/workspace-format.md#graphs-and-tables). Use a native Graph or Table. Set the viewing window around the relevant behavior. Put a source before its dependent block on the same board. Use a linked table to sample a fixed formula. Plot measured data as a refreshable snapshot. Keep sliders separate from live value tables on V252.
- Use only the [recipe fields](references/workspace-format.md). The builder controls object positions, HTML and IDs. Never invent app internals, embed code, or fabricate Checker results.

## Create the file

A minimal `recipe.json` looks like this.

```json
{
  "title": "Chain rule practice",
  "tags": ["Calculus I"],
  "boards": [{
    "name": "Derivatives",
    "blocks": [
      {"kind":"heading", "text":"Chain rule"},
      {"kind":"text", "text":"Find the derivative. Which function is on the inside?"},
      {"kind":"math", "rows":["y=\\sin(x^2)", ""]},
      {"kind":"hint", "text":"Treat x squared as a single input to sine."},
      {"kind":"answer", "text":"Multiply by the derivative of x squared.", "latex":"y'=2x\\cos(x^2)"}
    ]
  }]
}
```

Resolve `scripts/chalk_workspace.py` relative to **this SKILL.md**. Use absolute paths for user files if the working directory differs.

```bash
python scripts/chalk_workspace.py build recipe.json practice.json
python scripts/chalk_workspace.py validate practice.json --generated
```

In a Python notebook, use `import runpy` and `tool = runpy.run_path(str(path_to_chalk_workspace_py))`, then `tool["save"](recipe, output_path)`. Use raw Python strings for math, such as `r"\sin x"`. The save function checks the generated layout and file size before writing.

Deliver the saved workspace as a download and tell the learner where to import it. The import file has `tabs`. A `boards` recipe still needs building. If file execution or output is unavailable, label it clearly as a recipe and give the build command. Never claim validation or live testing you did not perform.

For an existing app export, omit `--generated` to check the outer structure. Preserve the original file. The builder creates new boards from recipes. Rebuilding a complete existing backup could discard drawings, edits or unsupported tools.
