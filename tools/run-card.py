#!/usr/bin/env python3
"""Start a run card for a run directory, filled from the build manifests on disk.

`build-manifest.json` records the condition: the request as parsed, every file with its
sha256, the specimen's sha256, the token estimate, the prompt's sha256. It deliberately
records no timestamp, so that identical inputs produce an identical manifest.

That leaves out everything about the run as opposed to the condition: the command, the date,
the repository state, which model executed the prompt, and what that model was told beyond
the prompt. Suite section 5 asks for those. This writes them into a RUN-CARD.md beside the
manifests, filling what it can read and leaving the rest as marked blanks for the operator.

    python tools/run-card.py my-run

The run is named the way `dr --run` names it: by short name, dated folder name, or path.
Run it again after each compile: it adds a section for each one the card doesn't have and
keeps the operator's notes.

A run directory holds one subdirectory per task, each with a build-manifest.json. Blanks are
written as TODO lines; a card with TODO left in it is an incomplete record, not a finished
one.

Each task carries two commands. The replay command is reconstructed from the manifest and
compiles the same prompt from the specimens on disk. The typed command is the one the
operator ran, which may have read a source file, split it, and written the cards; `dr`
records it at compile time in command.txt beside the manifest, and this reads it from
there. A run compiled before that existed leaves the block to be filled by hand, and
regenerating carries a hand-filled block forward.

Regenerating also keeps the operator's notes, in whatever form they were written: text in
place of a TODO line, beside one, between the tables, or under a heading the script does
not write. Only a block of TODO lines nobody touched is replaced. The whole previous card
is kept at RUN-CARD.prev.md as well.

Standard library only, Python 3.9 or later, same as the dr package.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dr.rundir import RunDirError, existing_run  # noqa: E402


def git(*args, default="unknown"):
    try:
        out = subprocess.run(("git",) + args, capture_output=True, text=True, timeout=10)
        return out.stdout.strip() or default
    except Exception:
        return default


def manifests(run_dir: Path):
    found = []
    for mp in sorted(run_dir.glob("*/build-manifest.json")):
        try:
            found.append((mp.parent.name, json.loads(mp.read_text(encoding="utf-8"))))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"WARN  {mp}: {exc}", file=sys.stderr)
    return found


def prompt_sha(m: dict) -> str:
    if m.get("parts"):
        return m["parts"][0].get("sha256", "")[:16]
    ps = m.get("prompt_sha256") or {}
    return next(iter(ps.values()), "")[:16]


INTRO = ["Filled from the build manifests. Each TODO line asks you something. Write over it in your",
         "own words, in any format; `none` is an answer. Rebuilding the card keeps what you wrote.",
         "`dr runs` counts the lines that still start with TODO."]
CHECKS, LIMITS = "Checks run by the operator after the fact", "Limitations"

# What each part of the card asks. The first entry is what a new card gets; the rest are
# wordings earlier versions wrote, listed so an untouched block on an old card is known
# for the script's own.
QUESTIONS = {
    "compile": [
        ["TODO Model: which model ran it, and how it got the prompt.",
         'TODO Told: anything you said to the model besides the prompt, or "nothing".',
         "TODO Fired: what fired, what stood down, what was switched off. After `--all`, the reply ends with it."],
        ["TODO which model executed this prompt, and how it was delivered.",
         "TODO what the model was told beyond the prompt. This is part of the condition",
         "and is recorded nowhere else.",
         "TODO what fired, what stood down, and what the output reports as switched off."]],
    "Specimen": [
        ["TODO Source: where the text came from, and anything you changed or confirmed in it."],
        ["TODO anything about the specimen the card cannot carry: how it was",
         "supplied, what was normalized, and whether the copyright status",
         "constrains the output."]],
    CHECKS: [
        ["TODO Checks: what you checked yourself, such as the `dr verify` figures or a line number."],
        ["TODO what was verified by hand rather than taken from the executor's report."]],
    LIMITS: [
        ["TODO Limits: anything the run couldn't settle."],
        ["TODO fidelity limits, absent files, anything the run could not establish."]],
    "Environment": [[]],
}

# Every other line of prose the script or the `dr --run` stub writes. Anything outside a
# table, a load set or a code block that is not here was written by the operator.
OWN_PROSE = set(INTRO) | {
    "Filled from the build manifests. Lines marked TODO are the operator's; a card",
    "with TODO left in it is an incomplete record.",
    "Filled from the build manifests. Lines marked TODO are the operator's; a card with",
    "TODO left in it is an incomplete record.",
    "As typed:", "Load set:",
    "Replay, reconstructed from the manifest. It reads the specimens already in",
    "the run, so the card flags and --split-on are absent by design:",
    "Started by `dr --run`. Fill it from the manifests once the compiles are done:",
    "That reconstructs the conditions, and picks up the command you typed from the",
    "command.txt each compile leaves beside its manifest. What it cannot reconstruct,",
    "and what matters most when a prompt is handed to an agent rather than pasted into",
    "a chat, is which model ran it and what it was told beyond the prompt. Suite",
    "section 5 asks for both and nothing else records them.",
}


def split_sections(text: str) -> list:
    """(heading, lines) for each `## ` section; the lines above the first have heading ""."""
    out, fenced = [("", [])], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        if line.startswith("## ") and not fenced:
            out.append((line[3:].strip(), []))
        else:
            out[-1][1].append(line)
    return out


def trimmed(lines: list) -> list:
    lines = list(lines)
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def row_label(line: str) -> str:
    return line.strip().strip("|").split("|")[0].strip()


def answer_start(lines: list) -> int:
    """Where the operator's part of a section begins: after the load set, or the table."""
    i = 0
    if "Load set:" in lines:
        i = lines.index("Load set:") + 1
        mark = "- `"
    elif "|---|---|" in lines:
        i = lines.index("|---|---|") + 1
        mark = "|"
    else:
        return 0
    while i < len(lines) and not lines[i].strip():
        i += 1
    while i < len(lines) and lines[i].startswith(mark):
        i += 1
    return i


