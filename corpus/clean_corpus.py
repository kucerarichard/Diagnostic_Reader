#!/usr/bin/env python3
"""
clean_corpus.py

Best-effort cleanup of OCR/scan garbage in plain-text poetry corpora, and
normalization into one consistent per-poem shape:

    Author
    Dates (if any)
    TITLE
    poem body...
    <blank line>

    Author
    Dates (if any)
    TITLE
    poem body...
    <blank line>

Every poem entry gets this exact shape, in this order, always ending with
a blank line — regardless of which of the two source layouts it came from:

  Style A (author declared once, applies to a whole run of poems):
      Edward Taylor, 1644 (?) —1729
      HUSWIFERY
      ...poem...
      UPON WHAT BASE
      ...poem...
    Both poems get "Edward Taylor" / "1644 (?) —1729" repeated in the
    normalized output, since the byline isn't repeated in the source.

  Style B (author given right after each title, no dates):
      FOR DESIRE KimAddonizio
      ...poem...
    Becomes:
      Kim Addonizio
      FOR DESIRE
      ...poem...
    (no dates line, since none was given)

Distinguishing the two: a standalone name-like line found immediately
BEFORE a title is treated as a persistent (Style A) declaration that
carries forward to every following poem until a new one appears. A
name-like line found immediately AFTER a title is treated as a one-off
(Style B) author for that single poem only, and does not disturb the
persistent Style A author for whichever poems come after it.

Line-level fixes (applied first, before any of the above):

  - Removes lone page numbers on their own line: "85", "36"
  - Removes decorative section dividers made of stray x/w/* tokens:
    "x * x", "Ww Xx x", "x x X"
  - Removes mangled page numbers that picked up a stray character: "2A", "3'"
  - Removes lone stray consonants sitting alone on a line ("p", "r") left
    over from section-break glyphs that didn't OCR cleanly
  - Splits a title glued to an author name on one line, e.g.
    "FOR DESIRE KimAddonizio" -> "FOR DESIRE" / "Kim Addonizio" (also fixes
    the run-together name itself)
  - Known specific OCR misreads (character/word level):
      leading "1" that should be "I"   ("1 want" -> "I want")
      "I ler"  -> "Her"     (H misread as a split "I l")
      "I low"  -> "How"
      "TIl"    -> "I'll"
      a lone leading backslash standing in for a capital "A" ("\\ bout" -> "About")

What it deliberately leaves alone:
  - Titles (ALL CAPS lines) and author names are never rewritten in
    content, only recognized/repositioned.
  - Anything else short and ambiguous (a stray "See", "Ae", a garbled
    all-caps title like "COINC TO NORWAY") is left in place but written
    to a companion *_review.txt report with line numbers, so nothing
    gets silently deleted that might actually be real text.

Spelling-review pass (optional, review-only, never auto-applied):
  Uses pyspellchecker, if installed, to flag words that aren't in its
  dictionary and suggest close matches — e.g. "COINC" -> possible: coin,
  conic. Nothing is ever rewritten by this pass; suggestions only go to
  the review report, because poetry is full of archaic/invented words a
  spellchecker will flag that aren't actually errors ("Huswifery",
  "riggalld", "Smaragdine"). Every word is checked in ALL CAPS title
  lines; only lowercase words are checked in ordinary body lines.
  Install with:  pip install pyspellchecker --break-system-packages
  Disable with the --no-spellcheck flag if you'd rather skip it.

Usage:
    python3 clean_corpus.py input.txt [output.txt] [--no-spellcheck]

If output.txt is omitted, writes to input_cleaned.txt (and a matching
input_cleaned_review.txt report).
"""

import re
import sys
from pathlib import Path

try:
    from spellchecker import SpellChecker
    _SPELLCHECKER_AVAILABLE = True
except ImportError:
    _SPELLCHECKER_AVAILABLE = False

# ---------------------------------------------------------------------------
# Line-level garbage detectors
# ---------------------------------------------------------------------------

PAGE_NUMBER_RE = re.compile(r'^\s*\d+\s*$')

# Decorative divider lines: only x/X/w/W tokens and light punctuation,
# short overall length. Matches "x * x", "Ww Xx x", "x x X".
DECORATIVE_RE = re.compile(r'^[\sXxWw\*\.\|\-=~°]+$')
DECORATIVE_MAX_LEN = 25

# A page number that picked up one stray extra OCR character, e.g. "2A", "3'"
MANGLED_PAGE_NUMBER_RE_A = re.compile(r'^\d+[A-Za-z]$')
MANGLED_PAGE_NUMBER_RE_B = re.compile(r'^[A-Za-z]\d+$')
QUOTE_STRIP = "'\u2018\u2019\u2032\".,"

