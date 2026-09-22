#!/usr/bin/env python3
from __future__ import annotations
import argparse, html, re
from common import load_json, dump_json, now_iso, stable_id

DEFAULT_HEIGHT = 528
MAX_HEIGHT = 52800
STEP = 8

def norm_height(value):
    try:
        n = int(value)
    except Exception:
        n = DEFAULT_HEIGHT
    if n < DEFAULT_HEIGHT or n > MAX_HEIGHT:
        raise ValueError(f"board height must be between {DEFAULT_HEIGHT} and {MAX_HEIGHT}")
    return ((n + STEP - 1)//STEP)*STEP

def math_html(latex: str) -> str:
    safe = html.escape(str(latex), quote=True)
    return f'<span class="inline-math" contenteditable="false"><math-field data-latex="{safe}"></math-field></span>'

def render_block(block):
    if not isinstance(block, dict):
        raise ValueError("each workspace block must be an object")
    kind = block.get("kind")
    if kind == "heading":
        level = int(block.get("level", 2))
        if level not in (1,2,3):
            raise ValueError("heading level must be 1, 2, or 3")
        return f"<h{level}>{html.escape(str(block.get('text','')))}</h{level}>"
    if kind == "text":
        return f"<p>{html.escape(str(block.get('text','')))}</p>"
    if kind == "math":
        return f"<p>{math_html(block.get('latex',''))}</p>"
    if kind == "bullet":
        items = block.get("items")
        if not isinstance(items, list):
            raise ValueError("bullet block requires an items array")
        return "<ul>" + "".join(f"<li>{html.escape(str(item))}</li>" for item in items) + "</ul>"
    if kind == "spacer":
        return "<p><br></p>"
    if kind == "callout":
        label = html.escape(str(block.get("label","Key idea")))
        text = html.escape(str(block.get("text","")))
        return f"<p><strong>{label}:</strong> {text}</p>"
    raise ValueError(f"unsupported workspace block kind: {kind!r}")

def build(recipe):
    if not isinstance(recipe, dict):
        raise ValueError("recipe must be an object")
    title = str(recipe.get("title") or "Untitled workspace").strip()[:120]
    tags = []
    for raw in recipe.get("tags", []):
        tag = re.sub(r"[\x00-\x1f\x7f]", "", str(raw)).strip()[:30]
        if tag and tag.lower() not in {x.lower() for x in tags}:
            tags.append(tag)
        if len(tags) == 12:
            break
    boards = recipe.get("boards")
    if not isinstance(boards, list) or not boards:
        raise ValueError("recipe requires at least one board")
    if len(boards) > 100:
        raise ValueError("workspace backup supports at most 100 boards")
    tabs = []
    used = set()
    for index, board in enumerate(boards):
        if not isinstance(board, dict):
            raise ValueError("each board must be an object")
        name = str(board.get("name") or ("Chalkboard" if index == 0 else f"Chalkboard {index+1}")).strip()[:30]
        raw_id = str(board.get("id") or stable_id("board", f"{title}:{index}:{name}", 100))
        if raw_id in used:
            raw_id = stable_id("board", f"{title}:{index}:{name}:duplicate", 100)
        used.add(raw_id)
        blocks = board.get("blocks", [])
        if not isinstance(blocks, list):
            raise ValueError("board blocks must be an array")
        body = "".join(render_block(b) for b in blocks) or "<p><br></p>"
        tabs.append({
            "id": raw_id,
            "name": name,
            "html": body,
            "ink": {"version": 2, "objects": []},
            "height": norm_height(board.get("height", DEFAULT_HEIGHT)),
            "boardVersion": 1,
        })
    return {
        "title": title,
        "tags": tags,
        "tabs": tabs,
        "activeTabId": tabs[0]["id"],
        "updatedAt": now_iso(),
        "backupVersion": 2,
        "boardMigration": {"version": 1},
    }

def main():
    parser = argparse.ArgumentParser(description="Build an importable Chalk Inverse workspace JSON file from a safe structured recipe.")
    parser.add_argument("recipe")
    parser.add_argument("output")
    args = parser.parse_args()
    value = build(load_json(args.recipe))
    dump_json(value, args.output)
    print(f"Wrote {args.output}")

if __name__ == "__main__":
    main()
