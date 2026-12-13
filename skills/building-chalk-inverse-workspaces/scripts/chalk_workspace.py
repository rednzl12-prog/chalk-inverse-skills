#!/usr/bin/env python3
r"""Chalk Inverse workspace builder for tutors. Python 3.10+, standard library only.

In ChatGPT with Python, read this file, then use the attached file's actual path:
    import runpy
    chalk = runpy.run_path("/mnt/data/chalk_workspace.py")
    recipe = {"title":"Practice", "boards":[{"name":"Warm-up", "blocks":[
        {"kind":"heading", "text":"Find the derivative"},
        {"kind":"text", "text":"Try the chain rule. Continue in the blank row."},
        {"kind":"math", "rows":[r"y=\sin(x^2)", ""]},
        {"kind":"hint", "text":"Differentiate the outside, then multiply by 2x."},
        {"kind":"answer", "text":"The inside function is x squared.",
         "latex":r"y'=2x\cos(x^2)"}
    ]}]}
    chalk["save"](recipe, "/mnt/data/practice.json")

Use raw Python strings for LaTeX. In JSON, double each backslash. Use one short
equation per row, no dollar signs. Put explanations in text, bullet (items list)
or callout (label and text) blocks. Use hint, next_step, explanation or answer
for optional reveals with text, latex or rows. For practice, leave room to try,
and hide solutions unless the learner asks for them up front. Use the learner's
actual topics and check your math. Give them the saved .json file for File →
Import at https://chalkinverse.com/. A recipe by itself cannot be imported.
Default spacing reserves space for narrow screens. For a desktop-only handout,
the optional top-level "layout": "desktop" reduces gaps between objects.

CLI: python chalk_workspace.py build recipe.json practice.json
     python chalk_workspace.py validate practice.json --generated
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import sys
from textwrap import wrap
from unicodedata import east_asian_width
from xml.etree import ElementTree as ET

MIN_HEIGHT, MAX_HEIGHT, STEP = 528, 52800, 8
MAX_SIZE = 64 * 1024 * 1024
LEFT, TOP, WIDTH, GAP = 28, 24, 720, 14
ID = re.compile(r"[A-Za-z0-9._-]{1,100}")
CONTROL = re.compile(r"[\x00-\x1f\x7f\ud800-\udfff]")
BLOCKED = re.compile(
    r"\\(?:href|url|htmlData|htmlClass|htmlId|htmlStyle|class|cssId|csname|endcsname|"
    r"def|gdef|edef|xdef|let|futurelet|newcommand|renewcommand|providecommand|"
    r"newenvironment|renewenvironment|catcode)(?![a-zA-Z])"
)
REVEALS = {"hint": "Hint", "next_step": "Next step", "explanation": "Explanation", "answer": "Answer"}
LABELS = ("", "Given", "Simplify", "Distribute", "Combine like terms", "Factor",
          "Substitute", "Apply formula", "Balance", "Check", "Conclusion")
PROSE = {"heading": {"text", "level"}, "text": {"text"}, "bullet": {"items"},
         "callout": {"text", "label"}}
FIELDS = {
    **PROSE, "spacer": {"height"}, "math": {"latex", "rows", "labels"},
    **{kind: {"text", "latex", "rows"} for kind in REVEALS},
}


def length(s):
    """The JS application counts UTF-16 code units."""
    return len(s.encode("utf-16-le", "surrogatepass")) // 2


def fields(item, allowed):
    if not isinstance(item, dict):
        raise ValueError("expected an object")
    extra = set(item) - allowed
    if extra:
        raise ValueError(f"unsupported field(s) {', '.join(sorted(extra))}")


def string(value, key, limit=None, multiline=False):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a nonempty string")
    if CONTROL.search(value.replace("\n", "") if multiline else value):
        raise ValueError(f"{key} contains a control character. Check backslash escaping.")
    value = value.strip()
    if limit and length(value) > limit:
        raise ValueError(f"{key} exceeds {limit} UTF-16 units")
    return value


def integer(n, key, low, high):
    if type(n) is not int or not low <= n <= high:
        raise ValueError(f"{key} must be an integer from {low} to {high}")
    return n


def prose(block, desktop):
    """Return escaped inner markup and a conservative text height estimate."""
    kind = block["kind"]
    if kind == "bullet":
        items = block.get("items")
        if not isinstance(items, list) or not items:
            raise ValueError("bullet needs a nonempty items array")
        items = [string(s, "item", multiline=True) for s in items]
        return ("<ul>" + "".join(f"<li>{escape(s)}</li>" for s in items) + "</ul>",
                sum(line_count(s, 64 if desktop else 21) * 27 for s in items) + 12)
    text = string(block.get("text"), "text", multiline=True)
    if kind == "heading":
        level = max(2, integer(block.get("level", 2), "level", 1, 3))
        if level == 2:
            height = line_count(text, 44 if desktop else 16) * 38 + 42
        else:
            height = line_count(text, 60 if desktop else 23) * 26 + 4
        return f"<h{level}>{escape(text)}</h{level}>", height
    prefix = ""
    if kind == "callout":
        label = string(block.get("label", "Key idea"), "label")
        prefix = f"<strong>{escape(label)}:</strong> "
        label = label + ": "
    else:
        label = ""
    return f"<p>{prefix}{escape(text)}</p>", line_count(label + text, 70 if desktop else 25) * 26 + 6


def line_count(text, columns):
    # On phones Chalk narrows each box independently but preserves its saved top.
    # Budget for wrapping in the narrow editor, including wide glyphs.
    measured = "".join("WW" if east_asian_width(c) in ("F", "W") else c for c in text)
    return sum(max(1, len(wrap(line, columns))) for line in measured.split("\n"))


def check_latex(s):
    string(s, "LaTeX")
    if BLOCKED.search(s) or "$" in s or s.startswith((r"\(", r"\[")):
        raise ValueError("use bare MathLive LaTeX without links, macros or math delimiters")
    depth = 0
    for token in re.findall(r"\\.|[{}]", s):
        depth += (token == "{") - (token == "}")
        if depth < 0:
            break
    if depth:
        raise ValueError("unbalanced LaTeX braces")


def equation(block):
    if ("rows" in block) == ("latex" in block):
        raise ValueError("provide exactly one of latex or rows")
    if "rows" in block:
        rows = block["rows"]
        if not isinstance(rows, list) or not rows:
            raise ValueError("rows must be a nonempty array")
        for i, row in enumerate(rows):
            if i and row == "":
                continue  # The app's Learn boards use a blank row for the student's next step.
            check_latex(row)
            if r"\\" in row or r"\displaylines" in row:
                raise ValueError("put each equation in its own rows entry")
        latex = rows[0] if len(rows) == 1 else r"\displaylines{" + r"\\ ".join(rows) + "}"
    else:
        latex = block["latex"]
        check_latex(latex)
        rows = latex.split(r"\\")
    labels = ""
    if "labels" in block:
        names = block["labels"]
        if not isinstance(names, list) or len(names) != len(rows) or any(s not in LABELS for s in names):
            raise ValueError(f"provide one supported label per row from {LABELS}")
        labels = f' data-line-labels="{escape(json.dumps(names))}"'
    height = 20 + sum(68 if re.search(r"\\(?:[dt]?frac|int|sum|prod|lim)", row) else 46 for row in rows)
    return f'<math-field data-latex="{escape(latex)}"></math-field>', labels, height


def layout(blocks, board_id, minimum, desktop):
    if not isinstance(blocks, list) or not blocks:
        raise ValueError("blocks must be a nonempty array")
    top, html, paragraphs, text_height = TOP, [], [], 0

    def position(height, fixed=True):
        nonlocal top
        width = f"width:{WIDTH}px;" if fixed else ""
        pos = f"position:absolute;left:{LEFT}px;top:{top}px;{width}height:{height}px"
        top += height + GAP
        return pos

    def flush_text():
        nonlocal text_height
        if paragraphs:
            html.append(
                f'<div class="board-object text-box" data-kind="text" data-object-id="{board_id}-{len(html)+1}" '
                f'data-aspect="free" contenteditable="false" style="{position(max(60, text_height+20))}">'
                '<div class="object-body"><div class="text-box-editor" contenteditable="true" '
                f'role="textbox" aria-label="Text box">{"".join(paragraphs)}</div></div></div>'
            )
            paragraphs.clear()
            text_height = 0

    for index, block in enumerate(blocks):
        try:
            kind = block.get("kind") if isinstance(block, dict) else None
            if not isinstance(kind, str) or kind not in FIELDS:
                raise ValueError(f"unsupported block kind {kind!r}")
            fields(block, FIELDS[kind] | {"kind"})
            if kind not in PROSE:
                flush_text()
            if kind in PROSE:
                markup, h = prose(block, desktop)
                paragraphs.append(markup)
                text_height += h
            elif kind == "spacer":
                top += integer(block.get("height", 48), "spacer height", 1, MAX_HEIGHT)
            elif kind == "math":
                field, labels, h = equation(block)
                html.append(f'<span class="inline-math floating" contenteditable="false"{labels} '
                            f'style="{position(h, fixed=False)}">{field}</span>')
            else:
                inner = ""
                if "text" in block:
                    text = string(block["text"], "text", multiline=True)
                    inner = f"<p>{escape(text)}</p>"
                if "latex" in block or "rows" in block:
                    field, _, _ = equation(block)
                    inner += f'<span class="inline-math" contenteditable="false">{field}</span>'
                if not inner:
                    raise ValueError("a reveal needs text, latex or rows")
                html.append(
                    f'<div class="guided-block" contenteditable="false" data-guide-kind="{REVEALS[kind]}" '
                    f'data-revealed="false" style="{position(64)}">'
                    f'<div class="guided-content" contenteditable="true" hidden="hidden">{inner}</div></div>'
                )
        except ValueError as err:
            raise ValueError(f"blocks[{index}] {err}") from err
    flush_text()
    if not html:
        raise ValueError("a board needs content besides spacers")
    height = (max(minimum, top + TOP) + STEP - 1) // STEP * STEP
    if height > MAX_HEIGHT:
        raise ValueError("content exceeds 52800 px. Split it across boards.")
    return "".join(html), height


def build(recipe):
    fields(recipe, {"title", "tags", "boards", "layout"})
    mode = recipe.get("layout", "portable")
    if mode not in ("portable", "desktop"):
        raise ValueError("layout must be portable or desktop")
    title = string(recipe.get("title", "Untitled workspace"), "title", 120)
    tags = recipe.get("tags", [])
    if not isinstance(tags, list) or len(tags) > 12:
        raise ValueError("tags must be an array of at most 12 strings")
    tags = [string(s, "tag", 30) for s in tags]
    if len(set(s.casefold() for s in tags)) != len(tags):
        raise ValueError("duplicate tags")
    boards = recipe.get("boards")
    if not isinstance(boards, list) or not 1 <= len(boards) <= 100:
        raise ValueError("recipe needs 1 to 100 boards")
    tabs = []
    for index, board in enumerate(boards):
        try:
            fields(board, {"id", "name", "height", "blocks"})
            default = "Chalkboard" if not index else f"Chalkboard {index+1}"
            name = string(board.get("name", default), "name", 30)
            digest = sha256(f"{title}:{index}:{name}".encode()).hexdigest()[:16]
            tid = board.get("id", "board-" + digest)
            if not isinstance(tid, str) or not ID.fullmatch(tid):
                raise ValueError("invalid board id")
            minimum = integer(board.get("height", MIN_HEIGHT), "height", MIN_HEIGHT, MAX_HEIGHT)
            markup, h = layout(board.get("blocks"), "text-" + digest, minimum, mode == "desktop")
        except ValueError as err:
            raise ValueError(f"boards[{index}] {err}") from err
        tabs.append({"id": tid, "name": name, "html": markup, "ink": {"version": 2, "objects": []},
                     "height": h, "boardVersion": 1})
    doc = {"title": title, "tags": tags, "tabs": tabs, "activeTabId": tabs[0]["id"],
           "updatedAt": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
           "backupVersion": 2, "boardMigration": {"version": 1}}
    errors = validate(doc, generated=True)
    if errors:
        raise ValueError("\n".join(errors))
    return doc


def check_layout(markup, board_height):
    """Check the builder's initial layout. Live exports also contain app-owned markup."""
    if "<!" in markup or "<?" in markup:
        raise ValueError("unexpected markup")
    root = ET.fromstring("<board>" + markup + "</board>")
    if not len(root) or (root.text or "").strip():
        raise ValueError("expected positioned board objects")
    bottom, ids = 0, set()
    for item in root:
        kind = item.get("class")
        pos = re.fullmatch(r"position:absolute;left:(\d+)px;top:(\d+)px;(?:width:(\d+)px;)?height:(\d+)px",
                           item.get("style", ""))
        if not pos or item.get("contenteditable") != "false":
            raise ValueError("expected positioned board objects. Rebuild from the recipe.")
        left, top, width, h = map(int, pos.groups("0"))
        if top < bottom or h == 0 or top + h > board_height or left + width > 816:
            raise ValueError("overlapping or out-of-bounds objects")
        bottom = top + h
        if kind == "board-object text-box" and item.tag == "div" and width:
            obj_id = item.get("data-object-id", "")
            if not ID.fullmatch(obj_id) or obj_id in ids:
                raise ValueError("missing, invalid or duplicated text object id")
            ids.add(obj_id)
            editor = item.find('./div[@class="object-body"]/div[@class="text-box-editor"]')
            if item.get("data-kind") != "text" or editor is None or editor.get("contenteditable") != "true":
                raise ValueError("invalid text box")
        elif kind == "inline-math floating" and item.tag == "span" and not width:
            if len(item) != 1 or item[0].tag != "math-field":
                raise ValueError("missing math field")
        elif kind == "guided-block" and item.tag == "div" and width:
            content = item.find('./div[@class="guided-content"]')
            if (item.get("data-guide-kind") not in REVEALS.values() or item.get("data-revealed") != "false"
                    or content is None or "hidden" not in content.attrib):
                raise ValueError("invalid or exposed reveal")
        else:
            raise ValueError("unexpected board object")
        for el in item.iter():
            if el.tag not in ("div", "span", "h2", "h3", "p", "strong", "ul", "li", "math-field"):
                raise ValueError(f"unexpected tag {el.tag}")
            if el.tag == "math-field":
                check_latex(el.get("data-latex"))