# A single stray consonant alone on a line (leftover section-break glyph).
# Vowels (a, i, o, u) are left to the "suspicious fragment" report instead,
# since those can occasionally be real one-letter words/interjections.
LONE_CONSONANT_RE = re.compile(r'^[bcdfghjklmnpqrstvwxyzBCDFGHJKLMNPQRSTVWXYZ]$')

# Author byline: a name followed by a year or year range, optionally with
# a "(?)" uncertainty marker, e.g. "Edward Taylor, 1644 (?) —1729"
AUTHOR_BYLINE_RE = re.compile(
    r'^(?P<name>.+?),\s*(?P<dates>\d{4}\s*(?:\(\?\))?\s*[-\u2014\u2013]\s*\d{4})\s*$'
)

# A plain name on its own line, no dates, e.g. "Kim Addonizio", "Anonymous",
# "Laurel Ann Bogen", "Laure-Anne Bosselaar". 1-4 capitalized words.
NAME_ONLY_RE = re.compile(
    r"^[A-Z][a-zA-Z.'\-]*(?:\s[A-Z][a-zA-Z.'\-]*){0,3}$"
)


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


def is_page_number(line: str) -> bool:
    return bool(PAGE_NUMBER_RE.match(line.strip()))


def is_decorative(line: str) -> bool:
    s = line.strip()
    if not s or len(s) > DECORATIVE_MAX_LEN:
        return False
    if not DECORATIVE_RE.match(s):
        return False
    if not re.search(r'[XxWw\*]', s):  # require at least one divider-ish token
        return False
    return True


def is_mangled_page_number(line: str) -> bool:
    s = line.strip().rstrip(QUOTE_STRIP)
    if not s or len(s) > 4:
        return False
    return bool(MANGLED_PAGE_NUMBER_RE_A.match(s) or MANGLED_PAGE_NUMBER_RE_B.match(s))


def is_lone_consonant(line: str) -> bool:
    return bool(LONE_CONSONANT_RE.match(line.strip()))


def parse_author_byline(line: str):
    """If the line is a 'Name, YYYY-YYYY' byline, return (name, dates).
    Otherwise return None."""
    m = AUTHOR_BYLINE_RE.match(line.strip())
    if not m:
        return None
    return m.group('name').strip(), m.group('dates').strip()


def is_author_byline(line: str) -> bool:
    return parse_author_byline(line) is not None


def is_name_only(line: str) -> bool:
    s = line.strip()
    if not s or is_title(line) or is_author_byline(line):
        return False
    return bool(NAME_ONLY_RE.match(s))


def is_suspicious_fragment(line: str, prev_blank: bool, next_blank: bool) -> bool:
    """Short, isolated, non-title, non-author lines that might be OCR
    noise but are too ambiguous to delete automatically. Flagged only."""
    s = line.strip()
    if not s or is_title(line) or is_author_byline(line):
        return False
    if len(s) <= 6 and (prev_blank or next_blank):
        return True
    return False


# ---------------------------------------------------------------------------
# Title + author "glued together by the scanner" splitting
# ---------------------------------------------------------------------------

# Matches: <ALL-CAPS TITLE WORDS><1-4 Title-Case name words>
# e.g. "FOR DESIRE KimAddonizio", "THE HOUSEWIFE Ginger Andrews"
TITLE_AUTHOR_RE = re.compile(
    r'^(?P<title>[A-Z0-9][A-Z0-9\s.,\':;\-]*[A-Z0-9])\s+'
    r'(?P<author>[A-Z][a-zA-Z.\-]*(?:\s[A-Z][a-zA-Z.\-]*){0,3})$'
)

CAMEL_SPLIT_RE = re.compile(r'(?<=[a-z])(?=[A-Z])')


def split_title_author(line: str):
    """If a line looks like a title glued to an author name, split it into
    (title, author). Returns None if the line doesn't match, or if the
    'title' portion isn't actually all-uppercase (i.e. it's just a normal
    sentence that happens to end in a capitalized word)."""
    s = line.strip()
    m = TITLE_AUTHOR_RE.match(s)
    if not m:
        return None
    title = m.group('title').strip()
    author = m.group('author').strip()
    # The title portion must be genuinely all-caps (ignoring digits/punct)
    letters = [c for c in title if c.isalpha()]
    if not letters or not all(c.isupper() for c in letters):
        return None
    # Author portion must contain at least one lowercase letter (otherwise
    # it's probably just more of the title, or an acronym)
    if not any(c.islower() for c in author):
        return None
    # Fix run-together names like "KimAddonizio" -> "Kim Addonizio"
    fixed_author = CAMEL_SPLIT_RE.sub(' ', author)
    return title, fixed_author


# ---------------------------------------------------------------------------
# Known specific OCR misreads (character/word level)
# ---------------------------------------------------------------------------

