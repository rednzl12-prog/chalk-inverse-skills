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

Native graph and table blocks, in order on the same board:
    {"kind":"graph", "id":"curves", "plots":["x^2","2*x"], "x":[-3,3], "y":[-6,9]}
    {"kind":"table", "graph":"curves", "from":-2, "to":2, "step":0.5}
    {"kind":"table", "id":"samples", "headers":["t","s"], "rows":[[0,0],[1,1],[2,4]]}
    {"kind":"graph", "series":[{"table":"samples", "x":"t", "y":"s", "connected":True}]}
Use explicit multiplication, ^ for powers, and radians. Use xLabel and yLabel for units.
The live table samples 1-11 fixed Cartesian functions on import and after formula edits.
Max 200 samples. Do not invent sampled values. Table series are refreshable snapshots.
Blank cells are None. A Cartesian plot can be {"name":"f","expr":"sqrt(x)","domain":{"min":0}}.
For a movable tangent, use plots ["x^2","2*a*x-a^2"] with graph field
"parameters":[{"name":"a","value":1,"min":-2,"max":2,"step":0.1}].
V252 does not refresh linked tables on slider moves. Keep slider graphs separate.
For mode "parametric" use plots [{"x":"cos(t)","y":"sin(t)"}], for "polar" use
plots ["2*cos(3*t)"]. Both accept t bounds, e.g. "t":[0,6.283185307179586].

CLI: python chalk_workspace.py build recipe.json practice.json
     python chalk_workspace.py validate practice.json --generated
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction
from hashlib import sha256
from html import escape
from math import isfinite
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
    "graph": {"id", "mode", "plots", "x", "y", "t", "xLabel", "yLabel", "parameters", "series",
              "equalAxes", "showDiscontinuities"},
    "table": {"id", "headers", "rows", "graph", "from", "to", "step"},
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


# Native cards are rebuilt by Chalk from data-config. Keep evaluation in Chalk:
# the builder neither runs expressions nor supplies guessed values for live tables.
def number(value, key):
    if type(value) not in (int, float) or (type(value) is int and abs(value) > 2**53 - 1) or not isfinite(value):
        raise ValueError(f"{key} must be a finite number (use a string for long integer cell labels)")
    return value


def flag(value, key):
    if type(value) is not bool:
        raise ValueError(f"{key} must be true or false")
    return value


def array(values, key, low, high):
    if not isinstance(values, list) or not low <= len(values) <= high:
        raise ValueError(f"{key} needs {low} to {high} entries")
    return values


def source(tools, key, kind):
    if not isinstance(key, str) or key not in tools or tools[key][0] != kind:
        raise ValueError(f"reference an earlier {kind} id on the same board")
    return tools[key][1]


def table_cell(value):
    if value is None:
        return ""
    if isinstance(value, str):
        if CONTROL.search(value) or length(value) > 1000:
            raise ValueError("table cells allow up to 1000 UTF-16 units without control characters")
        return value
    return number(value, "cell")


def sample_count(start, stop, step):
    # Match the decimal grid used by graph-numerics.js, including descending grids.
    first, last, stride = (Fraction(str(number(n, "sample range"))) for n in (start, stop, step))
    if not stride or (last - first) * stride < 0:
        raise ValueError("use a nonzero step directed from the start toward the end")
    count = 1 + (last - first) // stride
    if count > 200:
        raise ValueError("a linked table holds at most 200 samples. Increase the step.")
    if len({float(first + i * stride) for i in range(count)}) != count:
        raise ValueError("the step is too small to distinguish adjacent inputs")
    return count