def request_cell(text: str) -> str:
    """The request as one table cell. A line break inside a cell ends the table."""
    spans = []
    for line in text.splitlines():
        if line.strip():
            line = line.strip().replace("|", "\\|")
            spans.append(f"`` {line} ``" if "`" in line else f"`{line}`")
    return "<br>".join(spans) or "`?`"


def without_split_request(lines: list) -> list:
    """Drop the lines an earlier version spilled out of a Request line row.

    It wrote a request of several lines as it stood, so the rest of the row followed on
    lines of its own. Those are the script's, and read as notes they would be kept and
    written again at every rebuild.
    """
    out, i = [], 0
    while i < len(lines):
        out.append(lines[i])
        if lines[i].startswith("| Request line | `") and not lines[i].rstrip().endswith("|"):
            end = i + 1
            while end < len(lines) and lines[end].strip() and not lines[end].startswith("|"):
                if lines[end].endswith("` |"):
                    i = end
                    break
                end += 1
        i += 1
    return out


def strays(lines: list, labels: set) -> list:
    """Operator text in the part of a section the script writes, in order."""
    out, fenced = [], False
    for line in without_split_request(lines):
        s = line.strip()
        if s.startswith("```"):
            fenced = not fenced
        elif fenced or not s or s in OWN_PROSE or s.startswith(("- `", "Withheld: ", "# Run card:")):
            continue
        elif s.startswith("|") and row_label(s) in labels | {"", "---"}:
            continue
        else:
            out.append(line)
    return out


def with_notes(kind: str, written: list, old) -> tuple:
    """A section's lines with the operator's text kept, and whether there was any.

    `written` is what the script puts in the section and `old` the same section of the
    previous card, or None. A block of questions is replaced only when it is one the
    script wrote, whole. One line answered, moved, added to or deleted makes it the
    operator's, and it goes across as it stands.
    """
    questions = QUESTIONS[kind][0]
    if old is None:
        return written + questions + [""] * bool(questions), False
    at = answer_start(old)
    loose = strays(old[:at], {row_label(x) for x in written if x.startswith("|")})
    block = trimmed(old[at:])
    plain = [x.strip() for x in block if x.strip()]
    untouched = plain in QUESTIONS[kind]
    out = list(written)
    if loose:
        out += loose + [""]
    keep = questions if untouched else block
    if keep:
        out += keep + [""]
    return out, bool(loose) or not untouched