def apply_ocr_word_fixes(line: str, log: list, lineno: int) -> str:
    original = line

    # Leading "1" that should be the pronoun "I" ("1 want" -> "I want")
    new = re.sub(r'^1(?=\s)', 'I', line)
    if new != line:
        log.append(f"[fixed] line {lineno}: leading '1' -> 'I'")
        line = new

    # H misread as a split "I l" glyph pair
    new = re.sub(r'\bI ler\b', 'Her', line)
    if new != line:
        log.append(f"[fixed] line {lineno}: 'I ler' -> 'Her'")
        line = new

    new = re.sub(r'\bI low\b', 'How', line)
    if new != line:
        log.append(f"[fixed] line {lineno}: 'I low' -> 'How'")
        line = new

    # "TIl" -> "I'll"
    new = re.sub(r'\bTIl\b', "I'll", line)
    if new != line:
        log.append(f"[fixed] line {lineno}: 'TIl' -> \"I'll\"")
        line = new

    # Leading stray backslash standing in for a capital "A"
    new = re.sub(r'^\\+\s*', 'A', line)
    if new != line:
        log.append(f"[fixed] line {lineno}: leading '\\' -> 'A'")
        line = new

    if line != original:
        log.append(f"          before: {original!r}")
        log.append(f"          after:  {line!r}")
    return line


# ---------------------------------------------------------------------------
# Spelling suggestions (review-only — never auto-applied)
# ---------------------------------------------------------------------------

WORD_RE = re.compile(r"[A-Za-z']+")
MIN_WORD_LEN = 3


def check_spelling(line: str, checker, lineno: int, report: list, title_line: bool):
    if checker is None:
        return
    for word in WORD_RE.findall(line):
        core = word.strip("'")
        if len(core) < MIN_WORD_LEN:
            continue
        if not title_line and not core.islower():
            continue  # skip capitalized/proper-noun-ish words in body text
        lower = core.lower()
        if lower in checker:
            continue
        candidates = checker.candidates(lower)
        if candidates:
            candidates = sorted(candidates)[:3]
            report.append(
                f"[spelling?] line {lineno}: '{word}' not recognized -> "
                f"possible: {', '.join(candidates)}"
            )
        else:
            report.append(
                f"[spelling?] line {lineno}: '{word}' not recognized -> "
                f"no close match (may be archaic/invented)"
            )


# ---------------------------------------------------------------------------
# Pass 1: line-level fixes (garbage removal, OCR fixes, spelling flags)
# ---------------------------------------------------------------------------

def line_level_pass(lines, checker):
    cleaned = []
    report = []
    blank_pending = False

    for i, raw in enumerate(lines, start=1):
        line = raw.rstrip()
        stripped = line.strip()

        if is_page_number(line):
            report.append(f"[removed] line {i}: page number -> {raw!r}")
            continue

        if is_decorative(line):
            report.append(f"[removed] line {i}: decorative divider -> {raw!r}")
            continue

        if is_mangled_page_number(line):
            report.append(f"[removed] line {i}: mangled page number -> {raw!r}")
            continue

        if is_lone_consonant(line):
            report.append(f"[removed] line {i}: lone stray letter -> {raw!r}")
            continue

        if not stripped:
            if blank_pending:
                continue
            blank_pending = True
            cleaned.append("")
            continue

        blank_pending = False

        # Try splitting a glued title+author header line
        split = split_title_author(line)
        if split:
            title, author = split
            report.append(f"[split] line {i}: title/author glued together -> {raw!r}")
            report.append(f"          title:  {title!r}")
            report.append(f"          author: {author!r}")
            title = apply_ocr_word_fixes(title, report, i)
            author = apply_ocr_word_fixes(author, report, i)
            check_spelling(title, checker, i, report, title_line=True)
            cleaned.append(title)
            cleaned.append(author)
            continue

        # Apply known OCR word-level fixes
        line = apply_ocr_word_fixes(line, report, i)

        prev_blank = (i > 1 and not lines[i - 2].strip())
        next_blank = (i < len(lines) and not lines[i].strip())
        if is_suspicious_fragment(line, prev_blank, next_blank):
            report.append(f"[kept, review?] line {i}: {raw!r}")

        check_spelling(line, checker, i, report, title_line=is_title(line))

        cleaned.append(line)

    return cleaned, report


# ---------------------------------------------------------------------------
# Pass 2: parse poems out of the line-cleaned text, and normalize
# ---------------------------------------------------------------------------

def _next_nonblank(lines, i):
    while i < len(lines) and not lines[i].strip():
        i += 1
    return i