def table_config(block, tools):
    if "graph" in block:
        fields(block, {"kind", "id", "graph", "from", "to", "step", "headers"})
        graph = source(tools, block["graph"], "graph")
        plots = graph["plots"]
        if graph["mode"] != "cartesian" or not 1 <= len(plots) <= 11 or any(
                re.search(r"[<>=≤≥]|\\(?:le|ge|lt|gt|ne|in)\b", p["expr"]) for p in plots):
            raise ValueError("a linked table needs 1 to 11 Cartesian functions of x")
        # In V252 the on-card slider redraws the graph without refreshing its linked table.
        if graph.get("parameters"):
            raise ValueError("V252 leaves linked values stale after slider changes. Use fixed functions for a live table.")
        count = sample_count(block.get("from"), block.get("to"), block.get("step"))
        x, y = graph.get("xLabel", ""), graph.get("yLabel", "")
        names = [p["functionName"] for p in plots]
        defaults = [x or "x"] + [f"{name}(x)" if not y else y if len(names) == 1 else f"{y} · {name}"
                                for name in names]
        headers = array(block.get("headers", defaults), "headers", len(defaults), len(defaults))
        config = {"sourceGraphId": block["graph"], "sourceMode": "live", "generated": True,
                  "graphLabels": {"x": x, "y": y}, "plots": plots, "rows": [],
                  **{key: block[key] for key in ("from", "to", "step")}}
    else:
        fields(block, {"kind", "id", "headers", "rows"})
        headers = array(block.get("headers"), "headers", 1, 12)
        rows = array(block.get("rows"), "rows", 1, 2000)
        count = len(rows)
        config = {"rows": [[table_cell(v) for v in array(row, f"rows[{i}]", len(headers), len(headers))]
                           for i, row in enumerate(rows)]}
    headers = [string(s, "header", 1000) for s in headers]
    if len(set(headers)) != len(headers):
        raise ValueError("give each table column a distinct header")
    config.update(headers=headers, columnIds=[f"col-{i+1}" for i in range(len(headers))])
    return config, count


def point_value(value):
    # ChalkTables.cellValue reads plain decimals and scientific notation.
    if not isinstance(value, str):
        return value
    value = value.strip()
    if not value:
        return None
    if not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", value):
        raise ValueError("use numeric cells or blanks in graph source columns")
    return number(float(value), "point")


def data_series(spec, tools, index):
    fields(spec, {"table", "x", "y", "connected"})
    table = source(tools, spec.get("table"), "table")
    if table.get("generated"):
        raise ValueError("plot a snapshot from a manual table")
    names = [spec.get("x"), spec.get("y")]
    if names[0] == names[1] or any(n not in table["headers"] for n in names):
        raise ValueError("choose two distinct source column headers for x and y")
    columns = [table["headers"].index(n) for n in names]
    selected = [[row[c] for c in columns] for row in table["rows"]]
    points = [[point_value(v) for v in row] for row in selected]
    if not any(None not in pair for pair in points):
        raise ValueError("the chosen columns have no paired numbers")
    label = string(f"{names[1]} vs {names[0]}", "series label", 200)
    if any(re.search(r"<[^>]*>", s) for s in names):
        raise ValueError("use plain text column headers for graph data")
    return {"id": f"series-{index+1}", "label": label, "visible": True,
            "connected": flag(spec.get("connected", False), "connected"), "points": points,
            "rawRows": [[str(v) for v in row] for row in selected],
            "source": {"tableId": spec["table"], "headers": names,
                       "columnIds": [table["columnIds"][c] for c in columns]}}


def axis_bounds(pair, axis):
    lo, hi = (number(v, axis) for v in array(pair, axis, 2, 2))
    if lo >= hi or not isfinite(hi - lo):
        raise ValueError(f"{axis} needs an increasing finite range")
    return lo, hi


def slider(spec, mode):
    fields(spec, {"name", "value", "min", "max", "step"})
    name = string(spec.get("name"), "slider name", 1)
    if not name.isascii() or not name.isalpha() or name in ("xyei" if mode == "cartesian" else "xtyei"):
        raise ValueError(f"invalid slider name {name}")
    lo, hi = axis_bounds([spec.get("min"), spec.get("max")], "slider")
    value, step = number(spec.get("value"), "value"), number(spec.get("step"), "step")
    if not lo <= value <= hi or step <= 0 or step > hi - lo:
        raise ValueError("slider needs an in-range value and positive step within its range")
    if (Fraction(str(value)) - Fraction(str(lo))) % Fraction(str(step)):
        raise ValueError("slider value must fall on a step from its minimum")
    return dict(spec)


def curve_expression(value):
    expr = string(value, "graph expression", 500)
    check_latex(expr)
    if r"\displaylines" in expr or r"\\" in expr or expr[-1] in "=+-*/^":
        raise ValueError("give each curve a complete single expression")
    return expr


