"""Repair attribution and record boundaries in standup-poetry_cleaned.txt.

Usage:
    python3 repair_standup_poetry.py standup-poetry_cleaned.txt [out.txt]

Writes the repaired corpus to out.txt (default: standup-poetry_repaired.txt) and an
index to out.tsv: line, author, title as printed, body lines, lineation, standing.

The cleaner wrote an author line above each title it recognized. Where the book's
title and byline came through OCR on one line, it recognized nothing, and the poem
ran on inside the record before it, under the previous poem's author. This script
splits those fused lines into author and title, fixes OCR variants in author
names, and restores one boundary the cleaner misplaced. Header lines are the only
lines touched; body text, OCR debris and joined lineation included, is not. Every
edit asserts on the line it expects, so a different file fails loudly.
"""
import re
import statistics
import sys

# Author lines carrying OCR variants: line -> (as printed, repaired).
NAMES = {
    715: ('Marine Chernoff', 'Maxine Chernoff'),
    2172: ('P.H. Eloise Klein Healy', 'Eloise Klein Healy'),
    2794: ('Ron Koertgc', 'Ron Koertge'),
    3701: ('Lawrence Raab F', 'Lawrence Raab'),
    4424: ('Charles Harper IVehb', 'Charles Harper Webb'),
    4466: ('Terry Wolverlon', 'Terry Wolverton'),
    4549: ('Rqfael Zepeda', 'Rafael Zepeda'),
    4592: ('AIZolynas', 'Al Zolynas'),
    4620: ('AIZolynas', 'Al Zolynas'),
}

# Fused title-and-byline lines: line -> (expected text, author, title as printed).
FUSED = {
    114: ('EVIDENTLY, SHE SAYS, Ginger Andrews', 'Ginger Andrews', 'EVIDENTLY, SHE SAYS,'),
    617: ('the tragedy of the leaves Charles Bukowski', 'Charles Bukowski', 'the tragedy of the leaves'),
    643: ('trouble with Spain Charles Bukowski', 'Charles Bukowski', 'trouble with Spain'),
    726: ('white lady Lucille Clifton', 'Lucille Clifton', 'white lady'),
    742: ('wishes for sons Lucille Clifton', 'Lucille Clifton', 'wishes for sons'),
    1171: ('lrH DEALINC WITH NY PAIN Denise Duhamel', 'Denise Duhamel', 'lrH DEALINC WITH NY PAIN'),
    1651: ('SLOWLY I OPEN HY EYES (gangster soliloquy) Amy Gerstler', 'Amy Gerstler', 'SLOWLY I OPEN HY EYES (gangster soliloquy)'),
    1753: ('LIFE IS HAPPY, Albert Goldbarth', 'Albert Goldbarth', 'LIFE IS HAPPY,'),
    2098: ('DON’T CHEAPEN YOURSELF Jana Harris', 'Jana Harris', 'DON’T CHEAPEN YOURSELF'),
    2696: ('▲HAZED BY CHEKHOV David Kirby', 'David Kirby', 'HAZED BY CHEKHOV'),
    2937: ('▲ TRICK Steve Kowit', 'Steve Kowit', 'TRICK'),
    3312: ('I LOVE YOU SWEATHEART" Thomas Lux', 'Thomas Lux', 'I LOVE YOU SWEATHEART"'),
    4402: ('BIBLICAL ALSO-RANS Charles /larper Webb', 'Charles Harper Webb', 'BIBLICAL ALSO-RANS'),
}

# Wallace's title split across two lines, the second fused with his byline.
WALLACE = (4324, 'IN A', 'PICr S EYE Ronald Wallace', 'Ronald Wallace', 'IN A PICr S EYE')

# Moramarco: the cleaner's author line sits one line early, above the last line of
# Fortune Cookies, which is fused with the title of the next poem.
MORAMARCO = (3451, 'Fred Moramarco', '“ANY ROUGH TIMES ARE NOW BE!IIND YOU”? NOVEL',
             '“ANY ROUGH TIMES ARE NOW BE!IIND YOU”?', 'NOVEL')


def main():
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else 'standup-poetry_repaired.txt'
    L = [x.rstrip('\n') for x in open(src, encoding='utf-8')]
    new = {}      # line index -> replacement lines
    standing = {}  # (author, title) -> standing
    for n, (old, fix) in NAMES.items():
        assert L[n - 1].strip() == old, f'line {n}: expected {old!r}'
        new[n - 1] = [fix]
        standing[n] = 'stamp, name repaired (P4)'
    for n, (old, author, title) in FUSED.items():
        assert L[n - 1].strip() == old, f'line {n}: expected {old!r}'
        new[n - 1] = ['', author, title]
        standing[n] = 'fused byline split'
    n, a, b, author, title = WALLACE
    assert (L[n - 1].strip(), L[n].strip()) == (a, b), f'line {n}: Wallace title'
    new[n - 1] = ['', author, title]
    new[n] = []
    standing[n] = 'fused byline split'
    n, stamp, fused, tail, title = MORAMARCO
    assert (L[n - 1].strip(), L[n].strip()) == (stamp, fused), f'line {n}: Moramarco'
    new[n - 1] = []
    new[n] = [tail, '', stamp, title]
    standing[n] = 'stamp moved to its poem'

    text = []
    origin = []
    for i, line in enumerate(L):
        rep = new.get(i, [line])
        text += rep
        origin += [i + 1] * len(rep)
    open(out, 'w', encoding='utf-8').write('\n'.join(text) + '\n')

    fused_authors = {f[1] for f in FUSED.values()} | {WALLACE[3], MORAMARCO[1]}

    def is_title(x):
        letters = re.sub(r'[^A-Za-z]', '', x)
        return bool(letters) and letters.isupper() and len(x) < 90

    def is_author(i):
        x = text[i].strip()
        return ((i == 0 or not text[i - 1].strip()) and i + 1 < len(text) and text[i + 1].strip()
                and re.fullmatch(r"[A-Z][A-Za-z\.’' \-]+[a-z]", x) is not None
                and 2 <= len(x.split()) <= 4
                and (is_title(text[i + 1].strip()) or x in fused_authors))

    stamped = [i for i in range(len(text)) if is_author(i)]
    rows = []
    for k, i in enumerate(stamped):
        end = stamped[k + 1] if k + 1 < len(stamped) else len(text)
        body = [x for x in text[i + 2:end] if x.strip()]
        lens = [len(x) for x in body] or [0]
        med = statistics.median(lens)
        joined = any(l > max(100, 2.5 * med) for l in lens) and med < 60 and len(body) >= 6
        rows.append((i + 1, text[i].strip(), text[i + 1].strip(), len(body),
                     'joined lines likely' if joined else 'as printed',
                     standing.get(origin[i + 1], standing.get(origin[i], 'stamp'))))
    tsv = out.rsplit('.', 1)[0] + '.tsv'
    with open(tsv, 'w', encoding='utf-8') as f:
        f.write('line\tauthor\ttitle as printed\tbody lines\tlineation\tstanding\n')
        for r in rows:
            f.write('\t'.join(map(str, r)) + '\n')
    print(f'{len(rows)} poems by {len({r[1] for r in rows})} poets -> {out}, {tsv}')


if __name__ == '__main__':
    main()
