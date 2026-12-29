#!/usr/bin/env python3
"""Bingo card generator.

Generates a single PDF of randomized bingo cards from a JSON data file.
Item selection is weighted by rarity tier. See docs/DATA_FORMAT.md.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

RARITY_WEIGHTS = {"common": 10.0, "uncommon": 5.0, "rare": 2.0, "legendary": 1.0}
FREE_TEXT = "FREE"
FONT = "Helvetica"
FONT_BOLD = "Helvetica-Bold"


class DataFileError(Exception):
    pass


def load_items(path: Path) -> list[tuple[str, float]]:
    """Load and validate a data file. Returns list of (text, weight)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise DataFileError(f"Data file not found: {path}")
    except json.JSONDecodeError as e:
        raise DataFileError(f"Invalid JSON in {path}: {e}")

    if not isinstance(data, dict):
        raise DataFileError("Top-level value must be an object.")
    if data.get("version") != 1:
        raise DataFileError("'version' must be 1.")
    items = data.get("items")
    if not isinstance(items, list) or not items:
        raise DataFileError("'items' must be a non-empty array.")

    result, seen = [], set()
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            raise DataFileError(f"items[{i}] must be an object.")
        text = item.get("text")
        if not isinstance(text, str) or not text.strip():
            raise DataFileError(f"items[{i}].text must be a non-empty string.")
        text = text.strip()
        rarity = item.get("rarity", "common")
        if rarity not in RARITY_WEIGHTS:
            raise DataFileError(
                f"items[{i}].rarity '{rarity}' invalid; use one of {list(RARITY_WEIGHTS)}."
            )
        key = text.casefold()
        if key in seen:
            raise DataFileError(f"items[{i}] duplicates text '{text}'.")
        seen.add(key)
        result.append((text, RARITY_WEIGHTS[rarity]))
    return result


def weighted_sample(items: list[tuple[str, float]], k: int, rng: random.Random) -> list[str]:
    """Weighted sampling without replacement (Efraimidis-Spirakis)."""
    keyed = [(rng.random() ** (1.0 / w), text) for text, w in items]
    keyed.sort(reverse=True)
    return [text for _, text in keyed[:k]]


def make_card(items, size: int, rng: random.Random) -> list[list[str]]:
    has_free = size % 2 == 1
    needed = size * size - (1 if has_free else 0)
    picks = weighted_sample(items, needed, rng)
    rng.shuffle(picks)
    grid = [[""] * size for _ in range(size)]
    it = iter(picks)
    mid = size // 2
    for r in range(size):
        for c in range(size):
            grid[r][c] = FREE_TEXT if has_free and r == mid and c == mid else next(it)
    return grid


def fit_text(text: str, font: str, box: float, max_size: float):
    """Find the largest font size so wrapped text fits in a square box."""
    pad = box * 0.08
    width = box - 2 * pad
    size = max_size
    while size > 4:
        lines = simpleSplit(text, font, size, width)
        if len(lines) * size * 1.15 <= box - 2 * pad and all(
            stringWidth(ln, font, size) <= width for ln in lines
        ):
            return lines, size
        size -= 0.5
    return simpleSplit(text, font, 4, width), 4


def draw_card(c: canvas.Canvas, grid, x: float, y: float, side: float):
    size = len(grid)
    cell = side / size
    max_font = min(18.0, cell * 0.28)
    c.setLineWidth(1.5)
    c.rect(x, y, side, side)
    c.setLineWidth(0.75)
    for i in range(1, size):
        c.line(x + i * cell, y, x + i * cell, y + side)
        c.line(x, y + i * cell, x + side, y + i * cell)
    for r in range(size):
        for col in range(size):
            text = grid[r][col]
            font = FONT_BOLD if text == FREE_TEXT else FONT
            lines, fs = fit_text(text, font, cell, max_font)
            cx = x + col * cell + cell / 2
            top = y + side - r * cell
            block = len(lines) * fs * 1.15
            ty = top - (cell - block) / 2 - fs
            c.setFont(font, fs)
            for ln in lines:
                c.drawCentredString(cx, ty + fs * 0.15, ln)
                ty -= fs * 1.15


def card_slots(page_w, page_h, per_page, margin=36.0):
    """Return list of (x, y, side) for card positions on a page."""
    cols, rows = {1: (1, 1), 2: (1, 2), 4: (2, 2)}[per_page]
    gap = margin / 2
    slot_w = (page_w - 2 * margin - (cols - 1) * gap) / cols
    slot_h = (page_h - 2 * margin - (rows - 1) * gap) / rows
    side = min(slot_w, slot_h)
    slots = []
    for r in range(rows):
        for col in range(cols):
            sx = margin + col * (slot_w + gap) + (slot_w - side) / 2
            sy = page_h - margin - (r + 1) * slot_h - r * gap + (slot_h - side) / 2
            slots.append((sx, sy, side))
    return slots


def generate(items, output: Path, pages: int, size: int, per_page: int, page_size, seed):
    rng = random.Random(seed)
    pw, ph = page_size
    c = canvas.Canvas(str(output), pagesize=page_size)
    slots = card_slots(pw, ph, per_page)
    for _ in range(pages):
        for x, y, side in slots:
            draw_card(c, make_card(items, size, rng), x, y, side)
        c.showPage()
    c.save()


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Generate a PDF of random bingo cards.")
    p.add_argument("data_file", type=Path, help="Path to JSON data file (see docs/DATA_FORMAT.md)")
    p.add_argument("-o", "--output", type=Path, default=Path("bingo_cards.pdf"))
    p.add_argument("-p", "--pages", type=int, default=1, help="Number of PDF pages (default 1)")
    p.add_argument("-s", "--size", type=int, default=5, help="Grid size N for NxN (default 5)")
    p.add_argument("-c", "--cards-per-page", type=int, choices=[1, 2, 4], default=1)
    p.add_argument("--page-size", choices=["letter", "a4"], default="letter")
    p.add_argument("--seed", type=int, default=None, help="Random seed for reproducible output")
    return p.parse_args(argv)


def main(argv=None) -> int:
    a = parse_args(argv)
    if a.pages < 1:
        print("error: --pages must be >= 1", file=sys.stderr)
        return 2
    if not 2 <= a.size <= 10:
        print("error: --size must be between 2 and 10", file=sys.stderr)
        return 2
    try:
        items = load_items(a.data_file)
    except DataFileError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    needed = a.size * a.size - (1 if a.size % 2 else 0)
    if len(items) < needed:
        print(f"error: {a.size}x{a.size} card needs {needed} items; data file has {len(items)}.",
              file=sys.stderr)
        return 1
    page_size = letter if a.page_size == "letter" else A4
    generate(items, a.output, a.pages, a.size, a.cards_per_page, page_size, a.seed)
    print(f"Wrote {a.pages * a.cards_per_page} card(s) on {a.pages} page(s) to {a.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
