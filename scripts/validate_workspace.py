#!/usr/bin/env python3
from __future__ import annotations
import argparse, sys
from common import load_json, ID_RE

MAX_TABS = 100
MAX_TAB_HTML = 64 * 1024 * 1024

def validate(value):
    errors = []
    if not isinstance(value, dict):
        return ["workspace root must be an object"]
    tabs = value.get("tabs")
    if not isinstance(tabs, list) or not tabs:
        errors.append("tabs must be a non-empty array")
        return errors
    if len(tabs) > MAX_TABS:
        errors.append(f"too many tabs: {len(tabs)} > {MAX_TABS}")
    seen = set()
    for i, tab in enumerate(tabs):
        p = f"tabs[{i}]"
        if not isinstance(tab, dict):
            errors.append(f"{p} must be an object")
            continue
        tid = tab.get("id")
        if not isinstance(tid, str) or not ID_RE.match(tid):
            errors.append(f"{p}.id is invalid")
        elif tid in seen:
            errors.append(f"{p}.id is duplicated")
        else:
            seen.add(tid)
        if not isinstance(tab.get("name"), str) or not tab["name"].strip() or len(tab["name"]) > 30:
            errors.append(f"{p}.name must be 1-30 chars")
        h = tab.get("html")
        if not isinstance(h, str):
            errors.append(f"{p}.html must be a string")
        elif len(h) > MAX_TAB_HTML:
            errors.append(f"{p}.html is too large")
        height = tab.get("height")
        if not isinstance(height, (int,float)) or height < 528 or height > 52800 or int(height) % 8:
            errors.append(f"{p}.height must be 528..52800 in 8px steps")
        ink = tab.get("ink")
        if not isinstance(ink, dict) or ink.get("version") != 2 or not isinstance(ink.get("objects"), list):
            errors.append(f"{p}.ink must be {{version:2, objects:[...]}}")
        if tab.get("boardVersion") != 1:
            errors.append(f"{p}.boardVersion must be 1")
    if value.get("activeTabId") not in seen:
        errors.append("activeTabId must match a tab id")
    tags = value.get("tags", [])
    if not isinstance(tags, list) or len(tags) > 12 or any(not isinstance(x,str) or len(x)>30 for x in tags):
        errors.append("tags must contain at most 12 strings of at most 30 chars")
    if value.get("backupVersion") not in (None, 2):
        errors.append("backupVersion, when present, must be 2")
    return errors

def main():
    parser = argparse.ArgumentParser(description="Validate Chalk Inverse workspace JSON structure.")
    parser.add_argument("workspace")
    args = parser.parse_args()
    try:
        value = load_json(args.workspace)
    except Exception as e:
        print(f"INVALID: {e}", file=sys.stderr)
        return 1
    errors = validate(value)
    if errors:
        print("INVALID Chalk Inverse workspace", file=sys.stderr)
        for e in errors:
            print(f"- {e}", file=sys.stderr)
        return 1
    print("VALID Chalk Inverse workspace")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
