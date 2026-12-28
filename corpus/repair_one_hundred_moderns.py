"""Repair author attribution in one-hundred-moderns_cleaned.txt.

Usage:
    python3 repair_one_hundred_moderns.py one-hundred-moderns_cleaned.txt [out.txt]

Writes the repaired corpus to out.txt (default: one-hundred-moderns_repaired.txt)
and an index to out.tsv: line, author, dates, title, standing.

The cleaning pass stamped each poem with the last author it recognized cleanly,
so a true header OCR'd onto one line was overwritten by the previous poet's name.
This script deletes every stamp, deletes the true headers from the foot of the
poem before, and writes one header above each poem from the table below.
Header lines are the only lines touched. Body text, OCR debris included, is not.
It asserts on every expected header line, so a different file fails loudly.
"""
import re
import sys

DATE = re.compile(r'^\s*[1I]\d[\dI]{2}\s*(\(\?\))?\s*[—–-]')

# True headers at the foot of the preceding poem: (line number, expected prefix).
TRAILING = [
    (619, '-E= Henry Wadsworth'), (688, 'John Greenleaf'), (1763, 'Frederick Goddard'),
    (1764, '1821-1873'), (2202, '; : William Vaughn'), (2479, 'Stephen Crane'),
    (2529, 'Robert Frost'), (2826, 'Carl Sandburg'), (3156, 'William Carlos'),
    (3364, 'Ezra Pound'), (3671, 'Marianne Moore'), (3760, '| Robinson Perens'),
    (3978, 'John Crowe'), (4025, 'T. S. Eliot'), (4292, 'Archibald'),
    (4351, 'e. e. cummings'), (4525, 'Louise Bogan'), (4578, 'Stephen Vincent'),
    (4727, 'E. B. White'), (4982, 'Kenneth Fearing'), (5025, 'Richard Eberhart'),
    (5078, 'Theodore Roethke'), (5330, 'Karl Shapiro'), (5509, 'Peter Viereck'),
    (5570, 'Robert Lowell'),
]

S = 'stamp'             # stamped header agrees with the text
P = 'page'              # true header on the corpus page, moved to its poem
R = 'page, repaired'    # true header on page; OCR damage repaired by recognition (P4)
T = 'subtitle'          # attribution from a subtitle on the page
V = 'recognition'       # no header survives; attributed by recognition (P4)
POS = 'position'        # no header; follows the preceding header on the page
U = 'unverified'        # stamp retained and not verified

def rows(lines, author, dates, standing):
    return {n: (author, dates, standing) for n in lines}

