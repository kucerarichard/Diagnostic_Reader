"""The run-directory convention: one directory per specimen, one subdirectory per compile.

`--out` writes a compile wherever it is pointed, which leaves the operator to invent a
layout, create the directory, put the specimen somewhere, and repeat the path on every
command. `--run NAME` supplies the layout instead:

    runs/2026-11-29-couriers/
      specimen.txt          the canonical specimen, carded, hashed by every compile here
      RUN-CARD.md           started on creation
      read/                 prompt.md, build-manifest.json
      workshop/
      read-vise/            a second read under --label vise

A run is found by its slug, not its date, so a command issued days later lands in the same
directory rather than starting a new one. The specimen is written once and reused: the
second command needs no `--specimen` at all.

The canonical specimen is the pinned artifact. Compiles record its sha256, so this module
refuses to overwrite it with different text unless told to, and refuses to overwrite a
compile that is already there. Both guards exist because a run directory is a record.
"""
from __future__ import annotations

import os
import re
import shlex
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import List, Optional, Sequence

SLUG_RE = re.compile(r"[^a-z0-9]+")
DATED_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-")
CARD_KEYS = ("title", "author", "date", "edition", "kind", "unit", "provenance",
             "copyright", "found by")


class RunDirError(ValueError):
    pass


@dataclass
class Run:
    dir: Path
    out: Path
    specimens: List[Path]
    created: bool

    @property
    def specimen(self) -> Path:
        return self.specimens[0]


def slugify(name: str) -> str:
    s = SLUG_RE.sub("-", name.strip().lower()).strip("-")
    if not s:
        raise RunDirError(f"--run {name!r} has no usable characters in it")
    return s


def locate(slug: str, root: Path, today: Optional[str] = None) -> tuple:
    """Where runs/<any-date>-<slug> is or would go. Creates nothing.

    Nothing here touches the disk, so a command that is going to be refused is refused
    before a half-made run directory exists to confuse the next one.
    """
    hits = sorted((d for d in root.iterdir()
                   if d.is_dir() and DATED_RE.sub("", d.name) == slug),
                  key=lambda d: d.name, reverse=True) if root.is_dir() else []
    if hits:
        return hits[0], False
    return root / f"{today or date.today().isoformat()}-{slug}", True


def find_run(name: str, root: Path, today: Optional[str] = None) -> tuple:
    """The run a `--run` value names: `swan`, `2026-11-29-swan`, or `runs/2026-11-29-swan`.

    A short name finds the newest run with that slug. A dated name means that folder and no
    other, which is how to reach the older of two runs that share a slug. A path is the
    folder it points to, and has to sit under `root`, where the command would write.
    """
    if "/" in name or os.sep in name:
        path = Path(name)
        if path.parent.resolve() == root.resolve():
            name = path.name
        elif path.is_dir():
            raise RunDirError(f"{path} is not directly under {root}. Pass --runs-dir "
                              f"{path.parent.as_posix()} to work there.")
    slug = slugify(name)
    if DATED_RE.match(slug):
        path = root / name if (root / name).is_dir() else root / slug
        return path, not path.is_dir()
    return locate(slug, root, today)


def existing_run(name: str, root: Path) -> Path:
    """An existing run by any of the names find_run takes, or any directory by its path.

    For the commands that only read a run. The run is looked for first, so a run called
    `tests` is not taken for the directory of that name in the repository root.
    """
    problem = f"no run named {name} under {root}"
    try:
        path, missing = find_run(name, root)
        if not missing:
            return path
    except RunDirError as exc:
        problem = str(exc)
    if Path(name).is_dir():
        return Path(name)
    raise RunDirError(problem)


def subdir_for(task: str, label: Optional[str]) -> str:
    return f"{task}-{slugify(label)}" if label else task


def card_header(meta: dict) -> str:
    """A header block from the card flags, so the saved specimen describes itself."""
    lines = [f"{k.title() if k != 'found by' else 'Found by'}: {meta[k]}"
             for k in CARD_KEYS if meta.get(k)]
    return "\n".join(lines) + "\n\n" if lines else ""


