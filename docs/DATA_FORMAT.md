# Bingo Data File Format (v1)

Instructions for humans and AI agents creating new data files.
Machine-readable schema: [`schema/bingo_data.schema.json`](../schema/bingo_data.schema.json).

## Structure

```json
{
  "version": 1,
  "name": "Office Meeting Bingo",
  "description": "Things heard in a typical weekly meeting.",
  "items": [
    { "text": "Can everyone see my screen?", "rarity": "common" },
    { "text": "You're on mute", "rarity": "common" },
    { "text": "Dog barks", "rarity": "uncommon" },
    { "text": "Meeting ends early", "rarity": "legendary" }
  ]
}
```

| Field | Required | Notes |
|---|---|---|
| `version` | yes | Must be `1`. |
| `name` | no | Theme name (informational). |
| `description` | no | Context/audience notes (informational). |
| `items` | yes | Array of item objects. |
| `items[].text` | yes | Square text. Unique (case-insensitive). Aim for ≤ 40 characters. |
| `items[].rarity` | no | `common` (default), `uncommon`, `rare`, `legendary`. |

## Rarity

Rarity sets a relative selection weight. Higher weight = appears on more cards.

| Tier | Weight | Intended meaning |
|---|---|---|
| common | 10 | Happens almost every time |
| uncommon | 5 | Happens often |
| rare | 2 | Happens occasionally |
| legendary | 1 | Surprising / unlikely |

Items are drawn without replacement per card, so no card repeats an item.

## Item count

A card of size N×N needs `N*N - 1` items when N is odd (center is FREE) and `N*N`
when N is even (no FREE square). Default 5×5 needs **24**. For good variety between
cards, provide **at least 1.5–2× the required count** (≈ 40–50 items for 5×5).

## Guidelines for AI agents

1. Ask/infer the theme, audience, and grid size; size the list accordingly.
2. Keep phrases short, concrete, and observable (something a player can mark).
3. Suggested mix: ~40% common, ~30% uncommon, ~20% rare, ~10% legendary.
4. Do not include "FREE" as an item; it is added automatically.
5. Output valid UTF-8 JSON matching the schema; no comments or trailing commas.
6. Validate: `python bingo.py your_file.json -o test.pdf`.