TYPED_PLACEHOLDER = "TODO paste the command you ran, before the shell forgets it"


def recorded_commands(run_dir: Path) -> dict:
    """The command each compile recorded for itself, keyed by task.

    `dr` writes command.txt beside every build-manifest.json, so for any run compiled
    since that landed there is nothing to paste. An older run has no such file, and its
    typed command is whatever the operator put on the card by hand.
    """
    found = {}
    for cp in sorted(run_dir.glob("*/command.txt")):
        try:
            line = cp.read_text(encoding="utf-8").strip()
        except OSError:
            continue
        if line:
            found[cp.parent.name] = line
    return found


def typed_commands(card: Path) -> dict:
    """Pull the operator's own commands out of a card that is about to be overwritten.

    The reconstructed command replays a compile from the specimens on disk. It is not
    what anyone typed: the card flags are gone because they were written into those
    specimens, and --split-on is gone because the specimens are what it cut. Both
    statements are true and neither is the other, so the card holds both and this
    carries the typed one across a regenerate.
    """
    try:
        text = card.read_text(encoding="utf-8")
    except OSError:
        return {}
    found, task, want, fence = {}, None, False, None
    for line in text.splitlines():
        if line.startswith("## "):
            task, want, fence = line[3:].strip(), False, None
        elif line.strip() == "As typed:":
            want = True
        elif want and line.strip() == "```":
            if fence is None:
                fence = []
            else:
                body = "\n".join(fence).strip()
                if task and body and not body.startswith("TODO"):
                    found[task] = body
                want, fence = False, None
        elif fence is not None:
            fence.append(line)
    return found


def quoted(value: str) -> str:
    """Double quotes, which PowerShell and a POSIX shell both take around spaces."""
    return f'"{value}"'


