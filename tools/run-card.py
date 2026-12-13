#!/usr/bin/env python3
"""Start a run card for a run directory, filled from the build manifests on disk.

`build-manifest.json` records the condition: the request as parsed, every file with its
sha256, the specimen's sha256, the token estimate, the prompt's sha256. It deliberately
records no timestamp, so that identical inputs produce an identical manifest.

That leaves out everything about the run as opposed to the condition: the command, the date,
the repository state, which model executed the prompt, and what that model was told beyond
the prompt. Suite section 5 asks for those. This writes them into a RUN-CARD.md beside the
manifests, filling what it can read and leaving the rest as marked blanks for the operator.

    python tools/run-card.py runs/2026-11-28-my-run
    python tools/run-card.py runs/2026-11-28-my-run --force

A run directory holds one subdirectory per task, each with a build-manifest.json. Blanks are
written as TODO lines; a card with TODO left in it is an incomplete record, not a finished
one.

Each task carries two commands. The replay command is reconstructed from the manifest and
compiles the same prompt from the specimens on disk. The typed command is the one the
operator ran, which may have read a source file, split it, and written the cards; `dr`
records it at compile time in command.txt beside the manifest, and this reads it from
there. A run compiled before that existed leaves the block to be filled by hand, and
regenerating with --force carries a hand-filled block forward and keeps the whole
previous card at RUN-CARD.prev.md.

Standard library only, Python 3.9 or later, same as the dr package.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import date
from pathlib import Path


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

    if r.get("voices"):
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
        parts += ["--rewrite-under", c]
    if r.get("dial_trial"):
        parts += ["--dial-trial", r["dial_trial"]]
    if r.get("contrast_at"):
        parts += ["--contrast-at", r["contrast_at"]]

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
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--force", action="store_true", help="overwrite an existing card")
    a = ap.parse_args(argv)

    if not a.run_dir.is_dir():
        print(f"ERROR: no such directory: {a.run_dir}", file=sys.stderr); return 2
    card = a.run_dir / "RUN-CARD.md"
    if card.exists() and not a.force:
        print(f"ERROR: {card} exists; pass --force to overwrite", file=sys.stderr); return 2
    carried = typed_commands(card) if card.exists() else {}
    recorded = recorded_commands(a.run_dir)
    found = manifests(a.run_dir)
    if not found:
        print(f"ERROR: no */build-manifest.json under {a.run_dir}", file=sys.stderr); return 2

    L = [f"# Run card: {a.run_dir.name}", "",
         "Filled from the build manifests. Lines marked TODO are the operator's; a card",
         "with TODO left in it is an incomplete record.", "", "## Environment", "",
         "| | |", "|---|---|",
         f"| Run ID | `{a.run_dir.name}` |",
         f"| Date | {date.today().isoformat()} |",
         f"| Repository | commit `{git('rev-parse', '--short', 'HEAD')}` |",
         f"| Working tree | {'clean' if not git('status','--porcelain',default='') else 'DIRTY at compile time'} |",
         f"| Compiler | dr {found[0][1].get('generator_version','?')} |", ""]

    for task, m in found:
        snap = m.get("snapshot", "?")
        L += [f"## {task}", "", "As typed:", "",
              "```", recorded.get(task) or carried.get(task) or TYPED_PLACEHOLDER, "```", "",
              "Replay, reconstructed from the manifest. It reads the specimens already in",
              "the run, so the card flags and --split-on are absent by design:", "",
              "```", command_for(task, m, f"{a.run_dir.as_posix()}/{task}"), "```", "",
              "| | |", "|---|---|",
              f"| Request line | `{m.get('request_line','?')}` |",
              f"| Framework | `{snap}` |",
              f"| Files | {len(m.get('files', []))} |",
              f"| Characters | {m.get('prompt_chars', 0):,} |",
              f"| Token estimate | {m.get('token_estimate', 0):,} |",
              f"| Prompt sha256 | `{prompt_sha(m)}` |", ""]
        if m.get("withheld"):
            L += [f"Withheld: {', '.join('`'+w+'`' for w in m['withheld'])}", ""]
        L += ["Load set:", ""]
        for f in m.get("files", []):
            L.append(f"- `{f['name']}` {f.get('version','')} `{f.get('sha256','')[:16]}`")
        L += ["", "TODO which model executed this prompt, and how it was delivered.",
              "TODO what the model was told beyond the prompt. This is part of the condition",
              "     and is recorded nowhere else.", "",
              "TODO what fired, what stood down, and what the output reports as switched off.", ""]

    for task, m in found:
        for sp in m.get("specimens", []):
            L += ["## Specimen", "", "| | |", "|---|---|",
                  f"| Path | `{sp.get('path','?')}` |",
                  f"| sha256 | `{sp.get('sha256','')[:16]}` |"]
            for k, v in (sp.get("card") or {}).items():
                L.append(f"| {k} | {v} |")
            L += ["", "TODO anything about the specimen the card cannot carry: how it was",
                  "     supplied, what was normalized, and whether the copyright status",
                  "     constrains the output.", ""]
            break
        break

    L += ["## Checks run by the operator after the fact", "",
          "TODO what was verified by hand rather than taken from the executor's report.", "",
          "## Limitations", "",
          "TODO fidelity limits, absent files, anything the run could not establish.", ""]

    # The stub dr writes is machine-made and holds nothing an operator put there, so
    # backing it up would only leave litter in every new run.
    stub = card.exists() and "Started by `dr --run`" in card.read_text(encoding="utf-8")
    if card.exists() and not stub:
        prev = card.with_suffix(".prev.md")
        prev.write_text(card.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
        print(f"previous card kept at {prev}")
    card.write_text("\n".join(L), encoding="utf-8", newline="\n")
    todos = sum(1 for line in L if line.lstrip().startswith("TODO"))
    if recorded:
        print(f"read the typed command from command.txt for: {', '.join(sorted(recorded))}")
    hand = sorted(k for k in carried if k not in recorded)
    if hand:
        print(f"carried forward a hand-written command for: {', '.join(hand)}")
    print(f"wrote {card} from {len(found)} manifest(s); {todos} TODO lines for you to fill")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
