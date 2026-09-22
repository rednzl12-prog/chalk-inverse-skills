# Chalk Inverse deck format

Current interchange root:

```json
{
  "type": "chalk-inverse-deck",
  "schema": 1,
  "id": "deck-example",
  "title": "Example",
  "description": "",
  "subject": "Chemistry",
  "created": "2026-09-21T00:00:00Z",
  "updated": "2026-09-21T00:00:00Z",
  "cards": []
}
```

## Limits

- 500 cards/deck
- deck JSON: 16,000,000 characters in the current runtime check
- id: `[\w-]{1,80}`
- title: 160 chars
- description: 1,000 chars
- subject: 80 chars
- 24 blocks per side
- text/math block: 12,000 chars
- embedded image/drawing source: 4,000,000 chars
- total content per card: 8,000,000 chars

## Card

```json
{
  "id": "card-example",
  "front": [{ "kind": "text", "value": "What does ...?" }],
  "back": [
    { "kind": "text", "value": "Core answer." },
    { "kind": "math", "value": "\\Delta H_{\\mathrm{solution}}>0" }
  ],
  "source": {
    "type": "optional-provenance-type",
    "id": "optional-source-id",
    "title": "optional source title"
  }
}
```

## Supported side blocks

### Text
```json
{ "kind": "text", "value": "..." }
```

### Math
```json
{ "kind": "math", "value": "\\frac{a}{b}" }
```

### Image or drawing
Safe embedded raster data URLs only:
```json
{ "kind": "image", "src": "data:image/png;base64,...", "alt": "..." }
```

### Sticker
Only sticker ids known to the installed Chalk Inverse build are accepted:
```json
{ "kind": "sticker", "assetId": "known-id", "flip": false }
```

No arbitrary HTML is supported inside deck blocks.
