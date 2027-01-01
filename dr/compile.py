"""Write the prompt a load plan describes.

Output is one Markdown file (or several parts, split at file boundaries)
plus build-manifest.json. The prompt holds, in order: a header with the
load set and any withheld files, every planned framework file fenced and
labeled, the specimen card and text, and the operator request line. That is
the order a chat operator produces by uploading files and then typing the
request, so the model meets the same shape.

Text only. A specimen that is not UTF-8 text is an error.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import __version__
from .registry import Registry
from .request import Request
from .resolve import LoadPlan
from .snapshot import Snapshot

RULE = "=" * 88
SPECIMEN_META_KEYS = ("title", "author", "date", "edition", "kind", "unit", "provenance", "copyright", "found by")
_META_LINE = re.compile(r"^(title|author|date|edition|kind|unit|provenance|copyright|found by):\s*(.*)$", re.I)


class CompileError(ValueError):
    pass


def snapshot_label(source: Path) -> str:
    """The snapshot path as the build manifest records it, without an absolute path.

    An absolute path carries the operator's account name and directory layout into a file
    the suite says to commit, and into a repository that may be public. Record the path
    relative to the working directory when the snapshot sits inside it, and the final
    component alone when it does not. Nothing above the working directory is recorded.

    This also makes the field reproducible across machines, which an absolute path is not.
    """
    try:
        return str(source.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return source.name


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fence(text: str, language: str = "text") -> str:
    """A fence longer than any backtick run in the payload."""
    runs = [len(x) for x in re.findall(r"`+", text)]
    ticks = "`" * max(3, (max(runs) + 1) if runs else 3)
    return f"{ticks}{language}\n{text.rstrip()}\n{ticks}\n"


def section(title: str, body: str) -> str:
    return f"\n{RULE}\n{title}\n{RULE}\n\n{body.rstrip()}\n"


# ---- specimens ----------------------------------------------------------------

@dataclass
class Specimen:
    path: str
    text: str
    sha256: str
    meta: Dict[str, str] = field(default_factory=dict)
    role: str = "specimen"          # specimen | account | corpus

    def units(self, unit: str) -> int:
        body = self.text.strip("\n")
        if unit in ("paragraph", "fragment", "speech"):
            return len([p for p in re.split(r"\n\s*\n", body) if p.strip()])
        if unit == "sentence":
            return len([s for s in re.split(r"(?<=[.!?])\s+", body) if s.strip()])
        return len([l for l in body.split("\n") if l.strip()])


def read_text_file(path: Path, label: str) -> str:
    """Decode one input file, with its line endings normalized to a bare newline.

    A file saved by a Windows editor ends its lines in CRLF. Carried through, the carriage
    returns reach the saved specimen and the prompt, the same poem hashes differently
    depending on which editor saved it, and a run refuses its own specimen as different text.
    """
    if str(path) == "-":
        data = sys.stdin.buffer.read()
    else:
        if not path.is_file():
            raise CompileError(f"{label} not found: {path}")
        data = path.read_bytes()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CompileError(f"{label} {path} is not UTF-8 text. The compiler takes text specimens only.") from exc
    return text.replace("\r\n", "\n").replace("\r", "\n")


def split_meta(text: str) -> Tuple[Dict[str, str], str]:
    """Optional header block: `Key: value` lines, then a blank line, then the text.
    Keys are the specimen card fields. Anything else at the top is text."""
    lines = text.split("\n")
    meta: Dict[str, str] = {}
    i = 0
    while i < len(lines):
        m = _META_LINE.match(lines[i].strip())
        if not m:
            break
        meta[m.group(1).lower()] = m.group(2).strip()
        i += 1
    if meta and i < len(lines) and lines[i].strip() == "":
        return meta, "\n".join(lines[i + 1:])
    return {}, text


def load_specimen(path: Path, role: str, overrides: Dict[str, str]) -> Specimen:
    raw = read_text_file(path, role)
    meta, body = split_meta(raw)
    for k, v in overrides.items():
        if v:
            meta[k] = v
    return Specimen(path=str(path), text=body, sha256=sha256(raw.encode("utf-8")), meta=meta, role=role)


WITHHELD = "withheld by the operator"


def _blind_copyright(value: str) -> str:
    """The copyright status with nobody named in it.

    A pasted notice carries the poet's name. `the user's` says who wrote the poem, and the
    user's own poem is in copyright too, so it reads as that, under the stricter ceiling.
    """
    from .checks import copyright_status                 # deferred: checks imports this module

    status = copyright_status(value)
    return "in copyright" if status == "the user's" else status or "unknown"


def blind_leaks(sp: Specimen, req: Request) -> List[str]:
    """Places where a blind prompt still says what its card withholds.

    The card is masked and the poem is not touched, so a byline above the text, or a name
    typed into --ask, goes through to the model.
    """
    if not req.blind:
        return []
    hidden: List[Tuple[str, str, List[str]]] = []
    author = sp.meta.get("author", "").strip()
    if author and author.lower() not in ("the user", "anonymous", "unknown") \
            and not author.lower().startswith("withheld"):
        pats = [rf"(?i)(?<!\w){re.escape(author)}(?!\w)"]
        surname = author.split()[-1].strip(".,")
        if len(surname) > 2:
            pats.append(rf"(?<!\w)(?:{re.escape(surname)}|{re.escape(surname.upper())})(?!\w)")
        hidden.append(("author", author, pats))
    for key, on in (("edition", True), ("title", req.blind == "all")):
        value = sp.meta.get(key, "").strip()
        if on and len(value) > 2 and not value.lower().startswith("withheld"):
            hidden.append((key, value, [rf"(?i)(?<!\w){re.escape(value)}(?!\w)"]))
    out = []
    lines = [l for l in sp.text.split("\n") if l.strip()]
    for key, value, pats in hidden:
        hit = next((n for n, l in enumerate(lines, 1) if any(re.search(p, l) for p in pats)), None)
        if hit:
            out.append(f"--blind: the {key} ({value}) may still show, at line {hit} of the text: "
                       f"{lines[hit - 1].strip()[:60]!r}")
        if req.ask and any(re.search(p, req.ask) for p in pats):
            out.append(f"--blind: the {key} ({value}) is named in --ask")
    return out


def blind_leaks_in_files(sp: Specimen, req: Request, plan: LoadPlan, snap: Snapshot) -> List[str]:
    """Framework files in this prompt that name the author or the title being withheld.

    The catalog and the source corpora quote named poems, so a poem they hold can be looked
    up from inside the prompt.
    """
    if not req.blind:
        return []
    out = []
    for key in ("author", "title"):
        value = sp.meta.get(key, "").strip()
        if len(value.split()) < 2 or value.lower() == "the user" or value.lower().startswith("withheld"):
            continue                    # one common word would match anywhere
        pat = re.compile(rf"(?<!\w){re.escape(value)}(?!\w)", re.I)
        hits = [f.stem for f in plan.files if pat.search(snap.require(f.stem).read_text())]
        if hits:
            out.append(f"--blind: the framework files in this prompt name the {key} ({value}): {', '.join(hits)}")
    return out


def specimen_card(sp: Specimen, req: Request, index: int, total: int, prefix: str = "") -> str:
    m = sp.meta
    title = m.get("title") or Path(sp.path).stem
    if req.blind:                       # the file's name can be the poet's, so it is no fallback
        title = "withheld" if req.blind == "all" else m.get("title") or "not given"
    kind = m.get("kind", req.kind)
    unit = m.get("unit", req.unit or "line")
    rows: List[Tuple[str, str]] = []
    if req.task == "workshop":
        # Defaults follow the workshop card: a poem with no author named is the user's
        # own draft; found text with no author named is a third party's, status unknown.
        if kind == "poem":
            author = m.get("author", "the user")
            provenance = m.get("provenance", "the user's own draft" if author == "the user" else "unknown")
        else:
            author = m.get("author", "unknown")
            provenance = m.get("provenance", "found")
        copyright_ = m.get("copyright", "the user's" if provenance == "the user's own draft" else "unknown")
        found_by = m.get("found by", "the user")
        if req.blind:
            author, provenance = WITHHELD, f"{WITHHELD}; do not ask"
            copyright_ = _blind_copyright(copyright_)
            found_by = WITHHELD if m.get("found by") else found_by
        rows += [("Author", author), ("Provenance", provenance), ("Copyright", copyright_),
                 ("Kind", kind), ("Unit", unit)]
        if kind != "poem":
            rows.append(("Found by", found_by))
        rows.append(("Length", f"{sp.units(unit)} {unit}s"))
    else:
        rows += [("Title", title)]
        if m.get("author") or req.blind:
            rows.append(("Author", WITHHELD if req.blind else m["author"]))
        if m.get("date"):
            rows.append(("Date", WITHHELD if req.blind else m["date"]))
        if m.get("edition"):
            rows.append(("Edition or source", WITHHELD if req.blind else m["edition"]))
        if m.get("copyright"):
            rows.append(("Source status", _blind_copyright(m["copyright"]) if req.blind else m["copyright"]))
        rows += [("Kind", kind), ("Unit", unit), ("Length", f"{sp.units(unit)} {unit}s")]
    width = max(len(k) for k, _ in rows) + 1
    card = "\n".join(f"{(k + ':').ljust(width)} {v}" for k, v in rows)
    label = "SPECIMEN" if total == 1 else f"SPECIMEN {index} OF {total}"
    return section(f"{prefix}{label}: {title} (sha256 {sp.sha256[:16]})",
                   fence(card, "text") + "\n" + fence(sp.text, "text"))


# ---- prompt -------------------------------------------------------------------

def _load_table(plan: LoadPlan) -> str:
    lines = [f"{'step':4s} {'file':50s} {'version':8s} {'sha256':16s}"]
    for f in plan.files:
        step = "-" if f.load_step is None else str(f.load_step)
        lines.append(f"{step:4s} {f.name:50s} {f.version or '?':8s} {f.sha256[:16]}")
    return "\n".join(lines)


def header(plan: LoadPlan, reg: Registry, specimens: List[Specimen]) -> str:
    task = reg.tasks[plan.request.task]
    out = "# DIAGNOSTIC READER: COMPILED PROMPT\n\n"
    out += f"Generator: dr {__version__}\nTask: {task.label}\n"
    if plan.request.voices:
        out += f"Voices: {', '.join(plan.request.voices)}\n"
    out += f"Full Monty State: {plan.full_monty_state}"
    out += f" ({', '.join(plan.plugins)})\n" if plan.plugins else "\n"
    out += (
        "\nThe compiler performed the load step. The framework files below are the complete "
        "file set for this request, in the boot's load order; treat each as loaded from the "
        "point it appears. Resolve every cross-reference against this set, not against memory "
        "of other releases. Where a procedure needs a file that is not in the set, say so and "
        "switch that procedure off rather than rebuild the file's contents. The specimen and "
        "the operator request follow the framework files.\n"
    )
    out += section("LOAD SET", fence(_load_table(plan), "text"))
    if plan.withheld:
        out += section("WITHHELD FILES",
                       "These files are intentionally absent from this run. Procedures that depend on "
                       "them switch off; record the gap and do not reconstruct them:\n"
                       + "\n".join(f"- `{s}`" for s in plan.withheld))
    if plan.excluded:
        out += section("EXCLUDED FILES", "Removed by the operator:\n" + "\n".join(f"- `{s}`" for s in plan.excluded))
    return out


def framework_sections(plan: LoadPlan, snap: Snapshot) -> List[Tuple[str, str]]:
    """(stem, section text) per planned file."""
    out = []
    for f in plan.files:
        text = snap.require(f.stem).read_text()
        title = f"FRAMEWORK FILE {f.load_step if f.load_step is not None else '-'}: {f.name}"
        if f.designation:
            title += f" ({f.designation})"
        out.append((f.stem, section(title, fence(text, "markdown"))))
    return out


def tail(plan: LoadPlan, req: Request, specimens: List[Specimen]) -> str:
    out = ""
    main = [s for s in specimens if s.role == "specimen"]
    for i, sp in enumerate(main, 1):
        out += specimen_card(sp, req, i, len(main))
    for sp in (s for s in specimens if s.role == "account"):
        out += section(f"ACCOUNT: the poet's account of the specimen, held at P2 (sha256 {sp.sha256[:16]})",
                       fence(sp.text, "text"))
    corpus = [s for s in specimens if s.role == "corpus"]
    for i, sp in enumerate(corpus, 1):
        title = sp.meta.get("title") or Path(sp.path).name
        out += section(f"SUPPLIED CORPUS {i} OF {len(corpus)}: {title} (sha256 {sp.sha256[:16]})",
                       fence(sp.text, "text"))
    out += section("LOAD SET, REPEATED",
                   "The complete file set for this prompt, as at the top. A file the apparatus names that is "
                   "not in this table is absent from this run.\n\n" + fence(_load_table(plan), "text")
                   + ("\nWithheld from this run: " + ", ".join(f"`{w}`" for w in plan.withheld) + "\n"
                      if plan.withheld else ""))
    out += section("OPERATOR REQUEST", plan.request_line)
    return out


# ---- assembly and output ------------------------------------------------------

@dataclass
class Build:
    parts: List[Tuple[str, str]]        # (file name, content)
    manifest: dict


def build(plan: LoadPlan, reg: Registry, snap: Snapshot, specimens: List[Specimen],
          part_size: Optional[int] = None) -> Build:
    if not plan.ok:
        raise CompileError("plan has errors; run with --explain to see them")
    if plan.request.task not in ("scan",) and not any(s.role == "specimen" for s in specimens):
        raise CompileError("no specimen: pass --specimen FILE (text only; '-' reads stdin)")
    if plan.request.task == "scan" and plan.request.scan_source == "supplied" \
            and not any(s.role == "corpus" for s in specimens):
        raise CompileError("scan supplied needs --corpus FILE")

    head = header(plan, reg, specimens)
    files = framework_sections(plan, snap)
    end = tail(plan, plan.request, specimens)

    blocks: List[Tuple[str, str]] = [("header", head)] + files + [("tail", end)]
    if part_size is None:
        parts = [("prompt.md", "".join(b for _, b in blocks))]
    else:
        parts = _split(blocks, part_size)

    manifest = {
        "generator": "dr",
        "generator_version": __version__,
        "request": _request_dict(plan.request),
        "request_line": plan.request_line,
        "task": reg.tasks[plan.request.task].label,
        "snapshot": snapshot_label(snap.source),
        "snapshot_sha256": sha256(snap.source.read_bytes()) if snap.is_zip else None,
        "files": [{"step": f.load_step, "stem": f.stem, "name": f.name, "version": f.version,
                   "size": f.size, "sha256": f.sha256, "reasons": f.reasons} for f in plan.files],
        "withheld": plan.withheld,
        "excluded": plan.excluded,
        "full_monty_state": plan.full_monty_state,
        "plugins": plan.plugins,
        "specimens": [{"role": s.role, "path": s.path, "sha256": s.sha256, "meta": s.meta} for s in specimens],
        "framework_bytes": plan.total_bytes,
        "prompt_chars": sum(len(c) for _, c in parts),
        "token_estimate": int(sum(len(c) for _, c in parts) / plan.chars_per_token),
        "chars_per_token": plan.chars_per_token,
        "max_tokens": plan.max_tokens,
        "parts": [{"name": n, "chars": len(c), "sha256": sha256(c.encode("utf-8"))} for n, c in parts],
        "warnings": plan.warnings,
    }
    return Build(parts=parts, manifest=manifest)


def _split(blocks: List[Tuple[str, str]], part_size: int) -> List[Tuple[str, str]]:
    groups: List[List[str]] = [[]]
    sizes = [0]
    for _, text in blocks:
        if sizes[-1] and sizes[-1] + len(text) > part_size:
            groups.append([])
            sizes.append(0)
        groups[-1].append(text)
        sizes[-1] += len(text)
    n = len(groups)
    parts = []
    for i, g in enumerate(groups, 1):
        note = (f"<!-- dr: part {i} of {n}. Paste every part into one context, in order, before "
                f"the model answers. -->\n\n")
        parts.append((f"prompt-part{i}of{n}.md", note + "".join(g)))
    return parts


def _request_dict(req: Request) -> dict:
    from dataclasses import asdict
    d = asdict(req)
    for k in ("specimens", "corpus"):
        if k in d:
            d[k] = [str(p) for p in d[k]]
    if d.get("account_path") is not None:
        d["account_path"] = str(d["account_path"])
    return d


def write(build_: Build, out_dir: Path) -> List[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, content in build_.parts:
        p = out_dir / name
        p.write_text(content, encoding="utf-8", newline="\n")
        written.append(p)
    mp = out_dir / "build-manifest.json"
    mp.write_text(json.dumps(build_.manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                  encoding="utf-8")
    written.append(mp)
    return written