def parse_poems(lines):
    """Walk the line-cleaned text and pull out (author, dates, title, body)
    for every poem, correctly telling apart:
      - a persistent 'Style A' author declaration (name/byline sitting
        directly before a title — carries forward to later poems), from
      - a one-off 'Style B' author (name sitting directly after a title —
        applies to that single poem only).
    Returns (poems, warnings) where warnings lists any poem whose author
    could not be determined at all.
    """
    poems = []
    warnings = []
    current_author = None
    current_dates = ""
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]

        if not line.strip():
            i += 1
            continue

        # Is this line an author-like line (byline w/ dates, or name only)?
        byline = parse_author_byline(line)
        name_only = is_name_only(line) if byline is None else False

        if byline or name_only:
            nxt = _next_nonblank(lines, i + 1)
            if nxt < n and is_title(lines[nxt]):
                # Style A: persistent declaration -- carries forward
                if byline:
                    current_author, current_dates = byline
                else:
                    current_author, current_dates = line.strip(), ""
                i = nxt
                continue
            # else: falls through and gets treated as ordinary content below

        if is_title(line):
            # Merge consecutive ALL CAPS lines into one multi-line title
            title_parts = [line.strip()]
            i += 1
            while i < n and lines[i].strip() and is_title(lines[i]):
                title_parts.append(lines[i].strip())
                i += 1
            title = " ".join(title_parts)

            poem_author = current_author
            poem_dates = current_dates

            # Style B: a one-off name right after the title, only if it's
            # NOT itself immediately followed by another title (which
            # would mean it's really the *next* poem's Style A byline).
            j = _next_nonblank(lines, i)
            if j < n and is_name_only(lines[j]):
                j2 = _next_nonblank(lines, j + 1)
                if not (j2 < n and is_title(lines[j2])):
                    poem_author = lines[j].strip()
                    poem_dates = ""
                    i = j + 1

            # Collect body until the next title, or the next persistent
            # author declaration (name/byline immediately before a title)
            body = []
            while i < n:
                if is_title(lines[i]):
                    break
                if lines[i].strip():
                    b = parse_author_byline(lines[i])
                    if b or is_name_only(lines[i]):
                        peek = _next_nonblank(lines, i + 1)
                        if peek < n and is_title(lines[peek]):
                            break
                body.append(lines[i])
                i += 1

            while body and not body[0].strip():
                body.pop(0)
            while body and not body[-1].strip():
                body.pop()

            if poem_author is None:
                poem_author = "Unknown"
                warnings.append(f"[unknown author] poem: {title!r}")

            poems.append({
                "author": poem_author,
                "dates": poem_dates,
                "title": title,
                "body": body,
            })
            continue

        i += 1

    return poems, warnings


def normalize_poems(poems):
    """Render poems in the canonical shape:
        Author
        Dates (if any)
        TITLE
        body...
        <blank line>
    """
    out = []
    for poem in poems:
        out.append(poem["author"])
        if poem["dates"]:
            out.append(poem["dates"])
        out.append(poem["title"])
        out.extend(poem["body"])
        out.append("")  # blank line marks the end of this poem
    return out


# ---------------------------------------------------------------------------
# Top level
# ---------------------------------------------------------------------------

def clean_file(in_path: Path, out_path: Path, report_path: Path, checker=None):
    raw_lines = in_path.read_text(encoding="utf-8", errors="replace").splitlines()

    cleaned_lines, report = line_level_pass(raw_lines, checker)
    poems, warnings = parse_poems(cleaned_lines)
    normalized = normalize_poems(poems)

    report.append(f"\n--- {len(poems)} poems parsed ---")
    report.extend(warnings)

    out_path.write_text("\n".join(normalized) + "\n", encoding="utf-8")
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")


def main():
    args = [a for a in sys.argv[1:] if a != "--no-spellcheck"]
    no_spellcheck = "--no-spellcheck" in sys.argv

    if len(args) < 1:
        print("Usage: python3 clean_corpus.py input.txt [output.txt] [--no-spellcheck]")
        sys.exit(1)

    in_path = Path(args[0])
    if len(args) >= 2:
        out_path = Path(args[1])
    else:
        out_path = in_path.with_name(in_path.stem + "_cleaned" + in_path.suffix)

    report_path = out_path.with_name(out_path.stem + "_review.txt")

    checker = None
    if not no_spellcheck:
        if _SPELLCHECKER_AVAILABLE:
            checker = SpellChecker()
        else:
            print(
                "Note: pyspellchecker isn't installed, so the spelling-review "
                "pass will be skipped. Install it with:\n"
                "    pip install pyspellchecker --break-system-packages\n"
            )

    clean_file(in_path, out_path, report_path, checker=checker)
    print(f"Cleaned text written to: {out_path}")
    print(f"Review report written to: {report_path}")


if __name__ == "__main__":
    main()