def validate(value, *, generated=False):
    """Validate the interchange envelope, optionally including our generated layout."""
    if not isinstance(value, dict):
        return ["workspace root must be an object"]
    tabs = value.get("tabs")
    if not isinstance(tabs, list) or not tabs:
        return ["this is a recipe. Build it before import." if "boards" in value else "tabs must be a nonempty array"]
    errors, seen = [], set()
    if len(tabs) > 100:
        errors.append("too many tabs (maximum 100)")
    try:
        string(value.get("title"), "title", 120)
    except ValueError as err:
        errors.append(str(err))
    tags = value.get("tags")
    if not isinstance(tags, list) or len(tags) > 12 or any(
            not isinstance(x, str) or length(x) > 30 or CONTROL.search(x) for x in tags):
        errors.append("tags must contain at most 12 strings of at most 30 UTF-16 units")
    for index, tab in enumerate(tabs):
        path = f"tabs[{index}]"
        if not isinstance(tab, dict):
            errors.append(f"{path} must be an object")
            continue
        tid = tab.get("id")
        if not isinstance(tid, str) or not ID.fullmatch(tid):
            errors.append(f"{path}.id is invalid")
        elif tid in seen:
            errors.append(f"{path}.id is duplicated")
        else:
            seen.add(tid)
        try:
            string(tab.get("name"), "name", 30)
        except ValueError as err:
            errors.append(f"{path}.{err}")
        h, markup = tab.get("height"), tab.get("html")
        if type(h) is not int or not MIN_HEIGHT <= h <= MAX_HEIGHT or h % STEP:
            errors.append(f"{path}.height must be 528..52800 in 8px steps")
        if not isinstance(markup, str) or length(markup) > MAX_SIZE:
            errors.append(f"{path}.html must be a string within the tab size limit")
        elif generated and type(h) is int:
            try:
                check_layout(markup, h)
            except (ET.ParseError, ValueError) as err:
                errors.append(f"{path}.html {err}")
        ink = tab.get("ink")
        if not isinstance(ink, dict) or ink.get("version") != 2 or not isinstance(ink.get("objects"), list):
            errors.append(f"{path}.ink must be {{version:2, objects:[...]}}")
        if type(tab.get("boardVersion")) is not int or tab["boardVersion"] != 1:
            errors.append(f"{path}.boardVersion must be 1")
    active = value.get("activeTabId")
    if not isinstance(active, str) or active not in seen:
        errors.append("activeTabId must match a tab id")
    if value.get("backupVersion", None if generated else 2) != 2:
        errors.append("expected backupVersion 2")
    if generated and value.get("boardMigration") != {"version": 1}:
        errors.append("expected boardMigration version 1")
    return errors