BLANK_RUN = re.compile(r"\n[ \t]*\n[ \t]*\n+")


def split_specimens(text: str, sep: str, titles: bool) -> List[str]:
    """One pasted file into several specimens.

    `sep` is `blank`, meaning a run of two or more blank lines, or a literal line: any line
    whose stripped text equals `sep` is a separator and is consumed. A single blank line is
    never a separator, because that is a stanza break.

    With `titles`, a chunk whose first line is followed by a blank line has that line taken
    as its title and written as a header block. It is opt-in: a poem can open on a short line
    that is not a title, and guessing silently would put a line of the poem on the card.
    """
    text = text.replace("\r\n", "\n")
    if sep == "blank":
        chunks = BLANK_RUN.split(text)
    else:
        cur, chunks = [], []
        for line in text.split("\n"):
            if line.strip() == sep:
                chunks.append("\n".join(cur)); cur = []
            else:
                cur.append(line)
        chunks.append("\n".join(cur))
    out = []
    for c in (c.strip("\n") for c in chunks):
        if not c.strip():
            continue
        out.append(_title_header(c) if titles else c)
    if not out:
        raise RunDirError("splitting produced no specimens; check the separator")
    return out


def _title_header(chunk: str) -> str:
    """Take a first line followed by a blank line as the chunk's title."""
    if chunk.startswith(tuple(k.title() + ":" for k in CARD_KEYS)):
        return chunk
    lines = chunk.split("\n")
    if len(lines) >= 3 and lines[0].strip() and not lines[1].strip():
        return f"Title: {lines[0].strip()}\n\n" + "\n".join(lines[2:]).lstrip("\n")
    return chunk


def _label(key: str) -> str:
    return "Found by" if key == "found by" else key.title()


def specimen_body(text: str, header: str) -> str:
    """The canonical text: the card flags merged with whatever card the piece carries.

    The flags describe the whole run, which is what an author, an edition, a provenance and
    a copyright status usually are. A piece's own keys are more specific and win, so a title
    lifted from a split, or one hand-written into a piece, keeps its place while the shared
    fields fill in around it.
    """
    from .compile import split_meta                      # deferred: compile is heavier

    own, body = split_meta(text)
    if not own and _looks_carded(text):
        raise RunDirError(
            "this specimen opens like a card but does not parse as one. A card is `Key: value` "
            "lines with no blank line between them, then one blank line, then the text, and "
            "each value sits on a single line. A value wrapped onto a second line ends the "
            "card, and the whole block is then read as part of the poem.")
    shared, _ = split_meta(header) if header else ({}, "")
    merged = {**shared, **own}
    if not merged:
        return text if text.endswith("\n") else text + "\n"
    lines = [f"{_label(k)}: {merged[k]}" for k in CARD_KEYS if k in merged]
    extra = sorted(k for k in merged if k not in CARD_KEYS)
    lines += [f"{_label(k)}: {merged[k]}" for k in extra]
    return "\n".join(lines) + "\n\n" + body.strip("\n") + "\n"


def _looks_carded(text: str) -> bool:
    first = text.split("\n", 1)[0].strip()
    return any(first.lower().startswith(k + ":") for k in CARD_KEYS)


def specimen_names(n: int) -> List[str]:
    """One specimen keeps the plain name, so single-specimen runs are unchanged."""
    return ["specimen.txt"] if n == 1 else [f"specimen-{i}.txt" for i in range(1, n + 1)]


def check_specimen(path: Path, body: str, force: bool) -> None:
    """Refuse to change a specimen other compiles in this run are pinned to."""
    if not path.exists() or force:
        return
    if path.read_text(encoding="utf-8-sig").replace("\r\n", "\n") != body:
        raise RunDirError(
            f"{path} already holds different text. Every compile in this run is pinned to its "
            f"sha256, so replacing it invalidates them. Pass --force to replace it, or use a "
            f"different --run name.")


