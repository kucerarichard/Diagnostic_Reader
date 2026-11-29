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

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import List, Optional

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
    specimen: Path
    created: bool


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


def subdir_for(task: str, label: Optional[str]) -> str:
    return f"{task}-{slugify(label)}" if label else task


def card_header(meta: dict) -> str:
    """A header block from the card flags, so the saved specimen describes itself."""
    lines = [f"{k.title() if k != 'found by' else 'Found by'}: {meta[k]}"
             for k in CARD_KEYS if meta.get(k)]
    return "\n".join(lines) + "\n\n" if lines else ""


def specimen_body(text: str, header: str) -> str:
    """The canonical text: the supplied card header, or one built from the flags."""
    body = text if text.startswith(tuple(k.title() + ":" for k in CARD_KEYS)) else header + text
    return body if body.endswith("\n") else body + "\n"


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


def prepare(name: str, task: str, label: Optional[str], root: Path,
            specimen_text: Optional[str], header: str, force: bool) -> Run:
    """Resolve the run, place the specimen, and return the paths a compile needs.

    Every refusal happens before anything is written. The specimen is checked first,
    because replacing one invalidates every compile in the run that is pinned to it, and
    that is the worse of the two things this guards against.
    """
    slug = slugify(name)
    run_dir, creating = locate(slug, root)
    sp = run_dir / "specimen.txt"
    out = run_dir / subdir_for(task, label)

    body = None
    if specimen_text is not None:
        body = specimen_body(specimen_text, header)
        check_specimen(sp, body, force)
    elif not sp.is_file():
        raise RunDirError(
            f"no specimen in {run_dir}. Give --specimen once for a new run; later commands in "
            f"the same run reuse specimen.txt.")
    guard_out(out, force)

    run_dir.mkdir(parents=True, exist_ok=True)
    if body is not None:
        sp.write_text(body, encoding="utf-8", newline="\n")
    out.mkdir(parents=True, exist_ok=True)
    return Run(dir=run_dir, out=out, specimen=sp, created=creating)


def card_stub(run: Run) -> Optional[Path]:
    """Start a RUN-CARD.md if the run has none. tools/run-card.py fills it properly."""
    card = run.dir / "RUN-CARD.md"
    if card.exists():
        return None
    card.write_text(
        f"# Run card: {run.dir.name}\n\n"
        "Started by `dr --run`. Fill it from the manifests once the compiles are done:\n\n"
        "```\n"
        f"python tools/run-card.py {run.dir.as_posix()} --force\n"
        "```\n\n"
        "That reconstructs the commands and the conditions. What it cannot reconstruct, and\n"
        "what matters most when a prompt is handed to an agent rather than pasted into a\n"
        "chat, is which model ran it and what it was told beyond the prompt. Suite section 5\n"
        "asks for both and nothing else records them.\n",
        encoding="utf-8", newline="\n")
    return card


def compiles_in(run_dir: Path) -> List[str]:
    return sorted(d.name for d in run_dir.iterdir()
                  if d.is_dir() and (d / "build-manifest.json").is_file())
