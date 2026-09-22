#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, re, sys
from common import load_json, DECK_ID_RE

DATA_RE = re.compile(r"^data:image/(png|jpe?g|webp|gif);base64,[A-Za-z0-9+/=]+$")
MAX_BYTES=16_000_000

def validate_side(side, label, errors):
    if not isinstance(side, list) or len(side)>24:
        errors.append(f"{label} must be an array with at most 24 blocks")
        return
    total=0
    for i,b in enumerate(side):
        p=f"{label}[{i}]"
        if not isinstance(b,dict):
            errors.append(f"{p} must be an object")
            continue
        kind=b.get("kind")
        if kind in ("text","math"):
            v=b.get("value")
            if not isinstance(v,str) or len(v)>12000:
                errors.append(f"{p}.value must be a string <= 12000 chars")
            else:
                total += len(v)
        elif kind in ("image","drawing"):
            src=b.get("src")
            if not isinstance(src,str) or len(src)>4_000_000 or not DATA_RE.match(src):
                errors.append(f"{p}.src must be a supported base64 image data URL <= 4 MB")
            else:
                total += len(src)
        elif kind=="sticker":
            if not isinstance(b.get("assetId"),str) or not b["assetId"]:
                errors.append(f"{p}.assetId is required")
        else:
            errors.append(f"{p}.kind is unsupported")
    return total

def validate(value):
    e=[]
    if not isinstance(value,dict):
        return ["deck root must be an object"]
    if value.get("type")!="chalk-inverse-deck":
        e.append('type must be "chalk-inverse-deck"')
    if value.get("schema")!=1:
        e.append("schema must be 1")
    if not isinstance(value.get("id"),str) or not DECK_ID_RE.match(value["id"]):
        e.append("deck id is invalid")
    for key,maxlen in [("title",160),("description",1000),("subject",80)]:
        v=value.get(key,"")
        if not isinstance(v,str) or len(v)>maxlen:
            e.append(f"{key} must be a string <= {maxlen} chars")
    if not str(value.get("title","")).strip():
        e.append("title is required")
    cards=value.get("cards")
    if not isinstance(cards,list):
        e.append("cards must be an array")
        return e
    if len(cards)>500:
        e.append("deck has more than 500 cards")
    seen=set()
    for i,c in enumerate(cards):
        p=f"cards[{i}]"
        if not isinstance(c,dict):
            e.append(f"{p} must be an object")
            continue
        cid=c.get("id")
        if not isinstance(cid,str) or not DECK_ID_RE.match(cid):
            e.append(f"{p}.id is invalid")
        elif cid in seen:
            e.append(f"{p}.id is duplicated")
        else:
            seen.add(cid)
        a=validate_side(c.get("front"),f"{p}.front",e) or 0
        b=validate_side(c.get("back"),f"{p}.back",e) or 0
        if a+b>8_000_000:
            e.append(f"{p} exceeds 8 MB card content limit")
        src=c.get("source")
        if src is not None and not isinstance(src,dict):
            e.append(f"{p}.source must be an object")
    if len(json.dumps(value,ensure_ascii=False))>MAX_BYTES:
        e.append("deck exceeds 16 MB JSON size limit")
    return e

def main():
    parser=argparse.ArgumentParser(description="Validate a Chalk Inverse study deck.")
    parser.add_argument("deck")
    args=parser.parse_args()
    try:
        value=load_json(args.deck)
    except Exception as exc:
        print(f"INVALID: {exc}",file=sys.stderr)
        return 1
    errors=validate(value)
    if errors:
        print("INVALID Chalk Inverse deck",file=sys.stderr)
        for x in errors:
            print(f"- {x}",file=sys.stderr)
        return 1
    print("VALID Chalk Inverse deck")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