def domain_config(domain):
    fields(domain, {"min", "max", "minClosed", "maxClosed"})
    low, high = domain.get("min"), domain.get("max")
    if low is None and high is None:
        raise ValueError("domain needs at least one endpoint")
    result = {}
    for key, value in (("min", low), ("max", high)):
        result[key] = None if value is None else str(number(value, "domain endpoint"))
        closed = key + "Closed"
        result[closed] = flag(domain.get(closed, value is not None), closed)
    if low is not None and high is not None and low >= high:
        raise ValueError("domain endpoints must increase")
    return result


def curve(spec, mode, index, used):
    if isinstance(spec, str):
        spec = {"expr": spec}
    fields(spec, {"name", "x", "y"} if mode == "parametric" else
           {"name", "expr", "domain"} if mode == "cartesian" else {"name", "expr"})
    result = {"curveId": f"curve-{index+1}"}
    name = spec.get("name")
    if mode == "parametric":
        result.update(xExpr=curve_expression(spec.get("x")), yExpr=curve_expression(spec.get("y")))
    else:
        expr = curve_expression(spec.get("expr"))
        prefix = re.match(r"([A-Za-z])\s*\(\s*x\s*\)\s*=\s*", expr)
        if prefix and mode == "cartesian":
            if name is not None and name != prefix[1]:
                raise ValueError("plot name conflicts with the expression")
            name, expr = prefix[1], expr[prefix.end():]
        result["expr"] = re.sub(r"^y\s*=\s*" if mode == "cartesian" else r"^r\s*=\s*", "", expr)
        if "domain" in spec:
            result["domain"] = domain_config(spec["domain"])
    if name is None and "name" not in spec:
        name = next((n for n in "fghpqrsklmnbcduvwz" if n not in used), f"f_{index+1}")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z]|f_[1-9][0-9]{0,5}", name) or name in used:
        raise ValueError(f"invalid, reserved or repeated curve name {name!r}")
    used.add(name)
    result["functionName"] = name
    return result


def graph_config(block, tools):
    mode = block.get("mode", "cartesian")
    if mode not in ("cartesian", "parametric", "polar"):
        raise ValueError("graph mode must be cartesian, parametric or polar")
    if (mode == "cartesian" and "t" in block) or (mode != "cartesian" and "series" in block):
        raise ValueError("t is for polar or parametric plots. Table series need Cartesian mode.")
    parameters = [slider(s, mode) for s in array(block.get("parameters", []), "parameters", 0, 8)]
    used = {p["name"] for p in parameters}
    if len(used) != len(parameters):
        raise ValueError("duplicate slider name")
    used.update("xteiy")
    plots = [curve(p, mode, i, used) for i, p in enumerate(array(block.get("plots", []), "plots", 0, 200))]
    series = [data_series(s, tools, i) for i, s in enumerate(array(block.get("series", []), "series", 0, 8))]
    if not plots and not series:
        raise ValueError("graph needs plots or a table series")
    if ("series" in block and not series) or ("plots" in block and not plots):
        raise ValueError("omit empty plots or series arrays")
    cfg = {"mode": mode, "plots": plots}
    if series:
        cfg["dataSeries"] = series
    if parameters:
        cfg["parameters"] = parameters
    for i, axis in enumerate(("x", "y")):
        default = [-10, 10]
        if series and axis not in block:
            values = [pair[i] for s in series for pair in s["points"] if None not in pair]
            low, high = min(values), max(values)
            pad = (high - low) * 0.1 if high > low else max(1, abs(low) * 0.1)
            default = [low - pad, high + pad]
        cfg[axis + "min"], cfg[axis + "max"] = axis_bounds(block.get(axis, default), axis)
        key = axis + "Label"
        if key in block:
            cfg[key] = string(block[key], key, 100)
            if re.search(r"<[^>]*>", cfg[key]):
                raise ValueError("axis labels must be plain text")
    if "t" in block:
        cfg["tmin"], cfg["tmax"] = axis_bounds(block["t"], "t")
    for key in ("equalAxes", "showDiscontinuities"):
        if key in block:
            cfg[key] = flag(block[key], key)
    return cfg


