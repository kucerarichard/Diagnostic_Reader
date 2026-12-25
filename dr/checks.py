"""Two checks that need no model: one before a compile, one after a reading.

`inspect` answers what the compiler will see in a specimen file, before anything is written:
how many pieces it splits into, what each piece's card will say once the flags are merged,
and which pieces will reach the model with a filename where a title should be.

`verify` answers what a finished reading did with the specimen it was given: how much of the
text came back, and whether a calibration source was named outside the places the designation
policy allows. Both are arithmetic. Neither judges a reading.

The apparatus states both standards. The kernel's Reassembly Test holds that quotes read in
sequence must not reconstruct the poem, with a default ceiling under a quarter for
in-copyright work, and `0c-voice-designations` holds that a calibration source's identity
does not appear in generated output. What is missing is a way to check either without
reading the whole output by hand, which is what these do.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from .compile import split_meta
from .rundir import CARD_KEYS, RunDirError, card_header, specimen_body, split_specimens

WORD = re.compile(r"[\w']+")
IN_COPYRIGHT_CEILING = 0.25

COPYRIGHT_VALUES = ("the user's", "in copyright", "public domain", "unknown")
_FREE = re.compile(r"(?<!not )(?<!not in )(?<!not in the )\bpublic domain\b"
                   r"|\b(?:not|no longer|never|out of)\s+(?:in\s+|under\s+)?copyright"
                   r"|\bcopyright\s+(?:has\s+)?(?:expired|lapsed)\b")
_NOTICE = re.compile(r"©|\(c\)|\ball rights reserved\b|\bcopyrighted\b"
                     r"|\b(?:in|under)\s+copyright\b"
                     r"|\bcopyright\s+(?:by|held)\b"
                     r"|\bcopyright\b.*\b(?:1[5-9]|20)\d\d\b"
                     r"|\bnot (?:in )?(?:the )?public domain\b")


def copyright_status(value: str) -> str:
    """What a card's Copyright field says, as one of COPYRIGHT_VALUES, or "" if unreadable.

    The field takes four values, and a book prints none of them. It prints a notice, so a
    pasted notice counts as in copyright. An empty field is unknown. Anything else returns
    "", which the callers report, because a value dropped in silence looks like one that
    was read.
    """
    v = " ".join(value.lower().replace("\u2019", "'").split())
    if not v:
        return "unknown"
    if _FREE.search(v):
        return "public domain"
    if _NOTICE.search(v):
        return "in copyright"
    if v.startswith("the user"):
        return "the user's"
    if "unknown" in v:
        return "unknown"
    return ""


# ---- inspect ---------------------------------------------------------------------

@dataclass
class Piece:
    index: int
    name: str
    card: Dict[str, str]
    lines: int
    words: int
    error: Optional[str] = None

    @property
    def titled(self) -> bool:
        return bool(self.card.get("title"))


def inspect(path: Path, sep: Optional[str], titles: bool, flags: Dict[str, str]) -> Tuple[List[Piece], str]:
    """What the compiler will see. Writes nothing."""
    raw = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    chunks = split_specimens(raw, sep, titles) if sep else [raw]
    header = card_header(flags)
    names = (["specimen.txt"] if len(chunks) == 1
             else [f"specimen-{i}.txt" for i in range(1, len(chunks) + 1)])
    out: List[Piece] = []
    for i, (chunk, name) in enumerate(zip(chunks, names), 1):
        try:
            body = specimen_body(chunk, header)
        except RunDirError as exc:
            out.append(Piece(i, name, {}, 0, 0, error=str(exc)))
            continue
        card, text = split_meta(body)
        out.append(Piece(i, name, card, len([l for l in text.split("\n") if l.strip()]),
                         len(WORD.findall(text))))
    return out, raw


# ---- verify ----------------------------------------------------------------------

@dataclass
class Reassembly:
    name: str
    words: int
    reproduced: int
    longest: int
    longest_text: str
    whole_lines: List[int] = field(default_factory=list)
    consecutive: List[int] = field(default_factory=list)
    copyright: str = ""

    @property
    def fraction(self) -> float:
        return self.reproduced / self.words if self.words else 0.0

    @property
    def ceiling_binds(self) -> bool:
        """The kernel sets the quarter ceiling for in-copyright work, and only for that.

        A specimen whose card says public domain, or the user's own, is not held to it. An
        unknown status is not in copyright either; it is unknown, and the operator decides.
        Reporting a figure against a ceiling that does not apply teaches a reader to ignore
        the check, which is worse than not making it.
        """
        return copyright_status(self.copyright) == "in copyright"


def _runs_found(poem_words: Sequence[str], haystack: str, floor: int = 3) -> Tuple[int, int, str]:
    """Longest contiguous run of the line present in the output, and how many words matched.

    Runs shorter than `floor` are not counted. Two words of ordinary English appear in any
    prose about a poem, and counting them would make every reading look like a reprint.

    The haystack is the output's words joined and space-padded, and every needle is padded
    too, so matching is on whole words. Plain substring matching finds `on the mat` inside
    `on the matter` and reports a quotation that was never made.
    """
    covered, longest, longest_text = set(), 0, ""
    n = len(poem_words)
    for size in range(n, floor - 1, -1):
        for s in range(n - size + 1):
            if all(k in covered for k in range(s, s + size)):
                continue
            frag = " ".join(poem_words[s:s + size])
            if f" {frag} " in haystack:
                covered.update(range(s, s + size))
                if size > longest:
                    longest, longest_text = size, frag
    return longest, len(covered), longest_text


def reassembly(specimen: Path, output: str) -> Reassembly:
    card, text = split_meta(specimen.read_text(encoding="utf-8-sig").replace("\r\n", "\n"))
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    # The output reduced to its words, lowercased, joined and space-padded. Matching on
    # whole words keeps `on the mat` from being found inside `on the matter`, and drops the
    # punctuation and line breaks a reading puts around a quotation.
    low = " " + " ".join(w.lower() for w in WORD.findall(output)) + " "
    words, reproduced, longest, longest_text = 0, 0, 0, ""
    for line in lines:
        w = [x.lower() for x in WORD.findall(line)]
        words += len(w)
        if not w:
            continue
        lg, cov, frag = _runs_found(w, low)
        reproduced += cov
        if lg > longest:
            longest, longest_text = lg, frag
    whole = [i + 1 for i, l in enumerate(lines)
             if len(WORD.findall(l)) >= 3
             and f" {' '.join(w.lower() for w in WORD.findall(l))} " in low]
    consec = [i + 1 for i in range(len(lines) - 1)
              if (i + 1) in whole and (i + 2) in whole]
    return Reassembly(specimen.name, words, reproduced, longest, longest_text, whole, consec,
                      card.get("copyright", "").strip().lower())


def source_names(output: str, sources: Sequence[str]) -> Dict[str, List[int]]:
    """Line numbers where a calibration source is named, so the operator can see where.

    A load-set table and a loading report name module files legitimately; a verdict does
    not. This reports position and leaves that reading to the operator, because the
    designation policy's zones are not marked in the text.
    """
    hits: Dict[str, List[int]] = {}
    for n, line in enumerate(output.split("\n"), 1):
        low = line.lower()
        for s in sources:
            if s.lower() in low:
                hits.setdefault(s, []).append(n)
    return hits
