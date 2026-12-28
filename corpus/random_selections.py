#!/usr/bin/env python3
"""
random_selections.py

Prints N completely random poems from a corpus file that's already in the
normalized shape produced by clean_corpus.py:

    Author
    Dates (if any)
    TITLE
    poem body...
    <blank line>

Since clean_corpus.py already resolved and repeated the author (and
dates, if any) for every single poem, parsing here is just: split on
blank lines, and read the first 1-3 lines off each resulting block.

Usage:
    python3 random_selections.py corpus_cleaned.txt [-n 10] [--seed 42]
"""

import argparse
import random
import re
import sys
from pathlib import Path


def is_title(line: str) -> bool:
    """True if the line is (close to) an ALL CAPS title."""
    s = line.strip()
    if len(s) < 2:
        return False
    letters = [c for c in s if c.isalpha()]
    if not letters:
        return False
    upper = sum(1 for c in letters if c.isupper())
    return upper == len(letters)


def looks_like_dates(line: str) -> bool:
    """A dates line has a digit in it and isn't itself a title."""
    s = line.strip()
    return bool(s) and bool(re.search(r'\d', s)) and not is_title(s)


def parse_normalized(text: str):
    """Split normalized text into poem blocks on blank lines, and read
    off Author / (Dates) / TITLE / body from each block."""
    blocks = re.split(r'\n\s*\n', text.strip('\n'))
    poems = []
    for block in blocks:
        lines = [l for l in block.split('\n')]
        if len(lines) < 2:
            continue  # too short to be a real entry; skip

        author = lines[0].strip()
        idx = 1

        dates = ""
        if idx < len(lines) and looks_like_dates(lines[idx]):
            dates = lines[idx].strip()
            idx += 1

        if idx >= len(lines):
            continue  # malformed entry (no title/body); skip
        title = lines[idx].strip()
        idx += 1

        body = "\n".join(lines[idx:]).strip("\n")

        poems.append({
            "author": author,
            "dates": dates,
            "title": title,
            "body": body,
        })
    return poems


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("input", help="Path to the normalized corpus text file")
    ap.add_argument("-n", "--num", type=int, default=10, help="Number of random poems to show (default 10)")
    ap.add_argument("--seed", type=int, default=None, help="Random seed, for reproducible picks")
    args = ap.parse_args()

    in_path = Path(args.input)
    text = in_path.read_text(encoding="utf-8", errors="replace")

    poems = parse_normalized(text)
    if not poems:
        print("No poems found — is this the normalized/cleaned corpus file?", file=sys.stderr)
        sys.exit(1)

    if args.seed is not None:
        random.seed(args.seed)

    k = min(args.num, len(poems))
    picks = random.sample(poems, k)

    print(f"Found {len(poems)} poems in {in_path.name}. Showing {k} random picks:\n")
    print("=" * 70)
    for idx, poem in enumerate(picks, start=1):
        byline = poem["author"]
        if poem["dates"]:
            byline += f", {poem['dates']}"
        print(f"\n[{idx}] {poem['title']}")
        print(f"    — {byline}\n")
        print(poem["body"])
        print("\n" + "=" * 70)


if __name__ == "__main__":
    main()