def tool_card(kind, block, tools, desktop):
    if kind == "graph":
        cfg = graph_config(block, tools)
        height = 380 + 44 * (max(0, len(cfg["plots"]) - 1) + len(cfg.get("parameters", [])))
    else:
        cfg, count = table_config(block, tools)
        # Unlike Math, the board Table uses CSS auto height. Allow for the header,
        # controls, wrapping, and the live table's source note below the rows.
        cols = max(6, (76 if desktop else 26) // len(cfg["headers"]))
        extra = sum(max(line_count(str(v), cols) for v in row) - 1 for row in [cfg["headers"], *cfg["rows"]])
        height = 60 + 31 * count + 20 * extra + (52 if cfg.get("generated") else 0)
    return cfg, height


def check_tool(item, tools, height):
    """Rebuild the allowed config from the saved card and its earlier sources.

    This verifies identities, graph/table links and points with the same rules as
    the recipe builder, without accepting arbitrary app internals from a recipe.
    """
    key, kind = item.get("data-object-id"), item.get("data-kind")
    if (kind not in ("graph", "table") or len(item) != 1 or item[0].tag != "span"
            or item[0].get("class") != "object-body" or len(item[0]) or item[0].text):
        raise ValueError("invalid native card")
    try:
        cfg = json.loads(item.attrib["data-config"])
        block = {"kind": kind}
        if kind == "table":
            block["headers"] = cfg["headers"]
            if "sourceGraphId" in cfg:
                block.update(graph=cfg["sourceGraphId"], **{k: cfg[k] for k in ("from", "to", "step")})
            else:
                block["rows"] = cfg["rows"]
        else:
            for k in ("mode", "parameters", "xLabel", "yLabel", "equalAxes", "showDiscontinuities"):
                if k in cfg:
                    block[k] = cfg[k]
            for k in ("x", "y", "t"):
                if k + "min" in cfg:
                    block[k] = [cfg[k + "min"], cfg[k + "max"]]
            for plot in cfg["plots"]:
                spec = {"name": plot["functionName"]}
                if "xExpr" in plot:
                    spec.update(x=plot["xExpr"], y=plot["yExpr"])
                else:
                    spec["expr"] = plot["expr"]
                if "domain" in plot:
                    d = spec["domain"] = dict(plot["domain"])
                    for endpoint in ("min", "max"):
                        if d[endpoint] is not None:
                            d[endpoint] = json.loads(d[endpoint])
                block.setdefault("plots", []).append(spec)
            for series in cfg.get("dataSeries", []):
                src = series["source"]
                x, y = src["headers"]
                block.setdefault("series", []).append({"table": src["tableId"], "x": x, "y": y,
                                                       "connected": series["connected"]})
        expected, minimum = tool_card(kind, block, tools, desktop=True)
        if json.dumps(cfg, sort_keys=True) != json.dumps(expected, sort_keys=True) or height < minimum:
            raise ValueError(f"inconsistent {kind} data, link or height")
    except (KeyError, TypeError, AttributeError, IndexError, OverflowError, RecursionError) as err:
        raise ValueError(f"invalid {kind} configuration") from err
    tools[key] = kind, cfg


def layout(blocks, board_id, minimum, desktop):
    if not isinstance(blocks, list) or not blocks:
        raise ValueError("blocks must be a nonempty array")
    top, html, paragraphs, text_height = TOP, [], [], 0
    tools = {}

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
            elif kind in ("graph", "table"):
                key = block.get("id", f"{kind}-{board_id}-{index+1}")
                if not isinstance(key, str) or not ID.fullmatch(key) or key in tools:
                    raise ValueError("invalid or duplicate graph/table id")
                cfg, h = tool_card(kind, block, tools, desktop)
                tools[key] = kind, cfg
                data = escape(json.dumps(cfg, ensure_ascii=False, separators=(",", ":"), allow_nan=False))
                html.append(
                    f'<span class="board-object" data-kind="{kind}" data-object-id="{key}" data-aspect="free" '
                    f'data-config="{data}" contenteditable="false" style="{position(h)}">'
                    '<span class="object-body"></span></span>'
                )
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
    bottom, ids, tools = 0, set(), {}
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
        if kind in ("board-object", "board-object text-box"):
            obj_id = item.get("data-object-id", "")
            if not ID.fullmatch(obj_id) or obj_id in ids:
                raise ValueError("missing, invalid or duplicated board object id")
            ids.add(obj_id)
        if kind == "board-object" and item.tag == "span" and width:
            check_tool(item, tools, h)
        elif kind == "board-object text-box" and item.tag == "div" and width:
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