STARTS = {}
for block in [
    rows([3, 25, 41], 'Edward Taylor', '1644 (?) —1729', S),
    rows([77], 'Francis Hopkinson', '1737-1791', S),
    rows([170, 216], 'Philip Freneau', '1752-1832', S),
    rows([253], 'Joel Barlow', '1754-1812', V),
    rows([286], 'Anonymous', '', T),
    rows([363, 377, 407, 443, 475, 578], 'Ralph Waldo Emerson', '1803-1882', S),
    rows([625], 'Henry Wadsworth Longfellow', '1807-1882', P),
    rows([691], 'John Greenleaf Whittier', '1807-1892', P),
    rows([725], 'Oliver Wendell Holmes', '1809-1894', S),
    rows([767, 785, 818], 'Edgar Allan Poe', '1809-1849', S),
    rows([870], 'Jones Very', '1830-1880', S),
    rows([888, 933, 950], 'Henry David Thoreau', '1817-1862', S),
    rows([999], 'William Ellery Channing', '1818-1901', S),
    rows([1027], 'James Russell Lowell', '1819-1891', S),
    rows([1068], 'Anonymous', '', T),
    rows([1081], 'Julia Ward Howe', '1819-1910', S),
    rows([1116], 'Herman Melville', '1819-1891', S),
    rows([1156, 1204], 'Herman Melville', '1819-1891', POS),
    rows([1229, 1305, 1567, 1622, 1642, 1751], 'Walt Whitman', '1819-1892', R),
    rows([1768], 'Frederick Goddard Tuckerman', '1821-1873', P),
    rows([1800, 1820, 1875, 1899, 1927, 1939], 'Emily Dickinson', '1830-1886', S),
    rows([1957], 'Edward Rowland Sill', '1841-1887', S),
    rows([2014, 2054], 'Sidney Lanier', '1842-1881', S),
    rows([2206], 'William Vaughn Moody', '1869-1910', R),
    rows([2347, 2795, 2876, 4548], 'Anonymous', '', U),
    rows([2412, 2464], 'Edwin Arlington Robinson', '1869-1935', S),
    rows([2483], 'Stephen Crane', '1871-1900', R),
    rows([2513], 'Gertrude Stein', '1874-1946', S),
    rows([2533, 2580, 2712, 2749], 'Robert Frost', '1875-', P),
    rows([2829], 'Carl Sandburg', '1878-', P),
    rows([2897, 2971], 'Vachel Lindsay', '1879-1931', R),
    rows([3047], 'Wallace Stevens', '1879-1955', V),
    rows([3140], 'Wallace Stevens', '1879-1955', S),
    rows([3159], 'William Carlos Williams', '1883-', P),
    rows([3205], 'William Carlos Williams', '1883-', POS),
    rows([3279, 3299], 'Elinor Wylie', '1885-1928', S),
    rows([3368], 'Ezra Pound', '1885-', P),
    rows([3558], 'William Rose Benét', '1886-1950', S),
    rows([3675, 3722], 'Marianne Moore', '1887-', P),
    rows([3764, 3847], 'Robinson Jeffers', '1887-', R),
    rows([3982], 'John Crowe Ransom', '1888-', P),
    rows([4029, 4043, 4194, 4242, 4276], 'T. S. Eliot', '1888-', P),
    rows([4296], 'Archibald MacLeish', '1892-', P),
    rows([4355, 4413, 4433, 4441], 'e. e. cummings', '1894-', R),
    rows([4473], 'John Wheelwright', '1897-1940', R),
    rows([4529], 'Louise Bogan', '1897-', P),
    rows([4581], 'Stephen Vincent Benét', '1898-1943', R),
    rows([4730], 'E. B. White', '1899-', P),
    rows([4783, 4923], 'Hart Crane', '1899-1932', S),
    rows([4802], 'Hart Crane', '1899-1932', POS),
    rows([4967], 'Thomas Wolfe', '1900-1938', S),
    rows([4986], 'Kenneth Fearing', '1902-', P),
    rows([5029], 'Richard Eberhart', '1904-', P),
    rows([5081], 'Theodore Roethke', '1908-', R),
    rows([5196], 'James Agee', '1909-1955', S),
    rows([5224], 'James Agee', '1909-1955', U),
    rows([5253], 'Elizabeth Bishop', '1911-', V),
    rows([5333], 'Karl Shapiro', '1913-', R),
    rows([5512], 'Peter Viereck', '1916-', R),
    rows([5574], 'Robert Lowell', '1917-', P),
]:
    STARTS.update(block)


def main():
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else 'one-hundred-moderns_repaired.txt'
    L = [x.rstrip('\n') for x in open(src, encoding='utf-8')]
    drop = set()
    for n, prefix in TRAILING:
        assert L[n - 1].strip().startswith(prefix), f'line {n}: expected {prefix!r}'
        drop.add(n - 1)
    for i in range(len(L) - 2):
        head = i == 0 or not L[i - 1].strip()
        if head and L[i].strip() and len(L[i].strip()) < 45 and DATE.match(L[i + 1].strip()):
            drop.update({i, i + 1})
        elif head and L[i].strip() == 'Anonymous' and L[i + 1].strip():
            drop.add(i)
    heads = {}
    for n, (author, dates, standing) in STARTS.items():
        assert L[n - 1].strip(), f'line {n}: expected a title'
        j = n - 1
        while j > 0 and L[j - 1].strip() and (j - 1) not in drop:
            j -= 1
        heads[j] = (author, dates, standing, L[n - 1].strip())
    text, index = [], []
    for i, line in enumerate(L):
        if i in heads:
            author, dates, standing, title = heads[i]
            index.append(f'{len(text) + 1}\t{author}\t{dates}\t{title}\t{standing}')
            text += [author] + ([dates] if dates else [])
        if i not in drop:
            text.append(line)
    open(out, 'w', encoding='utf-8').write('\n'.join(text) + '\n')
    tsv = out.rsplit('.', 1)[0] + '.tsv'
    open(tsv, 'w', encoding='utf-8').write('line\tauthor\tdates\ttitle\tstanding\n' + '\n'.join(index) + '\n')
    print(f'{len(heads)} poems, {len(drop)} header lines removed -> {out}, {tsv}')


if __name__ == '__main__':
    main()
