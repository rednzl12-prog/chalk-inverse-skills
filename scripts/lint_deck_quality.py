#!/usr/bin/env python3
from __future__ import annotations
import argparse, re
from collections import Counter
from common import load_json

CONTEXT_RE=re.compile(r"\b(above|below|previous|next|this diagram|this graph|as shown|the following)\b",re.I)
WHAT_IS_RE=re.compile(r"^\s*(what is|define|what are)\b",re.I)
WORD_RE=re.compile(r"[A-Za-z0-9]+")

def side_text(blocks):
    if not isinstance(blocks,list):
        return ""
    return " ".join(str(b.get("value","")) for b in blocks if isinstance(b,dict) and b.get("kind") in {"text","math"}).strip()

def norm(s):
    return " ".join(WORD_RE.findall(s.lower()))

def lint(deck):
    warnings=[]
    cards=deck.get("cards",[]) if isinstance(deck,dict) else []
    fronts=[]
    def_count=0
    for i,c in enumerate(cards):
        f=side_text(c.get("front",[]))
        b=side_text(c.get("back",[]))
        nf=norm(f)
        fronts.append(nf)
        if WHAT_IS_RE.match(f):
            def_count+=1
        if not f:
            warnings.append(f"card {i+1}: empty retrieval cue")
        if not b:
            warnings.append(f"card {i+1}: empty answer")
        if CONTEXT_RE.search(f):
            warnings.append(f"card {i+1}: cue depends on nearby context and may fail after shuffle")
        if len(b)>900:
            warnings.append(f"card {i+1}: answer is very long; split or compress it")
        if len(f)>240:
            warnings.append(f"card {i+1}: front is unusually long")
        if f.count("?")>1 or len(re.findall(r"\band\b",f,re.I))>=3:
            warnings.append(f"card {i+1}: cue may test too many things at once")
        if nf and nf==norm(b):
            warnings.append(f"card {i+1}: answer merely repeats the cue")
        if nf and len(nf.split())>=4 and nf in norm(b):
            warnings.append(f"card {i+1}: back substantially echoes the front")
    counts=Counter(x for x in fronts if x)
    for cue,count in counts.items():
        if count>1:
            warnings.append(f'duplicate cue appears {count} times: "{cue[:100]}"')
    if len(cards)>=8 and def_count/len(cards)>0.55:
        warnings.append(f"deck is definition-heavy ({def_count}/{len(cards)} cards begin with definition-style cues); add application, comparison, mechanism, equation, or misconception retrieval")
    return warnings

def main():
    p=argparse.ArgumentParser(description="Heuristic quality lint for Chalk Inverse study decks.")
    p.add_argument("deck")
    p.add_argument("--strict",action="store_true")
    a=p.parse_args()
    deck=load_json(a.deck)
    warnings=lint(deck)
    if warnings:
        print("QUALITY WARNINGS")
        for w in warnings:
            print(f"- {w}")
        return 1 if a.strict else 0
    print("QUALITY PASS")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