def guard_out(out: Path, force: bool) -> None:
    existing = [p.name for p in out.glob("prompt*.md")] if out.is_dir() else []
    if existing and not force:
        raise RunDirError(
            f"{out} already holds {', '.join(sorted(existing))}. Pass --force to overwrite, or "
            f"--label NAME to put this variant beside it.")


def existing_specimens(run_dir: Path) -> List[Path]:
    one = run_dir / "specimen.txt"
    if one.is_file():
        return [one]
    return sorted(run_dir.glob("specimen-*.txt"),
                  key=lambda p: int(re.sub(r"\D", "", p.stem) or 0))


def prepare(name: str, task: str, label: Optional[str], root: Path,
            specimen_texts: Optional[List[str]], header: str, force: bool) -> Run:
    """Resolve the run, place the specimens, and return the paths a compile needs.

    Every refusal happens before anything is written. The specimens are checked first,
    because replacing one invalidates every compile in the run that is pinned to it, and
    that is the worse of the two things this guards against.
    """
    run_dir, creating = find_run(name, root)
    out = run_dir / subdir_for(task, label)

    bodies, paths = None, existing_specimens(run_dir)
    if specimen_texts:
        bodies = [specimen_body(t, header) for t in specimen_texts]
        names = specimen_names(len(bodies))
        if paths and not force and sorted(p.name for p in paths) != sorted(names):
            raise RunDirError(
                f"{run_dir} already holds {', '.join(sorted(p.name for p in paths))} and this "
                f"command would write {', '.join(names)}. Every compile in this run is pinned "
                f"to the specimens it read. Pass --force, or use a different --run name.")
        paths = [run_dir / n for n in names]
        for p, b in zip(paths, bodies):
            check_specimen(p, b, force)
    elif not paths:
        raise RunDirError(
            f"no specimen in {run_dir}. Give --specimen once for a new run; later commands in "
            f"the same run reuse what is already there.")
    guard_out(out, force)

    run_dir.mkdir(parents=True, exist_ok=True)
    if bodies is not None:
        for p, b in zip(paths, bodies):
            p.write_text(b, encoding="utf-8", newline="\n")
    out.mkdir(parents=True, exist_ok=True)
    return Run(dir=run_dir, out=out, specimens=paths, created=creating)


COMMAND_FILE = "command.txt"


def _quote(arg: str) -> str:
    """Quote one argument so the recorded line can be pasted back into this platform's shell.

    argv arrives already split, so the quoting the operator typed is gone and has to be
    rebuilt. The rules differ between shells, so each platform gets a line its own shell
    will parse: POSIX quoting through shlex, and double quotes on Windows, where a literal
    double quote inside a value is doubled the way cmd and PowerShell both read it.
    """
    if arg and not any(c in arg for c in ' \t\n"\'\\|&<>^$`(){}[];*?#~='):
        return arg
    if os.name != "nt":
        return shlex.quote(arg)
    return '"' + arg.replace('"', '""') + '"'


def record_command(out_dir: Path, argv: Optional[Sequence[str]] = None) -> Optional[Path]:
    """Write the command as typed beside the compile it produced.

    The manifest cannot hold this. It records the request as the resolver parsed it and
    carries no timestamp, so that identical inputs produce an identical manifest; the
    command that split a source file into specimens is not recoverable from it, and a
    shell history dies with its terminal. One line per compile, next to the manifest.
    """
    args = list(sys.argv[1:] if argv is None else argv)
    line = " ".join(["python", "-m", "dr"] + [_quote(a) for a in args])
    try:
        path = out_dir / COMMAND_FILE
        path.write_text(line + "\n", encoding="utf-8", newline="\n")
        return path
    except OSError:
        return None


@dataclass
class Compile:
    """One compiled prompt inside a run, and whether its reply came back."""
    name: str
    answered: bool


