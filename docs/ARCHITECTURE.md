# Architecture

`chalk-inverse-skills` intentionally has two layers.

## Agent layer

The `skills/` folders teach an agent when and how to turn user material into a Chalk artifact. The study-deck skill carries educational judgment that cannot be reduced to schema checks: atomicity, cue quality, card-type balance, misconception handling, and deck-level signal-to-noise.

## Deterministic layer

The `scripts/` folder handles mechanical constraints:

- structured recipe → workspace JSON
- structured recipe → deck JSON
- workspace structure validation
- deck structure/content validation
- heuristic deck-quality warnings

This separation prevents prose instructions from becoming the only guard against malformed JSON while also preventing a schema validator from being mistaken for a pedagogy evaluator.

The main Chalk Inverse runtime is authoritative. This repository should track stable import/export boundaries rather than mirror every internal UI object.