def command_for(task: str, m: dict, out: str = "") -> str:
    """Reconstruct the command from the parsed request.

    The manifest records the request as the resolver saw it, not the words typed, so this
    is rebuilt rather than remembered. It aims at a command that compiles the same prompt:
    re-running it against the specimens already in the run should reproduce the recorded
    sha256, and the run card says to check that rather than trust it.

    Two things are deliberately absent. Card flags are gone because they were written into
    the specimens, which the command reads. --split-on is gone because the pieces it made
    are those specimens. Both would be wrong to repeat and neither changes the prompt.
    """
    r = m.get("request", {})
    task = r.get("task", task)

    # The task names in a manifest are modes of `read`, except where they are their own verb.
    # Keys are the task names framework-registry.json uses, not the flag spellings.
    READ_MODES = {"quick-read": "--quick", "sidecar": "--sidecar", "triangulate": "--triangulate",
                  "datum": "--datum", "poetics-scan": "--poetics-scan-only"}
    if task in READ_MODES:
        parts = ["python -m dr", "read", READ_MODES[task]]
    elif task in ("workshop", "scan", "extract"):
        parts = ["python -m dr", task]
    else:
        parts = ["python -m dr", "read"]

    if task == "scan":
        if r.get("scan_source"):
            parts.append(r["scan_source"])
        if r.get("scan_category"):
            parts += ["--category", r["scan_category"]]
        if r.get("scan_devices"):
            parts += ["--devices"] + list(r["scan_devices"])
        if r.get("scan_or"):
            parts.append("--or")

    if r.get("all_voices"):
        parts += ["--voices", "all"]
    elif r.get("voices"):
        parts += ["--voices"] + list(r["voices"])
    if r.get("verdict"):
        parts += ["--verdict", r["verdict"]]
    for v in r.get("counter_voices") or []:
        parts += ["--counter-voice", v]
    if r.get("vise"):
        parts.append("--vise")
    if r.get("spine"):
        parts += ["--spine", r["spine"]]
    if r.get("hermetic"):
        parts.append("--hermetic")
    if r.get("battery"):
        parts.append("--battery")
    if r.get("ars_poetica"):
        parts.append("--ars-poetica")
    if r.get("feedback_bridge"):
        parts.append("--feedback-bridge")
    if r.get("rewrites") is True:
        parts.append("--rewrites")
    elif r.get("rewrites") is False:
        parts.append("--no-rewrites")
    for c in r.get("rewrite_under") or []:
        parts += ["--rewrite-under", quoted(c)]
    if r.get("dial_trial") is not None:         # "" is a dial trial that names no dial
        parts += ["--dial-trial"] + ([quoted(r["dial_trial"])] if r["dial_trial"] else [])
    for c in r.get("rewrite_at") or []:
        parts += ["--rewrite-at", quoted(c)]
    if r.get("no_dial_trials"):
        parts.append("--no-dial-trials")
    if r.get("rewrite_whole"):
        parts.append("--rewrite-whole")
    if r.get("contrast_at"):
        parts += ["--contrast-at", quoted(r["contrast_at"])]
    if r.get("blind"):
        parts += ["--blind"] + (["all"] if r["blind"] == "all" else [])

    for sp in m.get("specimens", []):
        if sp.get("role") == "specimen" or "role" not in sp:
            parts += ["--specimen", sp.get("path", "?").replace("\\", "/")]
    for sp in m.get("specimens", []):
        if sp.get("role") == "account":
            parts += ["--account", sp.get("path", "?").replace("\\", "/")]
        elif sp.get("role") == "corpus":
            parts += ["--corpus", sp.get("path", "?").replace("\\", "/")]

    if r.get("kind") and r["kind"] != "poem":
        parts += ["--kind", f'"{r["kind"]}"']
    if r.get("unit"):
        parts += ["--unit", r["unit"]]
    if r.get("extensions"):
        parts += ["--extensions"] + list(r["extensions"])
    if r.get("plugins"):
        parts += ["--plugins"] + list(r["plugins"])
    if r.get("slot_registry"):
        parts.append("--slot-registry")
    for flag, key in (("--include", "include"), ("--exclude", "exclude"), ("--withhold", "withhold")):
        if r.get(key):
            parts += [flag] + list(r[key])
    if r.get("no_boot"):
        parts.append("--no-boot")
    if r.get("ask"):
        parts += ["--ask", quoted(r["ask"])]
    if m.get("max_tokens"):
        parts += ["--max-tokens", str(m["max_tokens"])]

    snap = m.get("snapshot", "")
    if snap and snap not in (".",):
        parts += ["--framework", snap]
    if out:
        parts += ["--out", out]
    return " ".join(parts)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run_dir", metavar="RUN", help="a run, by short name, dated folder name, or path")
    ap.add_argument("--runs-dir", type=Path, default=Path("runs"), help="where runs live (default runs)")
    ap.add_argument("--force", action="store_true",
                    help="no longer needed; an existing card is updated without it. Accepted so old "
                         "commands still run")
    a = ap.parse_args(argv)

    try:
        a.run_dir = existing_run(a.run_dir, a.runs_dir)
    except RunDirError as exc:
        print(f"ERROR: {exc}", file=sys.stderr); return 2
    card = a.run_dir / "RUN-CARD.md"
    carried = typed_commands(card) if card.exists() else {}
    old = {}
    for heading, lines in split_sections(card.read_text(encoding="utf-8-sig") if card.exists() else ""):
        old.setdefault(heading, []).extend(lines)
    recorded = recorded_commands(a.run_dir)
    found = manifests(a.run_dir)
    if not found:
        print(f"ERROR: no */build-manifest.json under {a.run_dir}", file=sys.stderr); return 2

    kept, added = [], []
    updating = "Environment" in old             # False for a new card and for the stub

    def add(heading: str, kind: str, written: list) -> None:
        if kind == "compile" and updating and heading not in old:
            added.append(heading)
        lines, hand = with_notes(kind, written, old.pop(heading, None))
        L.extend([f"## {heading}", ""] + lines)
        if hand:
            kept.append(heading)

    L = [f"# Run card: {a.run_dir.name}", ""] + INTRO + [""]
    above = strays(old.pop("", []), set())
    if above:
        L += above + [""]
        kept.append("the top of the card")
    commit = f"commit `{git('rev-parse', '--short', 'HEAD')}`"
    rows = [f"| Run ID | `{a.run_dir.name}` |",
            f"| Date | {date.today().isoformat()} |",
            f"| Repository | {commit} |",
            f"| Working tree | {'clean' if not git('status','--porcelain',default='') else 'DIRTY at compile time'} |",
            f"| Compiler | dr {found[0][1].get('generator_version','?')} |"]
    if updating:
        # The first card was written nearest the compile, so its date and commit are the
        # record of the run. Today's are only when the card was rebuilt.
        first = {row_label(x): x for x in old["Environment"] if x.startswith("|")}
        rows = [rows[0]] + [first.get(row_label(x), x) for x in rows[1:]]
        rows.append(f"| Card rebuilt | {date.today().isoformat()}, {commit} |")
    add("Environment", "Environment", ["| | |", "|---|---|"] + rows + [""])

    for task, m in found:
        snap = m.get("snapshot", "?")
        S = ["As typed:", "",
              "```", recorded.get(task) or carried.get(task) or TYPED_PLACEHOLDER, "```", "",
              "Replay, reconstructed from the manifest. It reads the specimens already in",
              "the run, so the card flags and --split-on are absent by design:", "",
              "```", command_for(task, m, f"{a.run_dir.as_posix()}/{task}"), "```", "",
              "| | |", "|---|---|",
              f"| Request line | {request_cell(m.get('request_line','?'))} |",
              f"| Framework | `{snap}` |",
              f"| Files | {len(m.get('files', []))} |",
              f"| Characters | {m.get('prompt_chars', 0):,} |",
              f"| Token estimate | {m.get('token_estimate', 0):,} |",
              f"| Prompt sha256 | `{prompt_sha(m)}` |", ""]
        if m.get("withheld"):
            S += [f"Withheld: {', '.join('`'+w+'`' for w in m['withheld'])}", ""]
        S += ["Load set:", ""]
        for f in m.get("files", []):
            S.append(f"- `{f['name']}` {f.get('version','')} `{f.get('sha256','')[:16]}`")
        add(task, "compile", S + [""])

    for task, m in found:
        for sp in m.get("specimens", []):
            S = ["| | |", "|---|---|",
                  f"| Path | `{sp.get('path','?')}` |",
                  f"| sha256 | `{sp.get('sha256','')[:16]}` |"]
            for k, v in (sp.get("card") or {}).items():
                S.append(f"| {k} | {v} |")
            add("Specimen", "Specimen", S + [""])
            break
        break

    add(CHECKS, CHECKS, [])
    add(LIMITS, LIMITS, [])

    # A heading the script does not write is the operator's, except where it is a compile
    # whose directory is gone; that one goes too, unless there are notes under it.
    for heading, lines in old.items():
        if "Load set:" in lines:
            rows = {"Request line", "Framework", "Files", "Characters", "Token estimate", "Prompt sha256"}
            at = answer_start(lines)
            if not strays(lines[:at], rows) and \
                    [x.strip() for x in trimmed(lines[at:]) if x.strip()] in QUESTIONS["compile"]:
                continue
        L += [f"## {heading}", ""] + trimmed(lines) + [""]
        kept.append(heading)

    # The stub dr writes is machine-made and holds nothing an operator put there, so
    # backing it up would only leave litter in every new run.
    stub = card.exists() and "Started by `dr --run`" in card.read_text(encoding="utf-8")
    if card.exists() and not stub:
        prev = card.with_suffix(".prev.md")
        prev.write_text(card.read_text(encoding="utf-8-sig"), encoding="utf-8", newline="\n")
        print(f"previous card kept at {prev}")
    card.write_text("\n".join(L), encoding="utf-8", newline="\n")
    todos = sum(1 for line in L if line.lstrip().startswith("TODO"))
    if added:
        print(f"added a section for: {', '.join(added)}")
    if kept:
        print(f"kept what you wrote under: {', '.join(kept)}")
    if recorded:
        print(f"read the typed command from command.txt for: {', '.join(sorted(recorded))}")
    hand = sorted(k for k in carried if k not in recorded)
    if hand:
        print(f"carried forward a hand-written command for: {', '.join(hand)}")
    print(f"wrote {card} from {len(found)} manifest(s); {todos} TODO lines for you to fill")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