@dataclass
class Survey:
    """Where one run was left off, read entirely off the disk.

    It reports what is there, not what was done. Nothing records that `verify` was run,
    so nothing here claims it was; the stages it can see are whether a compile has a
    reply saved beside it and whether the run card still has blanks in it.
    """
    dir: Path
    specimens: int
    compiles: List[Compile]
    card: str          # "none", "stub", or "filled"
    todos: int

    @property
    def unanswered(self) -> List[str]:
        return [c.name for c in self.compiles if not c.answered]

    @property
    def tracked(self) -> bool:
        """Whether this is a reading in progress or a place compiles were put.

        A run directory has a specimen saved in it, a run card, or both. A directory
        holding nothing but compiles was written with --out, which the docs call a
        one-off that does not need a run, so there is no next step to prescribe for it.
        """
        return bool(self.specimens or self.card != "none")

    @property
    def next_step(self) -> str:
        if not self.tracked:
            return ""
        if not self.compiles:
            return "nothing compiled here yet"
        missing = self.unanswered
        if missing:
            # "." is a compile written straight into the directory, which has no subdir
            # to name, so naming it would read as a path rather than a place.
            where = "" if missing == ["."] else f" in {', '.join(missing)}"
            return f"save the reply as output.md{where}"
        if self.card == "none":
            return "start a run card"
        if self.card == "stub":
            return "fill the run card"
        if self.todos:
            return f"{self.todos} TODO line{'s' if self.todos != 1 else ''} on the card"
        return "done"


def survey(run_dir: Path) -> Survey:
    """Read one run directory and say where it stopped."""
    names = sorted(p.name for p in run_dir.glob("specimen*.txt"))
    compiles = []
    for mp in sorted(run_dir.glob("*/build-manifest.json")):
        d = mp.parent
        out = d / "output.md"
        answered = out.is_file() and out.stat().st_size > 0
        compiles.append(Compile(d.name, answered))
    if not compiles and (run_dir / "build-manifest.json").is_file():
        # A compile written straight into the directory with --out, not --run.
        out = run_dir / "output.md"
        compiles.append(Compile(".", out.is_file() and out.stat().st_size > 0))

    card_path = run_dir / "RUN-CARD.md"
    card, todos = "none", 0
    if card_path.is_file():
        try:
            text = card_path.read_text(encoding="utf-8")
        except OSError:
            text = ""
        card = "stub" if "Started by `dr --run`" in text else "filled"
        todos = sum(1 for ln in text.splitlines() if ln.lstrip().startswith("TODO"))
    return Survey(run_dir, len(names), compiles, card, todos)


def surveys(runs_dir: Path) -> List[Survey]:
    """Every run under a runs directory, newest first by name, since names start with a date."""
    if not runs_dir.is_dir():
        return []
    found = []
    for d in sorted(runs_dir.iterdir(), reverse=True):
        if not d.is_dir() or d.name.startswith("."):
            continue
        s = survey(d)
        if s.compiles or s.specimens:
            found.append(s)
    return found


def card_stub(run: Run) -> Optional[Path]:
    """Start a RUN-CARD.md if the run has none. tools/run-card.py fills it properly."""
    card = run.dir / "RUN-CARD.md"
    if card.exists():
        return None
    card.write_text(
        f"# Run card: {run.dir.name}\n\n"
        "Started by `dr --run`. Fill it from the manifests once the compiles are done:\n\n"
        "```\n"
        f"python tools/run-card.py {run.dir.as_posix()}\n"
        "```\n\n"
        "That reconstructs the conditions, and picks up the command you typed from the\n"
        "command.txt each compile leaves beside its manifest. What it cannot reconstruct,\n"
        "and what matters most when a prompt is handed to an agent rather than pasted into\n"
        "a chat, is which model ran it and what it was told beyond the prompt. Suite\n"
        "section 5 asks for both and nothing else records them.\n",
        encoding="utf-8", newline="\n")
    return card


def compiles_in(run_dir: Path) -> List[str]:
    return sorted(d.name for d in run_dir.iterdir()
                  if d.is_dir() and (d / "build-manifest.json").is_file())
