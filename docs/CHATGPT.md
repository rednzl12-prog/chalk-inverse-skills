# Use a ChatGPT tutor to make a Chalk Inverse board

For a quick test, download [Calculus I practice](https://raw.githubusercontent.com/rednzl12-prog/chalk-inverse-skills/main/examples/workspaces/calculus-final.json) and open it in [Chalk Inverse](https://chalkinverse.com/) with **File → Import**. If the browser shows JSON, save the page as `calculus-final.json`. There are eight problems across four tabs. Click in the blank row of a Math box to start. Reveal a hint, a next step when available, or the answer at your own pace.

## Make a board from your own material

1. Save [chalk_workspace.py](https://raw.githubusercontent.com/rednzl12-prog/chalk-inverse-skills/main/skills/building-chalk-inverse-workspaces/scripts/chalk_workspace.py) to your computer. This single file contains both instructions and the builder. If your chat accepts only text files, save the same contents as `chalk_workspace.txt`.
2. Attach the file to your tutor conversation together with the material you want to practice. Use a chat that can run Python and return files. For a custom GPT, see [Code Interpreter & Data Analysis](https://help.openai.com/en/articles/8554397-creating-and-editing-gpts).
3. Paste this request and adjust the subject, length and amount of guidance.

> Turn my review sheet into a Chalk Inverse practice workspace. Use my course notation. Give me one board per topic and two questions per board. Leave a blank Math row for each attempt. Hide a useful hint and a worked answer under separate reveal buttons. Verify the solutions independently. In Python, read the attached chalk_workspace file, load it with runpy.run_path using the actual attachment path, and call its save function with your recipe and the output path. Give me the resulting downloadable practice.json for File → Import. Check that the file has tabs and an activeTabId.

**Only run a builder you trust.** The helper uses the Python standard library, works offline, and takes ordinary data as its input. No site credentials, account key, or access to your existing workspaces are needed.

## If the tutor cannot run Python

Ask it to follow the [recipe format](../skills/building-chalk-inverse-workspaces/references/workspace-format.md) and return a `recipe.json`. Give that file to Codex with the workspace skill, or put it beside the downloaded script and run these commands with Python 3.10+.

```bash
python chalk_workspace.py build recipe.json practice.json
python chalk_workspace.py validate practice.json --generated
```

Import `practice.json`. A file whose root contains `boards` is still a recipe. An old file whose boxes overlap should be rebuilt from its original recipe or lesson. Keep the original if it contains edits or drawings.

## Troubleshooting

- **A formula loses a backslash.** Use a raw Python string such as `r"\frac{1}{x}"`, or a JSON string such as `"\\frac{1}{x}"`.
- **The tutor linked a repository instead of giving you a file.** Attach the builder directly to the chat and ask it to run the Python step. File and code access depend on your GPT configuration.
- **The board is too tall.** Split the problems across named tabs. Use shorter visible prompts and put longer explanations behind a button.
- **The tutor says graphs or tables are unsupported.** Replace the attachment with the current file. It includes [native graph and table recipes](../skills/building-chalk-inverse-workspaces/references/workspace-format.md#graphs-and-tables). For linked values, use a fixed Cartesian function. For a moving tangent or secant, use a slider on a separate graph.
