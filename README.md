# Bingo Card Generator

Generates a PDF of random bingo cards from a JSON data file, weighting items by rarity.

```
pip install -r requirements.txt
python bingo.py examples/office_meeting.json -p 10 -c 2 -o cards.pdf
```

| Option | Default | Description |
|---|---|---|
| `data_file` | — | JSON data file (see [docs/DATA_FORMAT.md](docs/DATA_FORMAT.md)) |
| `-o, --output` | `bingo_cards.pdf` | Output PDF |
| `-p, --pages` | 1 | Number of pages |
| `-s, --size` | 5 | Grid size N (N×N), 2–10 |
| `-c, --cards-per-page` | 1 | 1, 2, or 4 |
| `--page-size` | letter | `letter` or `a4` |
| `--seed` | random | Seed for reproducible output |

- Odd sizes have a FREE center square; even sizes have none.
- No item repeats within a card.
