"""Command line for the Diagnostic Reader compiler.

    python -m dr explain read --triangulate --voices ASSAY PLUMB --verdict PLUMB
    python -m dr lint
    python -m dr list devices --category A

read, workshop, scan, and extract compile a prompt into --out. Every one of
them takes --explain to print the plan instead.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path
from typing import List, Optional

from . import __version__
from .catalog import (categories, confinements, devices, dials, directives, filter_confinements,
                      find_device, regression_tests)
from .compile import CompileError, Specimen, blind_leaks, blind_leaks_in_files, build, load_specimen, write, read_text_file
from .lint import lint
from .regress import RegressionError, compile_cases
from .regress import write as write_regression
from .registry import Registry, RegistryError, load_registry
from .rundir import (CARD_KEYS, COMMAND_FILE, RunDirError, card_header, card_stub,
                     compiles_in, existing_run, record_command,
                     prepare, split_specimens, surveys)
from .request import ALL, Request, collision_warnings, normalize, render_request_line
from .resolve import DEFAULT_CHARS_PER_TOKEN, LoadPlan, ResolveError, resolve
from .snapshot import Snapshot, SnapshotError, load_snapshot

COMPILE_COMMANDS = ("read", "workshop", "scan", "extract")


# ---- argument grammar ---------------------------------------------------------

def _default_framework() -> Path:
    env = os.environ.get("DR_FRAMEWORK")
    if env:
        return Path(env)
    return Path(__file__).resolve().parent.parent


def add_global(p: argparse.ArgumentParser, top: bool = True) -> None:
    """Global flags. They are accepted before or after the subcommand; on a
    subparser the defaults are suppressed so they only apply when given."""
    kw = {} if top else {"default": argparse.SUPPRESS}
    p.add_argument("--framework", type=Path, **({"default": None} if top else kw),
                   help="framework snapshot: directory or ZIP (default: $DR_FRAMEWORK or the repo root)")
    p.add_argument("--registry", type=Path, **({"default": None} if top else kw),
                   help="alternate framework-registry.json")
    p.add_argument("--json", action="store_true", **kw, help="machine-readable output")


def add_shared_compile(p: argparse.ArgumentParser) -> None:
    g = p.add_argument_group("specimen")
    g.add_argument("--specimen", type=Path, action="append", default=[], metavar="FILE",
                   help="specimen text file; repeatable; '-' reads stdin. A header block of "
                        "'Key: value' lines (title, author, date, edition, kind, unit, provenance, "
                        "copyright) followed by a blank line is read as the card")
    g.add_argument("--title")
    g.add_argument("--author")
    g.add_argument("--date")
    g.add_argument("--edition")
    g.add_argument("--kind", default="poem", help="what the specimen presents itself as (default poem)")
    g.add_argument("--unit", default=None, help="what an address counts (default from kind)")
    g.add_argument("--provenance", help="the user's own draft / posted for critique at X / published in Y / public domain")
    g.add_argument("--copyright", help="source status: the user's / in copyright / public domain / "
                                          "unknown. A pasted notice reads as in copyright")
    g.add_argument("--found-by", help="for found text: the user / named third party / a named procedure")
    g.add_argument("--blind", nargs="?", const="card", default=None, choices=["all"], metavar="all",
                   help="withhold the author, provenance, date and edition from the prompt; "
                        "'--blind all' withholds the title too. The saved specimen keeps its real card")

    g = p.add_argument_group("modules")
    g.add_argument("--extensions", nargs="+", default=[], metavar="EXT",
                   help="features or stems: frye casanova monadology attridge-staten compartmentalization battery 7a 9 14 "
                        "...; or 'all' for every reading extension that fires on warrant")
    g.add_argument("--plugins", nargs="+", default=[], metavar="PLUGIN",
                   help="full monty plugins by handle or stem; private and opt-in (Full Monty State defaults to absent)")
    g.add_argument("--slot-registry", action="store_true", help="load 0b-voice-slot-registry")
    g.add_argument("--include", nargs="+", default=[], metavar="STEM", help="force a module in")
    g.add_argument("--exclude", nargs="+", default=[], metavar="STEM", help="force a module out (recorded)")
    g.add_argument("--withhold", nargs="+", default=[], metavar="STEM",
                   help="fault injection: remove a module and record it as withheld")
    g.add_argument("--no-boot", action="store_true", help="omit 0-poetics-boot-hollow")

    g = p.add_argument_group("budget and output")
    g.add_argument("--max-tokens", type=int, default=None, help="fail when the estimate exceeds this")
    g.add_argument("--chars-per-token", type=float, default=DEFAULT_CHARS_PER_TOKEN)
    g.add_argument("--part-size", type=int, default=None, metavar="CHARS",
                   help="split the prompt into parts under this many characters, at file boundaries")
    g.add_argument("--out", type=Path, default=None, help="output directory (default compiled-run, or the run's subdirectory with --run)")
    g.add_argument("--run", metavar="NAME",
                   help="a short name, a dated folder name, or its path. Uses the "
                        "run-directory convention: runs/<date>-<name>/ holding the "
                        "canonical specimen and one subdirectory per compile. Found by name, not "
                        "date, so later commands land in the same run and reuse its specimen")
    g.add_argument("--label", metavar="NAME",
                   help="with --run, name this compile's subdirectory <task>-<label>, for a "
                        "second compile of the same task under different options")
    g.add_argument("--runs-dir", type=Path, default=Path("runs"), help="where runs live (default runs)")
    g.add_argument("--force", action="store_true",
                   help="with --run, replace the canonical specimens or an existing compile")
    g.add_argument("--split-on", nargs="?", const="blank", metavar="SEP",
                   help="with --run, split one specimen file into several. Bare, or 'blank', "
                        "splits on a run of two or more blank lines; a single blank line is a "
                        "stanza break and never splits. Any other value is a separator line, "
                        "matched on the stripped line and consumed. A separator starting with "
                        "a dash needs the equals form, --split-on=---, or argparse reads it "
                        "as a flag")
    g.add_argument("--split-titles", action="store_true",
                   help="with --split-on, take each piece's first line as its title when a "
                        "blank line follows it. Opt-in, since a poem can open on a short line "
                        "that is not a title")

    p.add_argument("--ask", metavar="TEXT", help="free-text operator request appended to the request line")
    p.add_argument("--explain", action="store_true", help="print the load plan instead of compiling")


def add_read(p: argparse.ArgumentParser) -> None:
    p.add_argument("--all", action="store_true",
                   help="every voice and every reading extension, and the poem decides which fire: "
                        "--triangulate --voices all --extensions all. --voices or --extensions "
                        "beside it narrows that part. VISE and the plugins stay off")
    m = p.add_mutually_exclusive_group()
    m.add_argument("--quick", action="store_true", help="minimal runtime: 0a and 0c")
    m.add_argument("--sidecar", action="store_true", help="full diagnostic (default)")
    m.add_argument("--triangulate", action="store_true", help="sidecar with commentary from two or more voices")
    m.add_argument("--datum", action="store_true", help="record-against-account reading: 0a 0c 11 5")
    m.add_argument("--poetics-scan-only", action="store_true", help="the Poetics Scan alone, then stop")
    p.add_argument("--voices", nargs="+", default=[], metavar="VOICE",
                   help="ASSAY PLUMB TARE RETICLE DATUM, or 'all'")
    p.add_argument("--verdict", metavar="VOICE", help="voice that closes")
    p.add_argument("--counter-voice", action="append", default=[], metavar="VOICE",
                   help="add a voice in a zone another voice holds; repeatable")
    p.add_argument("--vise", action="store_true", help="VISE verdict (loads 4-gonzo-mode)")
    p.add_argument("--spine", metavar="VOICE", help="voice VISE rides (default: verdict voice, else first voice)")
    p.add_argument("--hermetic", action="store_true", help="Section H chamber reading")
    p.add_argument("--battery", action="store_true", help="Full battery report (loads 7a)")
    p.add_argument("--account", type=Path, default=None, metavar="FILE",
                   help="text file holding the poet's account, for DATUM")
    add_shared_compile(p)


def add_workshop(p: argparse.ArgumentParser) -> None:
    p.add_argument("--all", action="store_true",
                   help="both kinds of trial, with the model choosing: --rewrites --dial-trial")
    p.add_argument("--voices", nargs="+", default=[], metavar="VOICE",
                   help="extra voices beside TARE, or 'all'")
    r = p.add_mutually_exclusive_group()
    r.add_argument("--rewrites", action="store_true", help="confinement rewrites (two trials)")
    r.add_argument("--no-rewrites", action="store_true")
    p.add_argument("--rewrite-under", action="append", default=[], metavar="CONFINEMENT",
                   help="e.g. 'withheld case + flat predicate', 'axis: upward', 'handle: Snow Crust'")
    p.add_argument("--ars-poetica", action="store_true", help="+ ars poetica overlay")
    d = p.add_mutually_exclusive_group()
    d.add_argument("--dial-trial", nargs="?", const="", default=None, metavar="DIAL",
                   help="dial trial; name a dial or let the reasoning path choose (loads 13)")
    d.add_argument("--no-dial-trials", action="store_true")
    p.add_argument("--rewrite-at", action="append", default=[], metavar="DIAL:SETTING",
                   help="e.g. 'diction altitude:high' (loads 13)")
    p.add_argument("--rewrite-whole", action="store_true",
                   help="hold one trial through the whole poem, one section at a time; takes one "
                        "--rewrite-under, --rewrite-at or --dial-trial, or the model picks a confinement")
    p.add_argument("--contrast-at", metavar="DEVICE", help="Function Bay named contrast trial")
    p.add_argument("--feedback-bridge", action="store_true", help="section 13, what one peer can say in the thread")
    add_shared_compile(p)


def add_scan(p: argparse.ArgumentParser) -> None:
    p.add_argument("source", choices=["canon", "supplied"], help="canon from the model's knowledge, or a supplied corpus")
    p.add_argument("--category", metavar="A-H", help="device Category letter or name")
    p.add_argument("--devices", nargs="+", required=True, metavar="DEVICE")
    p.add_argument("--or", dest="scan_or", action="store_true", help="any device, instead of all (conjunctive default)")
    p.add_argument("--corpus", type=Path, action="append", default=[], metavar="FILE", help="supplied corpus files")
    add_shared_compile(p)


def add_extract(p: argparse.ArgumentParser) -> None:
    add_shared_compile(p)


ADDERS = {"read": add_read, "workshop": add_workshop, "scan": add_scan, "extract": add_extract}


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="dr", description="Diagnostic Reader prompt compiler")
    ap.add_argument("--version", action="version", version=f"dr {__version__}")
    add_global(ap)
    sub = ap.add_subparsers(dest="command", required=True)

    for name, adder in ADDERS.items():
        p = sub.add_parser(name, help=f"compile a {name} prompt")
        adder(p)
        add_global(p, top=False)

    ex = sub.add_parser("explain", help="show the load plan for a request without writing anything")
    exsub = ex.add_subparsers(dest="explain_command", required=True)
    for name, adder in ADDERS.items():
        p = exsub.add_parser(name)
        adder(p)
        add_global(p, top=False)

    rg = sub.add_parser("regress", help="compile regression cases into reader prompts")
    rg.add_argument("--cases", nargs="+", required=True, metavar="R-ID", help="e.g. R1 R3 R10-A")
    rg.add_argument("--regression-dir", type=Path, default=None, help="default <framework>/regression")
    rg.add_argument("--out", type=Path, default=Path("compiled-regression"))
    rg.add_argument("--max-tokens", type=int, default=None, help="per-case budget on the framework set")
    rg.add_argument("--explain", action="store_true", help="show each case's load plan and write nothing")
    add_global(rg, top=False)

    ins = sub.add_parser("inspect", help="what the compiler will see in a specimen file")
    add_global(ins, top=False)
    ins.add_argument("specimen", type=Path)
    ins.add_argument("--split-on", nargs="?", const="blank", metavar="SEP",
                     help="as for a compile: bare or 'blank' for runs of two or more blank "
                          "lines, or a separator line. A dash separator needs --split-on=---")
    ins.add_argument("--split-titles", action="store_true")
    for flag in ("--title", "--author", "--date", "--edition", "--provenance", "--copyright"):
        ins.add_argument(flag)
    ins.add_argument("--found-by")
    ins.add_argument("--kind", default="poem")
    ins.add_argument("--unit", default=None)

    ver = sub.add_parser("verify", help="what a finished reading did with its specimen")
    add_global(ver, top=False)
    ver.add_argument("output", type=Path, help="the model's reply, saved to a file")
    ver.add_argument("--run", metavar="NAME",
                     help="a run, by short name, dated folder name, or path; its specimens are used")
    ver.add_argument("--runs-dir", type=Path, default=Path("runs"), help="where runs live (default runs)")
    ver.add_argument("--specimen", type=Path, action="append", default=[], metavar="FILE")

    rn = sub.add_parser("runs", help="every run on disk and where each one was left off")
    add_global(rn, top=False)
    rn.add_argument("--runs-dir", type=Path, default=Path("runs"),
                    help="the root to look in; default runs")
    rn.add_argument("--pending", action="store_true",
                    help="only the runs with something left to do")

    li = sub.add_parser("lint", help="check framework-registry.json against the boot, the disk, and the regression manifests")
    add_global(li, top=False)

    ls = sub.add_parser("list", help="list what the canon can be scanned or asked for")
    add_global(ls, top=False)
    ls.add_argument("what", choices=["modules", "tasks", "voices", "modes", "plugins", "features",
                                     "devices", "categories", "confinements", "dials", "directives",
                                     "kinds", "tests"])
    ls.add_argument("--category", metavar="A-G", help="devices: one Category")
    ls.add_argument("--find", metavar="TEXT", help="devices: substring match on the device name")
    ls.add_argument("--axis", choices=["upward", "sideways", "inward", "outward"], help="confinements")
    ls.add_argument("--handle", metavar="HANDLE", help="confinements: specimen handle substring")
    ls.add_argument("--class", dest="klass", choices=["composite", "primitive"], help="confinements")
    ls.add_argument("--imposed-by", metavar="TEXT", help="confinements: substring on imposed by")
    return ap


# ---- request assembly -----------------------------------------------------------

def request_from_args(cmd: str, a: argparse.Namespace) -> Request:
    if cmd == "read":
        if a.all:
            if a.quick or a.datum or a.poetics_scan_only:
                raise RegistryError("--all is a full triangulated reading, so it can't be combined "
                                    "with --quick, --datum, or --poetics-scan-only")
            a.triangulate = True
            a.voices = a.voices or [ALL]
            a.extensions = a.extensions or [ALL]
        if a.quick:
            task = "quick-read"
        elif a.triangulate:
            task = "triangulate"
        elif a.datum:
            task = "datum"
        elif a.poetics_scan_only:
            task = "poetics-scan"
        else:
            task = "sidecar"
        req = Request(task=task, voices=a.voices, verdict=a.verdict, counter_voices=a.counter_voice,
                      vise=a.vise, spine=a.spine, hermetic=a.hermetic, battery=a.battery,
                      account=a.account is not None,
                      account_path=str(a.account) if a.account else None)
    elif cmd == "workshop":
        if a.all:
            a.rewrites = not a.no_rewrites
            if a.dial_trial is None and not a.no_dial_trials:
                a.dial_trial = ""
        req = Request(task="workshop", voices=a.voices,
                      rewrites=True if a.rewrites else (False if a.no_rewrites else None),
                      rewrite_under=a.rewrite_under, ars_poetica=a.ars_poetica,
                      dial_trial=a.dial_trial, rewrite_at=a.rewrite_at, no_dial_trials=a.no_dial_trials,
                      contrast_at=a.contrast_at, feedback_bridge=a.feedback_bridge,
                      rewrite_whole=a.rewrite_whole)
    elif cmd == "scan":
        req = Request(task="scan", scan_source=a.source, scan_category=a.category,
                      scan_devices=a.devices, scan_or=a.scan_or, corpus=[str(c) for c in a.corpus])
    else:
        req = Request(task="extract")
    req.kind = a.kind
    req.unit = a.unit
    req.specimens = [str(x) for x in a.specimen]
    req.title, req.author, req.date, req.edition = a.title, a.author, a.date, a.edition
    req.provenance, req.copyright, req.found_by = a.provenance, a.copyright, a.found_by
    req.blind = a.blind
    req.extensions = list(a.extensions)
    if a.slot_registry:
        req.extensions.append("slot-registry")
    req.plugins = list(a.plugins)
    req.include, req.exclude, req.withhold = list(a.include), list(a.exclude), list(a.withhold)
    req.no_boot = a.no_boot
    req.ask = a.ask
    return req


# ---- output -----------------------------------------------------------------------

def _fmt_size(n: int) -> str:
    return f"{n / 1e6:.2f} MB" if n >= 1e6 else f"{n / 1e3:.0f} KB"


def print_plan(plan: LoadPlan, snap: Snapshot, a: argparse.Namespace) -> None:
    req = plan.request
    print(f"Request:       {req.task}" + (f"; voices {', '.join(req.voices)}" if req.voices else "")
          + (f"; verdict {req.verdict}" if req.verdict else "")
          + (f"; kind {req.kind}, unit {req.unit}" if req.found else ""))
    lines = plan.request_line.splitlines() or [""]
    print(f"Request line:  {lines[0]}")
    for extra in lines[1:]:
        print(f"               {extra}")
    print(f"Snapshot:      {snap.source}" + (f" (zip, root {snap.root or '/'})" if snap.is_zip else ""))
    if req.specimens:
        print("Specimens:     " + ", ".join(req.specimens))
    if req.account_path:
        print(f"Account:       {req.account_path}")
    if req.corpus:
        print("Corpus:        " + ", ".join(req.corpus))
    print()
    print(f"{'step':4s} {'file':48s} {'version':8s} {'size':>8s}  why")
    for f in plan.files:
        step = "-" if f.load_step is None else str(f.load_step)
        why = "; ".join(f.reasons)
        print(f"{step:4s} {f.name:48s} {f.version or '?':8s} {_fmt_size(f.size):>8s}  {why}")
    print()
    print(f"Full Monty State: {plan.full_monty_state}" + (f" ({', '.join(plan.plugins)})" if plan.plugins else ""))
    if plan.withheld:
        print(f"Withheld (fault injection): {', '.join(plan.withheld)}")
    if plan.excluded:
        print(f"Excluded: {', '.join(plan.excluded)}")
    budget = f"; budget {plan.max_tokens:,}" if plan.max_tokens else ""
    print(f"Total: {_fmt_size(plan.total_bytes)} across {len(plan.files)} files; "
          f"~{plan.token_estimate:,} tokens at {plan.chars_per_token:g} chars/token{budget}")
    for w in plan.warnings:
        print(f"WARN  {w}")
    for e in plan.errors:
        print(f"ERROR {e}")
    if plan.ok:
        print("Plan OK.")


def plan_to_json(plan: LoadPlan, snap: Snapshot) -> dict:
    return {
        "request": asdict(plan.request),
        "request_line": plan.request_line,
        "snapshot": str(snap.source),
        "files": [asdict(f) for f in plan.files],
        "withheld": plan.withheld,
        "excluded": plan.excluded,
        "missing": plan.missing,
        "full_monty_state": plan.full_monty_state,
        "plugins": plan.plugins,
        "total_bytes": plan.total_bytes,
        "token_estimate": plan.token_estimate,
        "max_tokens": plan.max_tokens,
        "warnings": plan.warnings,
        "errors": plan.errors,
        "ok": plan.ok,
    }


def _table(rows: List[dict], cols: List[str], widths: Optional[List[int]] = None) -> None:
    if not rows:
        print("(none)")
        return
    widths = widths or [max(len(c), max(len(str(r.get(c, ""))) for r in rows)) for c in cols]
    widths = [min(w, 60) for w in widths]
    print("  ".join(c.ljust(w) for c, w in zip(cols, widths)))
    for r in rows:
        print("  ".join(str(r.get(c, ""))[:w].ljust(w) for c, w in zip(cols, widths)))


def do_list(a: argparse.Namespace, reg: Registry, snap: Snapshot, framework: Path) -> int:
    what = a.what
    rows: List[dict]
    if what == "modules":
        rows = []
        for m in reg.in_load_order([s for s in reg.modules if reg.modules[s].loadable or snap.get(s)]):
            ff = snap.get(m)
            mm = reg.modules[m]
            rows.append({"step": "-" if mm.load_step is None else mm.load_step, "stem": m,
                         "version": (ff.version if ff else "absent"), "type": mm.type,
                         "designation": mm.designation or "", "requires": ", ".join(mm.requires),
                         "size": _fmt_size(ff.size) if ff else "", "role": mm.role})
        cols = ["step", "stem", "version", "type", "designation", "requires", "size", "role"]
    elif what == "tasks":
        rows = [{"task": t.name, "label": t.label, "modules": ", ".join(t.modules),
                 "default voices": ", ".join(t.default_voices) or ("2+ required" if t.min_voices else "")}
                for t in reg.tasks.values()]
        cols = ["task", "label", "default voices", "modules"]
    elif what == "voices":
        rows = [{"designation": d, "module": v["module"], "unit": v["unit"], "fires when": v["fires"],
                 "holds silent when": v["silent"]} for d, v in reg.voices.items()]
        cols = ["designation", "module", "unit", "fires when", "holds silent when"]
    elif what == "modes":
        rows = [{"designation": d, "module": v["module"], "rides": v["rides"]} for d, v in reg.modes.items()]
        cols = ["designation", "module", "rides"]
    elif what == "plugins":
        rows = [{"handle": m.handle, "stem": m.stem, "on disk": "yes" if snap.get(m.stem) else "no",
                 "collides with": ", ".join(m.collides_with), "calibration": m.role} for m in reg.plugins()]
        cols = ["handle", "stem", "on disk", "collides with", "calibration"]
    elif what == "features":
        rows = [{"feature": k, "modules": ", ".join(v["modules"]), "note": v.get("note", "")}
                for k, v in reg.features.items()]
        cols = ["feature", "modules", "note"]
    elif what == "devices":
        rows = find_device(snap, a.find) if a.find else devices(snap)
        if a.category:
            rows = [d for d in rows if d["category"].lower() == a.category.lower() or
                    a.category.lower() in d["category_name"].lower()]
        cols = ["category", "device", "definition"]
    elif what == "categories":
        rows = categories(snap)
        cols = ["category", "name", "devices"]
    elif what == "confinements":
        rows = filter_confinements(confinements(snap), axis=a.axis, handle=a.handle,
                                   klass=a.klass, imposed_by=a.imposed_by)
        cols = ["id", "class", "name", "handle", "axis", "imposed by"]
    elif what == "dials":
        rows = dials(snap)
        cols = ["id", "name", "status", "checks", "couplings"]
    elif what == "directives":
        rows = directives(snap)
        cols = ["name", "class", "prompt"]
    elif what == "kinds":
        rows = [{"kind": k, "default unit": reg.kind_default_unit.get(k, "")} for k in reg.kinds]
        cols = ["kind", "default unit"]
    else:  # tests
        rows = regression_tests(framework / "regression")
        cols = ["id", "title", "request", "withheld", "specimen"]
        for r in rows:
            r["withheld"] = ", ".join(r.get("withheld", []))
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        _table(rows, cols)
        print(f"\n{len(rows)} {what}")
    return 0


# ---- main -------------------------------------------------------------------------

def main(argv: Optional[List[str]] = None) -> int:
    try:
        return _main(argv)
    except BrokenPipeError:
        # Output was piped into something that stopped reading (head, more). Not an error.
        try:
            sys.stdout.close()
        except OSError:
            pass
        return 0


def _main(argv: Optional[List[str]]) -> int:
    ap = build_parser()
    a = ap.parse_args(argv)
    framework = (a.framework or _default_framework()).resolve()
    try:
        reg = load_registry(a.registry)
        snap = load_snapshot(framework, reg)
    except (RegistryError, SnapshotError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if a.command == "lint":
        findings = lint(reg, snap, framework / "regression")
        if a.json:
            print(json.dumps([asdict(f) for f in findings], indent=2))
        else:
            for f in findings:
                print(f)
            errs = sum(1 for f in findings if f.level == "error")
            warns = sum(1 for f in findings if f.level == "warn")
            print(f"\n{len(snap.files)} framework files; {errs} errors, {warns} warnings, "
                  f"{len(findings) - errs - warns} notes")
        return 1 if any(f.level == "error" for f in findings) else 0

    if a.command == "list":
        try:
            return do_list(a, reg, snap, framework)
        except SnapshotError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2

    if a.command == "inspect":
        return do_inspect(a)

    if a.command == "verify":
        return do_verify(a, reg)

    if a.command == "runs":
        return do_runs(a)

    if a.command == "regress":
        return do_regress(a, reg, snap, framework)

    cmd = a.explain_command if a.command == "explain" else a.command
    explaining = a.command == "explain" or a.explain
    try:
        req = normalize(request_from_args(cmd, a), reg)
        line = render_request_line(req, reg)
        plan = resolve(req, reg, snap, line, max_tokens=a.max_tokens, chars_per_token=a.chars_per_token)
    except (RegistryError, ResolveError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if explaining:
        if a.json:
            print(json.dumps(plan_to_json(plan, snap), ensure_ascii=False, indent=2))
        else:
            print_plan(plan, snap, a)
        return 0 if plan.ok else 1

    if not plan.ok:
        print_plan(plan, snap, a)
        print("\nNothing written.", file=sys.stderr)
        return 1
    run, split, lifted = None, False, 0
    out_dir = a.out or Path("compiled-run")
    if (a.split_on or a.split_titles) and not a.run:
        print("ERROR: --split-on and --split-titles need --run, since each piece is written "
              "to its own file in the run directory and hashed there.", file=sys.stderr)
        return 2
    if a.label and not a.run:
        print(f"ERROR: --label names a folder inside a run, so it needs --run. Add --run NAME to save the "
              f"specimen and this compile under {a.runs_dir.as_posix()}/, or drop --label to write a one-off "
              f"to {out_dir.as_posix()}/.", file=sys.stderr)
        return 2
    try:
        if a.run:
            # Read the specimen before the run directory is touched, so that a bad path or a
            # non-text file fails without leaving a half-made run behind. '-' reads stdin.
            texts = [read_text_file(Path(s), "specimen") for s in req.specimens]
            if a.split_on:
                if len(texts) != 1:
                    raise RunDirError("--split-on takes one file to split; give a single "
                                      "--specimen, or drop --split-on and pass each file.")
                plain = split_specimens(texts[0], a.split_on, False)
                texts = split_specimens(texts[0], a.split_on, a.split_titles)
                # A lifted title is a guess at which line was the title. Counting them apart
                # from the ones already written in keeps the guess visible.
                lifted = sum(1 for p, x in zip(plain, texts)
                             if not p.startswith("Title:") and x.startswith("Title:"))
                split = True
            header = card_header({"title": a.title, "author": a.author, "date": a.date,
                                  "edition": a.edition, "kind": a.kind, "unit": a.unit,
                                  "provenance": a.provenance, "copyright": a.copyright,
                                  "found by": a.found_by})
            run = prepare(a.run, a.command, a.label, a.runs_dir, texts, header, a.force)
            req.specimens = [str(p) for p in run.specimens]
            # The card flags are now in the saved specimens, merged with whatever card each
            # already carried. Clearing them here keeps them from also arriving as per-compile
            # overrides, which the compiler refuses when there is more than one specimen, and
            # leaves the file on disk as the one account of what the card says. Kind and unit
            # are not cleared: they shape the load plan, not the card text.
            for field in ("title", "author", "date", "edition", "provenance", "copyright",
                          "found_by"):
                setattr(req, field, None)
            out_dir = a.out or run.out
        specimens = load_specimens(req)
        # What the specimens' own cards and text say, which the plan was made without.
        for sp in (s for s in specimens if s.role == "specimen"):
            for w in (collision_warnings(req, reg, sp.meta.get("author")) + blind_leaks(sp, req)
                      + blind_leaks_in_files(sp, req, plan, snap)):
                if w not in plan.warnings:
                    plan.warnings.append(w)
        b = build(plan, reg, snap, specimens, part_size=a.part_size)
        written = write(b, out_dir)
    except (CompileError, OSError, RunDirError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    # The manifest records the parsed request and carries no timestamp, so it cannot hold
    # the command. This can, and it is written for every compile, run directory or not.
    record_command(out_dir, argv)
    if a.json:
        print(json.dumps({"written": [str(p) for p in written], "manifest": b.manifest}, ensure_ascii=False, indent=2))
    else:
        m = b.manifest
        print(f"Wrote {len(written)} files to {out_dir}")
        for part in m["parts"]:
            print(f"  {part['name']}: {part['chars']:,} chars; sha256 {part['sha256'][:16]}")
        print(f"  build-manifest.json")
        if run is not None:
            stub = card_stub(run)
            done = compiles_in(run.dir)
            print(f"Run: {run.dir}{'  (new)' if run.created else ''}")
            names = [p.name for p in run.specimens]
            print(f"  specimen{'s' if len(names) > 1 else ''}: {', '.join(names)}")
            if split:
                untitled = [p.name for p in run.specimens if not _has_title(p)]
                n = len(run.specimens)
                got = n - len(untitled)
                note = f" ({lifted} lifted from first lines)" if lifted else ""
                verb = "carry" if n != 1 else "carries"
                print(f"  cards: {got} of {n} piece{'s' if n != 1 else ''} {verb} a title{note}")
                for name in untitled:
                    print(f"         {name} carries none, so its card will read "
                          f'"{Path(name).stem}"')
                if untitled and not a.split_titles:
                    print("         --split-titles lifts each piece's first line as its title "
                          "when a blank line follows it")
                elif untitled and a.split_titles:
                    print("         a piece takes a title only when its first line is followed "
                          "by a blank line")
            print(f"  compiles: {', '.join(done)}" if done else "")
            if stub:
                print(f"  started {stub.name}; fill it with tools/run-card.py")
        if req.blind:
            print("Blind: prompt.md withholds the card's author" + (" and title" if req.blind == "all" else "")
                  + "; the saved specimen and the manifest don't, so give the model prompt.md alone")
        print(f"Request line: {plan.request_line.splitlines()[0]}" + (" ..." if "\n" in plan.request_line else ""))
        print(f"~{m['token_estimate']:,} tokens at {m['chars_per_token']:g} chars/token; "
              f"{len(m['files'])} framework files; Full Monty State {m['full_monty_state']}")
        for w in m["warnings"]:
            print(f"WARN  {w}")
    return 0


def do_regress(a: argparse.Namespace, reg: Registry, snap: Snapshot, framework: Path) -> int:
    reg_dir = (a.regression_dir or framework / "regression").resolve()
    if snap.is_zip and a.regression_dir is None:
        print("ERROR: with a ZIP snapshot, pass --regression-dir", file=sys.stderr)
        return 2
    try:
        if a.explain:
            from .regress import load_case
            code = 0
            for cid in a.cases:
                case = load_case(reg_dir, cid.upper(), reg, snap, max_tokens=a.max_tokens)
                print(f"##### {case.id}: {case.manifest.get('title', '')}")
                print_plan(case.plan, snap, a)
                for e in case.expect_errors:
                    print(f"ERROR {e}")
                print()
                code = code or (0 if case.ok else 1)
            return code
        cases, prompts, manifest = compile_cases(a.cases, reg_dir, reg, snap, a.max_tokens)
        written = write_regression(a.out, prompts, manifest)
    except (RegressionError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps({"written": [str(p) for p in written], "manifest": manifest}, ensure_ascii=False, indent=2))
        return 0
    print(f"Wrote {len(written)} files to {a.out} for {', '.join(c.id for c in cases)}")
    for name, content in prompts.items():
        print(f"  {name}: {len(content):,} chars; sha256 {manifest['prompt_sha256'][name][:16]}")
    print("  build-manifest.json")
    for c in cases:
        print(f"  {c.id}: {len(c.plan.files)} files, ~{c.plan.token_estimate:,} tokens; {c.request_line.splitlines()[0]}"
              + (f"; withheld {', '.join(c.plan.withheld)}" if c.plan.withheld else ""))
        for w in c.plan.warnings:
            print(f"    WARN {w}")
    if len(cases) > 1:
        print("WARNING: multi-case prompts share one context; compile one case for strict isolation.", file=sys.stderr)
    return 0


def _has_title(path: Path) -> bool:
    """Whether a saved specimen's card declares a title.

    A card is the block before the first blank line, so this reads only that: a `Title:`
    further down is a line of the poem, not a card field.
    """
    text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    head = text.split("\n\n", 1)[0]
    return any(line.strip().lower().startswith("title:") for line in head.split("\n"))


def load_specimens(req: Request) -> List[Specimen]:
    overrides = {"title": req.title, "author": req.author, "date": req.date, "edition": req.edition,
                 "provenance": req.provenance, "copyright": req.copyright, "found by": req.found_by}
    if len(req.specimens) > 1 and any(overrides.values()):
        raise CompileError("with more than one specimen, put the card fields in each file's header "
                           "block instead of --title/--author/...")
    out: List[Specimen] = []
    for sp in req.specimens:
        out.append(load_specimen(Path(sp), "specimen", overrides))
    if req.account_path:
        out.append(load_specimen(Path(req.account_path), "account", {}))
    for c in req.corpus:
        out.append(load_specimen(Path(c), "corpus", {}))
    return out


def do_inspect(a: argparse.Namespace) -> int:
    """What the compiler will see in a specimen file. Writes nothing."""
    from .checks import COPYRIGHT_VALUES, copyright_status, inspect
    if not a.specimen.is_file():
        print(f"ERROR: no such file: {a.specimen}", file=sys.stderr)
        return 2
    flags = {"title": a.title, "author": a.author, "date": a.date, "edition": a.edition,
             "kind": a.kind, "unit": a.unit, "provenance": a.provenance,
             "copyright": a.copyright, "found by": a.found_by}
    try:
        pieces, raw = inspect(a.specimen, a.split_on, a.split_titles, flags)
    except (RunDirError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(f"{a.specimen}")
    print(f"  {len(raw):,} characters, {len(raw.splitlines()):,} lines")
    if a.split_on:
        how = "runs of two or more blank lines" if a.split_on == "blank" else f"the line {a.split_on!r}"
        print(f"  split on {how}: {len(pieces)} piece{'s' if len(pieces) != 1 else ''}")
    print()

    bad = 0
    for p in pieces:
        if p.error:
            bad += 1
            print(f"  piece {p.index}  -> {p.name}")
            print(f"    CARD DOES NOT PARSE: {p.error}")
            print()
            continue
        print(f"  piece {p.index}  -> {p.name}   {p.lines} lines, {p.words} words")
        for k in CARD_KEYS:
            if p.card.get(k):
                label = "Found by" if k == "found by" else k.title()
                v = p.card[k]
                print(f"    {label:<11} {v if len(v) <= 86 else v[:83] + '...'}")
                if k == "copyright" and v.lower() not in COPYRIGHT_VALUES:
                    status = copyright_status(v)
                    print(f"    {'':<11} " + (f"read as: {status}" if status else
                          f"NOT RECOGNIZED; use one of: {' / '.join(COPYRIGHT_VALUES)}"))
        if not p.titled:
            print(f"    NO TITLE    the card will read \"{Path(p.name).stem}\"")
        print()

    titled = sum(1 for p in pieces if p.titled)
    n = len(pieces)
    print(f"  cards: {titled} of {n} piece{'s' if n != 1 else ''} "
          f"{'carry' if n != 1 else 'carries'} a title")
    if bad:
        print(f"  {bad} piece{'s' if bad != 1 else ''} will be refused by a compile")
    if not a.split_on and len(raw.split("\n\n\n")) > 1:
        print("  this file has blank-line runs in it; --split-on would make several specimens")
    return 1 if bad else 0


def do_runs(a: argparse.Namespace) -> int:
    """Every run on disk and where each one was left off.

    The question this answers is the one a long gap produces: what was I in the middle
    of. It reads the disk and reports what is there. It cannot report that `verify` was
    run, because nothing records that, and it does not guess.
    """
    found = surveys(a.runs_dir)
    if a.json:
        print(json.dumps([{
            "run": s.dir.as_posix(),
            "specimens": s.specimens,
            "compiles": [{"name": c.name, "answered": c.answered} for c in s.compiles],
            "card": s.card,
            "todos": s.todos,
            "tracked": s.tracked,
            "next": s.next_step,
        } for s in found], ensure_ascii=False, indent=2))
        return 0
    if not found:
        print(f"no runs under {a.runs_dir}")
        return 0

    tracked = [s for s in found if s.tracked]
    if a.pending:
        tracked = [s for s in tracked if s.next_step and s.next_step != "done"]
        if not tracked:
            print("nothing pending")
            return 0

    if tracked:
        w = max(len(s.dir.name) for s in tracked)
        c = max(len(", ".join(x.name for x in s.compiles)) or 1 for s in tracked)
        print(f"{a.runs_dir.as_posix()}/\n")
        for s in tracked:
            names = ", ".join(x.name for x in s.compiles) or "-"
            spec = (f"{s.specimens} specimen{'s' if s.specimens != 1 else ''}"
                    if s.specimens else "no specimen")
            print(f"  {s.dir.name:<{w}}  {spec:<12}  {names:<{c}}  {s.next_step}")

    other = [s for s in found if not s.tracked]
    if other and not a.pending:
        print("\n  compiles with no specimen or card saved beside them, so not runs:")
        for s in other:
            n = len(s.compiles)
            print(f"    {s.dir.name:<22} {n} compile{'s' if n != 1 else ''}")

    pending = [s for s in tracked if s.next_step and s.next_step != "done"]
    if not a.pending:
        print(f"\n  {len(pending)} of {len(tracked)} run"
              f"{'s' if len(tracked) != 1 else ''} with something left to do")
    return 0


def do_verify(a: argparse.Namespace, reg: Registry) -> int:
    """What a finished reading did with the specimen it was given."""
    from .checks import (COPYRIGHT_VALUES, IN_COPYRIGHT_CEILING, copyright_status, reassembly,
                         source_names)
    if not a.output.is_file():
        print(f"ERROR: no such file: {a.output}", file=sys.stderr)
        return 2
    specimens = list(a.specimen)
    if a.run:
        try:
            run = existing_run(a.run, a.runs_dir)
        except RunDirError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        one = run / "specimen.txt"
        specimens += [one] if one.is_file() else sorted(run.glob("specimen-*.txt"))
    if not specimens:
        print("ERROR: give --run DIR or one or more --specimen FILE", file=sys.stderr)
        return 2

    out = a.output.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    print(f"{a.output} against {len(specimens)} specimen{'s' if len(specimens) != 1 else ''}\n")

    print("  reassembly")
    worst, total_w, total_r = 0.0, 0, 0
    unread = []
    for sp in specimens:
        r = reassembly(sp, out)
        total_w += r.words
        total_r += r.reproduced
        worst = max(worst, r.fraction)
        binds = r.ceiling_binds
        if not copyright_status(r.copyright):
            unread.append(r)
        # Level 2 of the exposure ladder is one line, so a whole line is a permitted quote.
        # What the ceiling restricts is the total and two consecutive lines.
        flag = "  <<<" if binds and (r.consecutive or r.fraction > IN_COPYRIGHT_CEILING) else ""
        print(f"    {r.name:<18} {r.reproduced:>4} of {r.words:>4} words "
              f"({r.fraction:5.1%})  longest run {r.longest}{flag}")
        if r.longest_text:
            print(f"    {'':<18} longest: {r.longest_text!r}")
        if r.whole_lines:
            print(f"    {'':<18} whole lines quoted, at Level 2: {r.whole_lines}")
        if r.consecutive:
            print(f"    {'':<18} CONSECUTIVE LINES at {r.consecutive}; the ceiling allows these "
                  f"only where the claim is about the junction")
    if len(specimens) > 1:
        print(f"    {'all':<18} {total_r:>4} of {total_w:>4} words "
              f"({total_r / total_w if total_w else 0:5.1%})")
    binding = [sp for sp in specimens if reassembly(sp, out).ceiling_binds]
    if binding:
        print(f"    ceiling for in-copyright work is {IN_COPYRIGHT_CEILING:.0%}; "
              f"{'OVER' if worst > IN_COPYRIGHT_CEILING else 'under'}")
    else:
        print(f"    no specimen here is carded as in copyright, so the "
              f"{IN_COPYRIGHT_CEILING:.0%} ceiling does not bind; the figures stand on their own")
    for r in unread:
        print(f"    {r.name}: Copyright {r.copyright!r} is NOT RECOGNIZED, so no ceiling was "
              f"applied to it; use one of: {' / '.join(COPYRIGHT_VALUES)}")

    print("\n  calibration sources named")
    hits = source_names(out, sorted(reg.raw.get("calibration_authors", {})))
    if not hits:
        print("    none")
    else:
        for name, lines in sorted(hits.items()):
            shown = ", ".join(str(n) for n in lines[:8]) + (" ..." if len(lines) > 8 else "")
            print(f"    {name:<12} line{'s' if len(lines) != 1 else ''} {shown}")
        print("    a load set or a loading report may name a module file; a reading may not.")
        print("    check each line above against the designation policy's zones.")
    over = any(r.ceiling_binds and (r.fraction > IN_COPYRIGHT_CEILING or r.consecutive)
               for r in (reassembly(sp, out) for sp in specimens))
    return 1 if over else 0