def save(recipe, output):
    """Build, validate and check the exact encoded byte count before opening output."""
    payload = (json.dumps(build(recipe), ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if len(payload) > MAX_SIZE:
        raise ValueError("workspace exceeds 64 MiB. Split it into smaller workspaces.")
    Path(output).write_bytes(payload)


def load(path):
    if path.stat().st_size > MAX_SIZE:
        raise ValueError("file exceeds 64 MiB")
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main(argv=None):
    cli = argparse.ArgumentParser(description="Chalk Inverse JSON workspace tools")
    commands = cli.add_subparsers(required=True, dest="command")
    builder = commands.add_parser("build", help="Build an importable file from a recipe")
    builder.add_argument("recipe", type=Path)
    builder.add_argument("output", type=Path)
    validator = commands.add_parser("validate", help="Check a workspace backup")
    validator.add_argument("workspace", type=Path)
    validator.add_argument("--generated", action="store_true", help="Also check the builder's original object layout")
    args = cli.parse_args(argv)
    try:
        if args.command == "build":
            if args.recipe.resolve() == args.output.resolve():
                raise ValueError("choose an output path different from the recipe")
            save(load(args.recipe), args.output)
            print(f"Wrote {args.output}")
        else:
            value = load(args.workspace)
            errors = validate(value, generated=args.generated)
            if errors:
                raise ValueError("\n".join(errors))
            if not args.generated and any(
                re.match(r"\s*<(?:p|h[123]|ul)\b", tab["html"]) and "<math-field" in tab["html"]
                for tab in value["tabs"]
            ):
                print("Warning: legacy page content may overlap. Rebuild from the recipe.", file=sys.stderr)
            scope = "structure and generated layout" if args.generated else "structure only"
            print(f"VALID Chalk Inverse workspace {scope}")
    except (OSError, ValueError, RecursionError) as err:
        print(f"INVALID: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
