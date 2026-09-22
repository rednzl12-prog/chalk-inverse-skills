#!/usr/bin/env python3
from __future__ import annotations
import argparse
from common import load_json, dump_json, now_iso, stable_id

SUPPORTED = {"text","math","image","drawing","sticker"}

def normalize_block(block):
    if not isinstance(block, dict):
        raise ValueError("card blocks must be objects")
    kind = block.get("kind")
    if kind not in SUPPORTED:
        raise ValueError(f"unsupported card block kind: {kind!r}")
    if kind in {"text","math"}:
        value = block.get("value")
        if not isinstance(value, str) or len(value) > 12000:
            raise ValueError(f"{kind} block value must be a string <= 12000 chars")
        return {"kind": kind, "value": value}
    if kind in {"image","drawing"}:
        src = block.get("src")
        if not isinstance(src, str) or len(src) > 4_000_000:
            raise ValueError(f"{kind} src must be a data URL <= 4 MB")
        return {"kind": kind, "src": src, "alt": str(block.get("alt",""))[:160]}
    asset = block.get("assetId")
    if not isinstance(asset, str) or not asset:
        raise ValueError("sticker requires assetId")
    return {"kind":"sticker","assetId":asset,"flip":block.get("flip") is True}

def side(value):
    if not isinstance(value, list) or len(value) > 24:
        raise ValueError("each card side must be an array with at most 24 blocks")
    return [normalize_block(x) for x in value]

def build(recipe):
    if not isinstance(recipe, dict):
        raise ValueError("recipe must be an object")
    title = str(recipe.get("title") or "").strip()
    if not title or len(title) > 160:
        raise ValueError("deck title must be 1-160 chars")
    subject = str(recipe.get("subject") or "")[:80]
    description = str(recipe.get("description") or "")[:1000]
    cards_in = recipe.get("cards")
    if not isinstance(cards_in, list) or len(cards_in) > 500:
        raise ValueError("cards must be an array with at most 500 entries")
    deck_id = str(recipe.get("id") or stable_id("deck", title, 80))
    cards = []
    used = set()
    for index, raw in enumerate(cards_in):
        if not isinstance(raw, dict):
            raise ValueError(f"card {index} must be an object")
        cid = str(raw.get("id") or stable_id("card", f"{title}:{index}:{raw.get('front')}", 80))
        if cid in used:
            cid = stable_id("card", f"{title}:{index}:{cid}:duplicate", 80)
        used.add(cid)
        card = {"id": cid, "front": side(raw.get("front", [])), "back": side(raw.get("back", []))}
        source = raw.get("source")
        if isinstance(source, dict):
            card["source"] = {
                "type": str(source.get("type",""))[:80],
                "id": str(source.get("id",""))[:180],
                "title": str(source.get("title",""))[:180],
            }
        cards.append(card)
    now = now_iso()
    return {
        "type":"chalk-inverse-deck",
        "schema":1,
        "id":deck_id,
        "title":title,
        "description":description,
        "subject":subject,
        "created":str(recipe.get("created") or now)[:40],
        "updated":now,
        "cards":cards,
    }

def main():
    parser = argparse.ArgumentParser(description="Build a Chalk Inverse study deck from a structured recipe.")
    parser.add_argument("recipe")
    parser.add_argument("output")
    args=parser.parse_args()
    deck=build(load_json(args.recipe))
    dump_json(deck,args.output)
    print(f"Wrote {args.output}")

if __name__=="__main__":
    main()
