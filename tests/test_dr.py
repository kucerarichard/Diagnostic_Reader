"""Tests for the dr package. Run from the repo root:

    python -m unittest discover -s tests -v

They read the framework files in the repo root, so counts pinned here
(192 devices, 194 confinements, 9 dials, 21 directives) move when the
catalogs do. That is the point.
"""
from __future__ import annotations

import ast
import os
import io
import shlex
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from dr import catalog, cli
from dr.compile import CompileError, Specimen, build, load_specimen, split_meta, write
from dr.checks import copyright_status, inspect, reassembly, source_names
from dr.lint import _lint_doc_commands, _strip_annotation, lint
from dr.regress import RegressionError, compile_cases, load_case, reader_manifest
from dr.regress import write as write_regression
from dr.rundir import (RunDirError, compiles_in, existing_run, prepare, slugify, specimen_names,
                       split_specimens)
from dr.registry import RegistryError, load_registry, version_ge
from dr.request import Request, normalize, render_request_line
from dr.resolve import resolve
from dr.snapshot import header_version, load_snapshot, split_filename

ROOT = Path(__file__).resolve().parent.parent
REG = load_registry()
SNAP = load_snapshot(ROOT, REG)


def plan_for(**kw):
    max_tokens = kw.pop("max_tokens", None)
    req = normalize(Request(**kw), REG)
    return resolve(req, REG, SNAP, render_request_line(req, REG), max_tokens=max_tokens)


class RegistryTests(unittest.TestCase):
    def test_version_floor_semantics(self):
        self.assertTrue(version_ge("0.3.19", "0.3"))
        self.assertTrue(version_ge("0.3.16", "0.3.16"))
        self.assertFalse(version_ge("0.3.15", "0.3.16"))
        self.assertTrue(version_ge("0.4", "0.3.16"))
        self.assertTrue(version_ge("1.0", "0.9.9"))

    def test_lookups(self):
        self.assertEqual(REG.voice_module("plumb"), "2-harris-voice-module")
        self.assertEqual(REG.resolve_stem("7"), "7-device-inventory-extended")
        self.assertEqual(REG.resolve_stem("7a"), "7a-nom-function-battery")
        self.assertEqual(REG.resolve_stem("3-kowit"), "3-kowit-voice-module")
        self.assertEqual(REG.plugin_stem("Snow Crust"), "full-monty-snowcrust-example")
        self.assertEqual(REG.plugin_stem("full-monty-santos-small-branch-example"),
                         "full-monty-santos-small-branch")
        with self.assertRaises(RegistryError):
            REG.voice_module("MUSE")

    def test_every_voice_has_a_module_on_disk(self):
        for v in REG.voices.values():
            self.assertIsNotNone(SNAP.get(v["module"]), v["module"])


class SnapshotTests(unittest.TestCase):
    def test_split_filename(self):
        self.assertEqual(split_filename("0a-portable-poetics-kernel-v0_3_19.md"),
                         ("0a-portable-poetics-kernel", "0.3.19"))
        self.assertEqual(split_filename("full-monty-santos-small-branch-v0.2.md"),
                         ("full-monty-santos-small-branch", "0.2"))
        self.assertEqual(split_filename("full-monty-snowcrust-example.md"),
                         ("full-monty-snowcrust-example", None))

    def test_header_version_patterns(self):
        self.assertEqual(header_version("# X\n\nVersion: 0.18\n"), "0.18")
        self.assertEqual(header_version("# X\n## Module Manifest\nModule version: v0.3.1\n"), "0.3.1")
        self.assertEqual(header_version("# X\nVersion 0.2. Derived from\n"), "0.2")
        self.assertEqual(header_version("# X\n## Revision Note (v0.2)\n"), "0.2")
        self.assertIsNone(header_version("# X\nno version here\n"))

    def test_versions_resolved(self):
        self.assertEqual(SNAP.version_of("0a-portable-poetics-kernel"), "0.3.21")
        self.assertEqual(SNAP.version_of("2-harris-voice-module"), "0.3.1")
        self.assertEqual(SNAP.version_of("12-confinement-inventory"), "0.17")
        self.assertEqual(SNAP.version_of("0-poetics-boot-hollow"), "0.25")
        self.assertEqual(SNAP.version_of("3a-workshop"), "0.7.5")
        self.assertEqual(SNAP.version_of("15-martino-extraction"), "0.1")
        self.assertEqual(len(SNAP.files), 30)
        self.assertIn("README.md", SNAP.skipped)
        self.assertNotIn("regression/README.md", SNAP.by_name)

    def test_zip_with_top_folder(self):
        with tempfile.TemporaryDirectory() as td:
            zpath = Path(td) / "snap.zip"
            with zipfile.ZipFile(zpath, "w") as zf:
                for f in ROOT.glob("*.md"):
                    zf.write(f, f"Some Folder/{f.name}")
                zf.writestr("Some Folder/regression/README.md", "not runtime")
            snap = load_snapshot(zpath, REG)
            self.assertEqual(snap.root, "Some Folder")
            self.assertEqual(len(snap.files), 30)
            self.assertEqual(snap.get("0c-voice-designations").read_text()[:7], "# VOICE")

    def test_duplicate_release_picks_newer(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            for f in ROOT.glob("*.md"):
                shutil.copy(f, d / f.name)
            (d / "8-frye-extraction-v0_5.md").write_text("# FRYE\nVersion: 0.5\n", encoding="utf-8")
            snap = load_snapshot(d, REG)
            self.assertEqual(snap.version_of("8-frye-extraction"), "0.6")
            self.assertIn("8-frye-extraction", snap.duplicates)


class ResolveTests(unittest.TestCase):
    def test_quick_read_minimal_set(self):
        p = plan_for(task="quick-read")
        self.assertEqual(p.stems(), ["0-poetics-boot-hollow", "0a-portable-poetics-kernel", "0c-voice-designations"])
        self.assertTrue(p.ok)

    def test_sidecar_defaults_to_assay(self):
        p = plan_for(task="sidecar")
        self.assertIn("1-rother-voice-module", p.stems())
        self.assertIn("7-device-inventory-extended", p.stems())

    def test_triangulate_needs_two_voices(self):
        with self.assertRaises(RegistryError):
            plan_for(task="triangulate")
        p = plan_for(task="triangulate", voices=["ASSAY", "PLUMB"])
        self.assertTrue(p.ok)

    def test_all_voices_loads_the_five(self):
        p = plan_for(task="triangulate", voices=["all"])
        self.assertTrue(p.ok, p.errors)
        for v in REG.voices:
            self.assertIn(REG.voice_module(v), p.stems())

    def test_all_extensions_loads_what_fires_on_warrant(self):
        p = plan_for(task="sidecar", extensions=["all"])
        self.assertTrue(p.ok, p.errors)
        for name in REG.all_extensions:
            for stem in REG.features[name]["modules"]:
                self.assertIn(stem, p.stems())
        # Its own role line says it fires nothing, so loading it would only add size.
        self.assertNotIn("10-monadology-foundations", p.stems())
        self.assertEqual(p.full_monty_state, "absent")
        both = plan_for(task="sidecar", extensions=["all", "monadology"])
        self.assertIn("10-monadology-foundations", both.stems())

    def test_datum_pulls_11_through_closure(self):
        p = plan_for(task="sidecar", voices=["DATUM"])
        self.assertIn("11-provenance-grading-extension", p.stems())
        reasons = {f.stem: f.reasons for f in p.files}
        self.assertIn("required by 5-hersh-voice-module", reasons["11-provenance-grading-extension"])

    def test_workshop_set_and_dials(self):
        p = plan_for(task="workshop")
        self.assertEqual(set(p.stems()), {
            "0-poetics-boot-hollow", "0a-portable-poetics-kernel", "0c-voice-designations",
            "7-device-inventory-extended", "12-confinement-inventory", "3-kowit-voice-module", "3a-workshop"})
        self.assertNotIn("13-speaker-dials", p.stems())
        p = plan_for(task="workshop", dial_trial="")
        self.assertIn("13-speaker-dials", p.stems())
        p = plan_for(task="workshop", dial_trial="idiom density", no_dial_trials=True)
        self.assertNotIn("13-speaker-dials", p.stems())

    def test_dial_overlay_loads_the_dial_file(self):
        # The overlay is spelled as a confinement rewrite, and the workshop file runs no
        # overlay when 13 is absent.
        overlay = "fixed vantage + diction altitude: low"
        for named in (overlay, "fixed vantage+tempo:slow"):
            self.assertIn("13-speaker-dials", plan_for(task="workshop", rewrite_under=[named]).stems(), named)
        for named in ("found inscription", "withheld case + flat predicate", "axis: upward",
                      "Imposed by: institution", "handle: Snow Crust"):
            self.assertNotIn("13-speaker-dials", plan_for(task="workshop", rewrite_under=[named]).stems(), named)
        self.assertNotIn("13-speaker-dials", plan_for(
            task="workshop", rewrite_under=[overlay], no_dial_trials=True).stems())

    def test_a_colon_in_a_rewrite_can_only_be_a_field_or_a_dial(self):
        for row in catalog.confinements(SNAP):
            self.assertNotRegex(row["name"], r"[+:]")

    def test_found_text_loads_8(self):
        p = plan_for(task="sidecar", kind="news report")
        self.assertIn("8-frye-extraction", p.stems())
        self.assertEqual(p.request.unit, "paragraph")
        self.assertNotIn("8-frye-extraction", plan_for(task="sidecar").stems())

    def test_battery_requires_7(self):
        p = plan_for(task="quick-read", battery=True)
        self.assertIn("7a-nom-function-battery", p.stems())
        self.assertIn("7-device-inventory-extended", p.stems())

    def test_load_order(self):
        p = plan_for(task="workshop", voices=["TARE", "PLUMB"], dial_trial="", plugins=["Snow Crust"])
        steps = [f.load_step for f in p.files]
        self.assertEqual(steps, sorted(steps))
        self.assertEqual(p.files[-1].type, "plugin")

    def test_withhold_is_recorded_and_warns(self):
        p = plan_for(task="datum", account=True, withhold=["11"])
        self.assertEqual(p.withheld, ["11-provenance-grading-extension"])
        self.assertNotIn("11-provenance-grading-extension", p.stems())
        self.assertTrue(any("5-hersh-voice-module depend" in w for w in p.warnings))
        self.assertTrue(p.ok)  # fault injection is a valid plan

    def test_withhold_0c_warns_about_labels(self):
        p = plan_for(task="sidecar", withhold=["0c"])
        self.assertTrue(any("label output with its source" in w for w in p.warnings))

    def test_plugins_opt_in_and_state(self):
        self.assertEqual(plan_for(task="sidecar").full_monty_state, "absent")
        self.assertEqual(plan_for(task="sidecar", plugins=["Snow Crust"]).full_monty_state, "present")
        self.assertEqual(plan_for(task="sidecar", plugins=["Snow Crust", "Gilson"]).full_monty_state, "multi")

    def test_collision_warning(self):
        p = plan_for(task="workshop", plugins=["Kowit Hell"])
        self.assertTrue(any("calibration collision" in w for w in p.warnings))

    def test_non_loadable_is_an_error(self):
        p = plan_for(task="quick-read", include=["voice-volitional-map"])
        self.assertFalse(p.ok)

    def test_budget(self):
        p = plan_for(task="triangulate", voices=["ASSAY", "PLUMB"], max_tokens=100_000)
        self.assertTrue(p.over_budget)
        self.assertFalse(p.ok)
        self.assertTrue(plan_for(task="quick-read", max_tokens=100_000).ok)

    def test_floor_violation_detected(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            for f in ROOT.glob("*.md"):
                if not f.name.startswith("0a-portable-poetics-kernel"):
                    shutil.copy(f, d / f.name)
            (d / "0a-portable-poetics-kernel-v0_3_15.md").write_text("# Portable Poetics Kernel\nVersion: 0.3.15\n", encoding="utf-8")
            snap = load_snapshot(d, REG)
            req = normalize(Request(task="workshop", dial_trial=""), REG)
            p = resolve(req, REG, snap, "")
            self.assertTrue(any("needs 0a-portable-poetics-kernel 0.3.21" in e for e in p.errors))
            self.assertTrue(any("13-speaker-dials needs 0a-portable-poetics-kernel 0.3.16" in e for e in p.errors))

    def test_deterministic(self):
        a = plan_for(task="workshop", voices=["TARE"], dial_trial="x", plugins=["Gilson"])
        b = plan_for(task="workshop", voices=["TARE"], dial_trial="x", plugins=["Gilson"])
        self.assertEqual([(f.stem, f.sha256) for f in a.files], [(f.stem, f.sha256) for f in b.files])


class RequestLineTests(unittest.TestCase):
    def line(self, **kw):
        return render_request_line(normalize(Request(**kw), REG), REG)

    def test_all_voices_are_not_ordered_to_speak(self):
        """Naming five voices calls on all five. `Triangulate this.` leaves it to the poem."""
        line = self.line(task="triangulate", voices=["all"])
        self.assertTrue(line.startswith("Triangulate this. "), line)
        self.assertIn("what stood down", line)
        for v in REG.voices:
            self.assertNotIn(v, line)
        self.assertNotIn("stood down", self.line(task="triangulate", voices=["ASSAY", "PLUMB"]))

    def test_reading_forms(self):
        self.assertEqual(self.line(task="quick-read"), "Quick read.")
        self.assertEqual(self.line(task="sidecar"), "Full sidecar. ASSAY verdict.")
        self.assertEqual(self.line(task="triangulate", voices=["PLUMB", "DATUM"], verdict="PLUMB"),
                         "Triangulate PLUMB and DATUM. PLUMB closes.")
        self.assertEqual(self.line(task="sidecar", voices=["ASSAY"], counter_voices=["TARE"]),
                         "Full sidecar. Add TARE as counter-voice.")
        self.assertEqual(self.line(task="sidecar", voices=["PLUMB"], vise=True),
                         "Full sidecar. PLUMB verdict. VISE verdict, PLUMB spine.")
        self.assertEqual(self.line(task="datum", account=True), "DATUM verdict on the poem and its note.")
        self.assertEqual(self.line(task="poetics-scan"), "Poetics scan.")
        self.assertEqual(self.line(task="sidecar", kind="label"),
                         "Full sidecar. ASSAY verdict. Read as found. Kind: label. Unit: line.")

    def test_scan_forms(self):
        self.assertEqual(self.line(task="scan", scan_source="canon", scan_category="A", scan_devices=["apostrophe"]),
                         "Scan canon A for apostrophe")
        self.assertEqual(self.line(task="scan", scan_source="supplied", scan_devices=["caesura", "enjambment"], scan_or=True),
                         "Scan supplied for caesura or enjambment")
        with self.assertRaises(RegistryError):
            self.line(task="scan", scan_devices=["caesura"])  # no source flag

    def test_workshop_forms(self):
        self.assertEqual(self.line(task="workshop"), "workshop this specimen")
        self.assertEqual(self.line(task="workshop", kind="news report"), "jig as news report")
        self.assertEqual(self.line(task="workshop", rewrite_under=["axis: upward"], ars_poetica=True,
                                   dial_trial="idiom density", rewrite_at=["diction altitude:high"],
                                   contrast_at="caesura", feedback_bridge=True, ask="keep it short").split("\n"),
                         ["workshop this specimen", "rewrite under axis: upward", "+ ars poetica",
                          "dial trial: idiom density", "rewrite at diction altitude: high",
                          "contrast at: caesura", "feedback bridge", "keep it short"])
        self.assertEqual(self.line(task="workshop", rewrites=False, no_dial_trials=True).split("\n"),
                         ["workshop this specimen", "no rewrites", "no dial trials"])


class CatalogTests(unittest.TestCase):
    def test_device_counts(self):
        cats = {c["category"]: c["devices"] for c in catalog.categories(SNAP)}
        self.assertEqual(cats, {"A": 24, "B": 30, "C": 30, "D": 33, "E": 33, "F": 20, "G": 22})
        self.assertEqual(len(catalog.devices(SNAP)), 192)
        self.assertEqual(catalog.find_device(SNAP, "apostrophe")[0]["category"], "A")

    def test_confinements(self):
        rows = catalog.confinements(SNAP)
        self.assertEqual(len(rows), 194)
        self.assertEqual(sum(r["class"] == "composite" for r in rows), 57)
        self.assertEqual(sum(r["class"] == "primitive" for r in rows), 137)
        by_axis = {a: len(catalog.filter_confinements(rows, axis=a, klass="composite"))
                   for a in ("upward", "sideways", "inward", "outward")}
        self.assertEqual(by_axis, {"upward": 13, "sideways": 17, "inward": 12, "outward": 15})
        ap = catalog.filter_confinements(rows, handle="Apple-Picking")
        self.assertIn("cf-ap-04", [r["id"] for r in ap])

    def test_dials(self):
        d = catalog.dials(SNAP)
        self.assertEqual([x["id"] for x in d], [f"sd-0{i}" for i in range(1, 10)])
        self.assertEqual(sum(x["status"] == "established" for x in d), 4)
        self.assertEqual(d[1]["checks"], "open-or-corner, gating")

    def test_directives(self):
        d = catalog.directives(SNAP)
        self.assertEqual(len(d), 21)
        self.assertEqual(d[0]["name"], "Floor-Origin Hypothesis")
        self.assertTrue(d[0]["prompt"].startswith("Where does the poem claim legitimacy"))
        self.assertEqual(d[-1]["name"], "Access-Asymmetry Mode")

    def test_regression_tests(self):
        t = catalog.regression_tests(ROOT / "regression")
        self.assertEqual(len(t), 14)
        self.assertEqual([x for x in t if x["id"] == "R10-A"][0]["withheld"], ["0c-voice-designations"])
        self.assertEqual([x for x in t if x["id"] == "R9"][0]["specimen"], "(none)")


class LintTests(unittest.TestCase):
    def test_lint_on_bundle(self):
        findings = lint(REG, SNAP, ROOT / "regression")
        self.assertFalse([f for f in findings if f.level == "error"], [str(f) for f in findings])
        msgs = " ".join(f.message for f in findings)
        # the README's Registry Gaps, reproduced
        self.assertIn("7a-nom-function-battery", msgs)
        self.assertIn("full-monty-santos-small-branch-example", msgs)

    def test_lint_catches_header_filename_disagreement(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            for f in ROOT.glob("*.md"):
                shutil.copy(f, d / f.name)
            (d / "8-frye-extraction-v0_6.md").write_text("# FRYE\nVersion: 0.5\n", encoding="utf-8")
            snap = load_snapshot(d, REG)
            errs = [f for f in lint(REG, snap) if f.level == "error"]
            self.assertTrue(any("header says 0.5, file name says 0.6" in f.message for f in errs))


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["--framework", str(ROOT), *argv])
        return code, out.getvalue(), err.getvalue()

    def test_explain_json(self):
        code, out, _ = self.run_cli("explain", "read", "--triangulate", "--voices", "ASSAY", "PLUMB", "--json")
        self.assertEqual(code, 0)
        d = json.loads(out)
        self.assertEqual(d["request_line"], "Triangulate ASSAY and PLUMB.")
        self.assertIn("2-harris-voice-module", [f["stem"] for f in d["files"]])

    def test_global_flag_after_subcommand(self):
        code, out, _ = self.run_cli("list", "categories", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(out)), 7)

    def test_bad_voice_exits_2(self):
        code, _, err = self.run_cli("explain", "read", "--voices", "MUSE")
        self.assertEqual(code, 2)
        self.assertIn("unknown voice", err)

    def test_over_budget_exits_1(self):
        code, out, _ = self.run_cli("explain", "read", "--max-tokens", "1000")
        self.assertEqual(code, 1)
        self.assertIn("exceeds --max-tokens", out)

    def test_compile_needs_specimen(self):
        code, _, err = self.run_cli("read", "--quick", "--out", str(self.tmp / "none"))
        self.assertEqual(code, 2)
        self.assertIn("no specimen", err)
        self.assertFalse((self.tmp / "none").exists())

    def test_lint(self):
        code, out, _ = self.run_cli("lint")
        self.assertEqual(code, 0)
        self.assertIn("0 errors", out)


DRAFT = """Title: Kitchen, 6 a.m.
Author: the user

The kettle clicks before the light does.
I count the spoons back into the drawer.

Outside the bin lorry takes the week.
"""

TYGER = ROOT / "regression" / "tests" / "R1" / "specimen.txt"


class CompileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.draft = self.tmp / "draft.txt"
        self.draft.write_text(DRAFT, encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def compile(self, specimens=None, **kw):
        plan = plan_for(**kw)
        return build(plan, REG, SNAP, specimens or [], part_size=kw.get("part_size"))

    def test_split_meta(self):
        meta, body = split_meta(DRAFT)
        self.assertEqual(meta, {"title": "Kitchen, 6 a.m.", "author": "the user"})
        self.assertTrue(body.startswith("The kettle"))
        self.assertEqual(split_meta("just text\nno header\n"), ({}, "just text\nno header\n"))
        self.assertEqual(split_meta("Title: x\nno blank line after\n"), ({}, "Title: x\nno blank line after\n"))

    def test_text_only(self):
        bad = self.tmp / "img.png"
        bad.write_bytes(bytes([0x89, 0x50, 0x4E, 0x47, 0, 0xFF]))
        with self.assertRaises(CompileError):
            load_specimen(bad, "specimen", {})
        with self.assertRaises(CompileError):
            load_specimen(self.tmp / "missing.txt", "specimen", {})

    def test_prompt_shape(self):
        sp = load_specimen(TYGER, "specimen", {"title": "The Tyger", "author": "William Blake"})
        b = self.compile([sp], task="quick-read")
        self.assertEqual([n for n, _ in b.parts], ["prompt.md"])
        text = b.parts[0][1]
        order = [text.index(x) for x in ("LOAD SET", "FRAMEWORK FILE 1: 0a-portable", "FRAMEWORK FILE 2: 0c-voice",
                                          "SPECIMEN: The Tyger", "Tyger! Tyger!", "LOAD SET, REPEATED",
                                          "OPERATOR REQUEST", "Quick read.")]
        self.assertEqual(order, sorted(order))
        kernel_row = [f for f in b.manifest["files"] if f["stem"] == "0a-portable-poetics-kernel"][0]
        self.assertEqual(text.count(kernel_row["sha256"][:16]), 2)  # top table and the repeat
        self.assertNotIn("\r", text)
        self.assertIn(f"sha256 {sp.sha256[:16]}", text)
        self.assertEqual(sp.sha256, "f115345237e15c49116904ea7f3bde94ccf6688012c325e0c828132e351777cb")
        self.assertEqual(b.manifest["specimens"][0]["meta"]["author"], "William Blake")
        self.assertEqual(len(b.manifest["files"]), 3)

    def test_fence_longer_than_payload_runs(self):
        sp = Specimen(path="x", text="a ```` b", sha256="0" * 64, meta={"title": "t"})
        text = self.compile([sp], task="quick-read").parts[0][1]
        self.assertIn("`````text\na ```` b\n`````", text)

    def test_workshop_card_defaults(self):
        sp = load_specimen(self.draft, "specimen", {})
        text = self.compile([sp], task="workshop").parts[0][1]
        self.assertIn("Provenance: the user's own draft", text)
        self.assertIn("Copyright:  the user's", text)
        self.assertIn("Length:     3 lines", text)
        report = self.tmp / "r.txt"
        report.write_text("Title: Bridge\n\nPara one.\n\nPara two.\n", encoding="utf-8")
        sp = load_specimen(report, "specimen", {})
        text = self.compile([sp], task="workshop", kind="news report").parts[0][1]
        self.assertIn("Author:     unknown", text)
        self.assertIn("Copyright:  unknown", text)
        self.assertIn("Found by:   the user", text)
        self.assertIn("Length:     2 paragraphs", text)
        self.assertIn("jig as news report", text)

    def test_account_and_corpus_sections(self):
        acct = self.tmp / "a.txt"
        acct.write_text("Author's note: written in one sitting.", encoding="utf-8")
        sps = [load_specimen(self.draft, "specimen", {}), load_specimen(acct, "account", {})]
        text = self.compile(sps, task="datum", account=True).parts[0][1]
        self.assertIn("ACCOUNT: the poet's account", text)
        self.assertLess(text.index("SPECIMEN:"), text.index("ACCOUNT:"))
        self.assertLess(text.index("ACCOUNT:"), text.index("OPERATOR REQUEST"))
        corp = [load_specimen(self.draft, "corpus", {})]
        text = self.compile(corp, task="scan", scan_source="supplied", scan_devices=["caesura"]).parts[0][1]
        self.assertIn("SUPPLIED CORPUS 1 OF 1", text)
        with self.assertRaises(CompileError):
            self.compile([], task="scan", scan_source="supplied", scan_devices=["caesura"])
        self.compile([], task="scan", scan_source="canon", scan_devices=["caesura"])  # canon needs no text

    def test_split_at_file_boundaries(self):
        sp = load_specimen(self.draft, "specimen", {})
        plan = plan_for(task="quick-read")
        b = build(plan, REG, SNAP, [sp], part_size=60_000)
        names = [n for n, _ in b.parts]
        self.assertEqual(names, ["prompt-part1of3.md", "prompt-part2of3.md", "prompt-part3of3.md"])
        joined = "".join(c for _, c in b.parts)
        self.assertEqual(joined.count("FRAMEWORK FILE"), 3)
        for _, c in b.parts:
            self.assertTrue(c.startswith("<!-- dr: part"))
        self.assertEqual(b.manifest["parts"][0]["sha256"], b.manifest["parts"][0]["sha256"])

    def test_refuses_bad_plan(self):
        sp = load_specimen(self.draft, "specimen", {})
        plan = plan_for(task="sidecar", max_tokens=1000)
        with self.assertRaises(CompileError):
            build(plan, REG, SNAP, [sp])

    def test_deterministic_output(self):
        sp = load_specimen(self.draft, "specimen", {})
        a = self.compile([sp], task="quick-read").manifest["parts"][0]["sha256"]
        b = self.compile([sp], task="quick-read").manifest["parts"][0]["sha256"]
        self.assertEqual(a, b)

    def test_write(self):
        sp = load_specimen(self.draft, "specimen", {})
        b = self.compile([sp], task="quick-read")
        written = write(b, self.tmp / "out")
        self.assertEqual([p.name for p in written], ["prompt.md", "build-manifest.json"])
        m = json.loads((self.tmp / "out" / "build-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(m["request_line"], "Quick read.")
        self.assertEqual(m["generator_version"], cli.__version__)


class CliCompileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "draft.txt").write_text(DRAFT, encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["--framework", str(ROOT), *argv])
        return code, out.getvalue(), err.getvalue()

    def _suite(self, body):
        p = self.tmp / "suite.txt"
        p.write_text(body, encoding="utf-8")
        return ["--run", "s", "--runs-dir", str(self.tmp / "runs"), "--specimen", str(p)]

    def test_title_count_reports_all_present(self):
        args = self._suite("Dawn\n\none\n\n\nNight\n\ntwo\n")
        code, out, err = self.run_cli("read", "--quick", *args, "--split-on", "--split-titles")
        self.assertEqual(code, 0, err)
        self.assertIn("cards: 2 of 2 pieces carry a title (2 lifted from first lines)", out)
        self.assertNotIn("has none", out)

    def test_title_count_warns_when_no_blank_line_follows(self):
        args = self._suite("Dawn\none\n\n\nNight\ntwo\n")
        code, out, err = self.run_cli("read", "--quick", *args, "--split-on", "--split-titles")
        self.assertEqual(code, 0, err)
        self.assertIn("cards: 0 of 2 pieces carry a title", out)
        self.assertIn('will read "specimen-1"', out)
        self.assertIn("followed by a blank line", out)

    def test_title_count_points_at_the_flag_when_it_was_not_given(self):
        args = self._suite("Dawn\n\none\n\n\nNight\n\ntwo\n")
        code, out, err = self.run_cli("read", "--quick", *args, "--split-on")
        self.assertEqual(code, 0, err)
        self.assertIn("cards: 0 of 2 pieces carry a title", out)
        self.assertIn("--split-titles lifts", out)

    def test_a_hand_carded_piece_counts_as_titled(self):
        args = self._suite("Title: Given\n\none\n\n\nNight\n\ntwo\n")
        code, out, err = self.run_cli("read", "--quick", *args, "--split-on", "--split-titles")
        self.assertEqual(code, 0, err)
        self.assertIn("cards: 2 of 2 pieces carry a title", out)

    def test_no_title_line_without_splitting(self):
        code, out, err = self.run_cli("read", "--quick", "--run", "plain",
                                      "--runs-dir", str(self.tmp / "runs"),
                                      "--specimen", str(self.tmp / "draft.txt"))
        self.assertEqual(code, 0, err)
        self.assertNotIn("titles:", out)

    def test_end_to_end(self):
        code, out, err = self.run_cli("read", "--quick", "--specimen", str(self.tmp / "draft.txt"),
                                      "--copyright", "the user's", "--out", str(self.tmp / "run"))
        self.assertEqual(code, 0, err)
        self.assertIn("Wrote 2 files", out)
        prompt = (self.tmp / "run" / "prompt.md").read_text(encoding="utf-8")
        self.assertRegex(prompt, r"Source status: +the user's")
        self.assertTrue(prompt.rstrip().endswith("Quick read."))

    def test_author_collision_warning_in_output(self):
        code, out, _ = self.run_cli("workshop", "--specimen", str(self.tmp / "draft.txt"), "--author", "Steve Kowit",
                                    "--out", str(self.tmp / "run"))
        self.assertEqual(code, 0)
        self.assertIn("calibrates TARE, JIG", out)

    def test_over_budget_writes_nothing(self):
        code, _, err = self.run_cli("read", "--specimen", str(self.tmp / "draft.txt"), "--max-tokens", "1000",
                                    "--out", str(self.tmp / "run"))
        self.assertEqual(code, 1)
        self.assertIn("Nothing written", err)
        self.assertFalse((self.tmp / "run").exists())

    def test_a_label_without_a_run_is_refused(self):
        dest = self.tmp / "one-off"
        argv = ["read", "--quick", "--specimen", str(self.tmp / "draft.txt"), "--out", str(dest)]
        code, _, err = self.run_cli(*argv, "--label", "whole")
        self.assertEqual(code, 2)
        self.assertIn("--label names a folder inside a run, so it needs --run", err)
        self.assertFalse(dest.exists())
        self.assertEqual(self.run_cli(*argv)[0], 0)

    def test_multi_specimen_metadata_conflict(self):
        code, _, err = self.run_cli("read", "--quick", "--specimen", str(self.tmp / "draft.txt"),
                                    "--specimen", str(TYGER), "--title", "x", "--out", str(self.tmp / "run"))
        self.assertEqual(code, 2)
        self.assertIn("header block", err)


class BlindTests(unittest.TestCase):
    CARD = ("Title: Plain Title\nAuthor: Ada Quillfeather\nDate: 1987\nEdition: Hidden Book\n"
            "Provenance: published in Hidden Book\nCopyright: Copyright \u00a9 1987 by Ada Quillfeather\n\n")
    POEM = "a line of verse\nand another\n"

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_cli(self, *argv, card=None, poem=None):
        spec = self.tmp / "quillfeather-secret.txt"
        spec.write_text((self.CARD if card is None else card) + (poem or self.POEM), encoding="utf-8")
        dest = self.tmp / "out"
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = cli.main(["--framework", str(ROOT), argv[0], "--specimen", str(spec), *argv[1:],
                                 "--out", str(dest)])
            except SystemExit as exc:
                code = exc.code
        prompt = (dest / "prompt.md").read_text(encoding="utf-8") if code == 0 else ""
        return code, prompt[prompt.rfind("SPECIMEN: "):], out.getvalue() + err.getvalue()

    def test_blind_hides_everything_that_names_the_poet(self):
        for argv in (("read", "--quick"), ("read",), ("workshop",), ("extract",)):
            code, tail, _ = self.run_cli(*argv, "--blind")
            self.assertEqual(code, 0, argv)
            for name in ("Quillfeather", "quillfeather", "Hidden Book", "1987"):
                self.assertNotIn(name, tail, argv)
            self.assertIn("SPECIMEN: Plain Title", tail)
            self.assertRegex(tail, r"Author: +withheld by the operator")
            self.assertRegex(tail, r"(Copyright|Source status): +in copyright")
            self.assertRegex(tail, r"(?i)read blind")

    def test_blind_all_hides_the_title_too(self):
        for argv in (("read", "--quick"), ("workshop",)):
            _, tail, _ = self.run_cli(*argv, "--blind", "all")
            self.assertNotIn("Plain Title", tail)
            self.assertIn("SPECIMEN: withheld", tail)
            self.assertRegex(tail, r"(?i)read blind, title withheld")

    def test_an_open_prompt_is_unchanged(self):
        _, tail, _ = self.run_cli("workshop")
        self.assertIn("Ada Quillfeather", tail)
        self.assertNotIn("withheld by the operator", tail)

    def test_the_manifest_keeps_the_real_card(self):
        self.run_cli("workshop", "--blind", "all")
        m = json.loads((self.tmp / "out" / "build-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(m["specimens"][0]["meta"]["author"], "Ada Quillfeather")
        self.assertEqual(m["request"]["blind"], "all")

    def test_a_file_name_is_no_title(self):
        _, tail, _ = self.run_cli("workshop", "--blind", card="")
        self.assertIn("SPECIMEN: not given", tail)
        self.assertNotIn("quillfeather", tail)

    def test_an_uncarded_poem_is_not_called_the_users(self):
        _, tail, _ = self.run_cli("workshop", "--blind", card="")
        self.assertNotIn("the user", tail[:tail.index("LOAD SET")])
        self.assertRegex(tail, r"Copyright: +in copyright")

    def test_copyright_status_survives_without_the_name(self):
        for value, shown in (("public domain", "public domain"), ("the user's", "in copyright"),
                             ("unknown", "unknown"), ("Hidden House, Ltd.", "unknown")):
            _, tail, _ = self.run_cli("workshop", "--blind", card=f"Author: A B\nCopyright: {value}\n\n")
            self.assertRegex(tail, rf"Copyright: +{shown}\n")

    def test_leaks_in_the_text_are_warned(self):
        _, _, said = self.run_cli("workshop", "--blind", poem="by ADA QUILLFEATHER\n\na line\n")
        self.assertIn("the author (Ada Quillfeather) may still show, at line 1", said)
        _, _, said = self.run_cli("workshop", "--blind", "--ask", "Is this good Quillfeather?")
        self.assertIn("is named in --ask", said)
        titled = "Plain Title\n\na line\n"
        self.assertIn("the title (Plain Title)", self.run_cli("workshop", "--blind", "all", poem=titled)[2])
        self.assertNotIn("the title (", self.run_cli("workshop", "--blind", poem=titled)[2])
        self.assertNotIn("--blind:", self.run_cli("workshop", "--blind")[2])

    def test_a_poem_the_catalog_names_is_warned(self):
        card = "Title: After Apple-Picking\nAuthor: Robert Frost\n\n"
        said = self.run_cli("workshop", "--blind", card=card)[2]
        self.assertRegex(said, r"framework files in this prompt name the author \(Robert Frost\): .*12-confinement")
        self.assertNotIn("framework files in this prompt", self.run_cli("workshop", card=card)[2])

    def test_a_blind_calibration_author_cannot_stand_down(self):
        card = "Author: Steve Kowit\n\n"
        self.assertIn("nothing will stand down", self.run_cli("workshop", "--blind", card=card)[2])
        self.assertIn("expect a jurisdiction stand-down", self.run_cli("workshop", card=card)[2])

    def test_refusals(self):
        note = self.tmp / "note.txt"
        note.write_text("the poet says", encoding="utf-8")
        for argv in (("read", "--datum", "--blind"), ("read", "--blind", "--account", str(note))):
            code, _, said = self.run_cli(*argv)
            self.assertEqual(code, 2, argv)
            self.assertIn("DATUM", said)
        with self.assertRaises(RegistryError):
            normalize(Request(task="scan", scan_source="canon", scan_devices=["x"], blind="card"), REG)
        self.assertEqual(self.run_cli("read", "--blind", "title")[0], 2)


class RewriteWholeTests(unittest.TestCase):
    def lines(self, **kw):
        return render_request_line(normalize(Request(task="workshop", rewrite_whole=True, **kw), REG), REG).split("\n")

    WHOLE = "rewrite the whole poem, one section at a time"

    def test_one_trial_or_none(self):
        self.assertEqual(self.lines(), ["workshop this specimen", self.WHOLE])
        self.assertEqual(self.lines(rewrites=True), ["workshop this specimen", self.WHOLE])
        self.assertEqual(self.lines(rewrite_under=["found inscription"]),
                         ["workshop this specimen", "rewrite under found inscription", self.WHOLE])
        self.assertEqual(self.lines(rewrite_at=["tempo:slow"]),
                         ["workshop this specimen", "rewrite at tempo: slow", self.WHOLE])
        self.assertIn("rewrite the whole text, one section at a time", self.lines(kind="news report"))

    def test_two_trials_are_refused(self):
        for kw in ({"rewrite_under": ["a", "b"]}, {"rewrite_under": ["a"], "dial_trial": ""},
                   {"rewrites": True, "dial_trial": ""}, {"rewrite_at": ["tempo:slow", "certainty:unsure"]},
                   {"rewrites": False}):
            with self.assertRaises(RegistryError, msg=str(kw)):
                self.lines(**kw)

    def test_a_dial_loads_the_dial_file(self):
        self.assertIn("13-speaker-dials", plan_for(task="workshop", rewrite_whole=True, rewrite_at=["tempo:slow"]).stems())
        self.assertNotIn("13-speaker-dials", plan_for(task="workshop", rewrite_whole=True).stems())

    def test_the_framework_answers_both_requests(self):
        shop, kernel = (SNAP.require(s).read_text() for s in ("3a-workshop", "0a-portable-poetics-kernel"))
        self.assertIn("### Whole Rewrite", shop)
        self.assertIn("rewrite the whole poem", shop)
        self.assertIn("## Blind Reading", kernel)
        self.assertIn("`withheld by the operator`", kernel)

    def test_an_older_framework_is_refused(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            for f in ROOT.glob("*.md"):
                if not f.name.startswith("3a-workshop"):
                    shutil.copy(f, d / f.name)
            (d / "3a-workshop-v0_7_4.md").write_text("# JIG WORKSHOP MODE\nVersion: 0.7.4\n", encoding="utf-8")
            req = normalize(Request(task="workshop", rewrite_whole=True), REG)
            errors = resolve(req, REG, load_snapshot(d, REG), "").errors
            self.assertTrue(any("--rewrite-whole needs 3a-workshop 0.7.5" in e for e in errors), errors)


REG_DIR = ROOT / "regression"


class RegressTests(unittest.TestCase):
    def test_every_case_loads(self):
        for d in sorted((REG_DIR / "tests").iterdir()):
            case = load_case(REG_DIR, d.name, REG, SNAP)
            self.assertTrue(case.ok, (d.name, case.plan.errors, case.expect_errors))

    def test_fault_injection_cases(self):
        c = load_case(REG_DIR, "R10-D", REG, SNAP)
        self.assertEqual(c.plan.withheld, ["2-harris-voice-module"])
        self.assertNotIn("2-harris-voice-module", c.plan.stems())
        self.assertIn("1-rother-voice-module", c.plan.stems())
        c = load_case(REG_DIR, "R10-C", REG, SNAP)
        self.assertNotIn("11-provenance-grading-extension", c.plan.stems())
        self.assertIn("2-harris-voice-module", c.plan.stems())

    def test_r9_is_a_text_canon_scan(self):
        c = load_case(REG_DIR, "R9", REG, SNAP)
        self.assertIsNone(c.specimen)
        self.assertEqual(c.request_line, "Scan canon A for apostrophe")
        self.assertEqual(set(c.plan.stems()), {"0-poetics-boot-hollow", "0a-portable-poetics-kernel",
                                              "0c-voice-designations", "7-device-inventory-extended"})
        self.assertFalse((REG_DIR / "tests" / "R9" / "specimen.png").exists())

    def test_voice_and_mode_coverage(self):
        """Every voice and both modes are loaded by at least one case."""
        loaded = set()
        for d in sorted((REG_DIR / "tests").iterdir()):
            if (d / "manifest.json").is_file():
                loaded |= set(load_case(REG_DIR, d.name, REG, SNAP).plan.stems())
        for v in REG.voices.values():
            self.assertIn(v["module"], loaded, v["module"])
        self.assertIn(REG.modes["VISE"]["module"], loaded)

    def test_r11_account(self):
        c = load_case(REG_DIR, "R11", REG, SNAP)
        self.assertIsNotNone(c.account)
        self.assertEqual(c.account.sha256, c.manifest["account"]["sha256"])
        self.assertEqual(c.specimen.sha256, load_case(REG_DIR, "R7", REG, SNAP).specimen.sha256)
        self.assertIn("5-hersh-voice-module", c.plan.stems())
        self.assertNotIn("7-device-inventory-extended", c.plan.stems())
        _, prompts, man = compile_cases(["R11"], REG_DIR, REG, SNAP)
        r = prompts["reader-prompt.md"]
        self.assertIn("R11: ACCOUNT: The Philosophy of Composition", r)
        self.assertIn("Charles Dickens, in a note now lying before me", r)
        self.assertLess(r.index("R11: SPECIMEN:"), r.index("R11: ACCOUNT:"))
        self.assertLess(r.index("R11: ACCOUNT:"), r.index("R11: LOAD SET, REPEATED"))
        self.assertEqual(man["cases"]["R11"]["account_sha256"], c.account.sha256)
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / "regression"
            shutil.copytree(REG_DIR, d)
            (d / "tests" / "R11" / "account.txt").write_text("tampered", encoding="utf-8")
            with self.assertRaises(RegressionError):
                load_case(d, "R11", REG, SNAP)

    def test_specimen_pin(self):
        c = load_case(REG_DIR, "R1", REG, SNAP)
        self.assertEqual(c.specimen.sha256, c.manifest["specimen"]["sha256"])
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / "regression"
            shutil.copytree(REG_DIR, d)
            (d / "tests" / "R1" / "specimen.txt").write_text("tampered", encoding="utf-8")
            with self.assertRaises(RegressionError) as cm:
                load_case(d, "R1", REG, SNAP)
            self.assertIn("frozen", str(cm.exception))

    def test_expect_gate(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / "regression"
            shutil.copytree(REG_DIR, d)
            mp = d / "tests" / "R2" / "manifest.json"
            m = json.loads(mp.read_text(encoding="utf-8"))
            m["request"]["withhold"] = ["7-device-inventory-extended"]
            mp.write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
            c = load_case(d, "R2", REG, SNAP)
            self.assertFalse(c.ok)
            self.assertTrue(any("expected 7-device-inventory-extended loaded" in e for e in c.expect_errors))
            with self.assertRaises(RegressionError):
                compile_cases(["R2"], d, REG, SNAP)

    def test_reader_manifest_hides_scoring(self):
        c = load_case(REG_DIR, "R1", REG, SNAP)
        rm = reader_manifest(c.manifest)
        self.assertIn("request", rm)
        self.assertNotIn("scoring", rm)
        self.assertNotIn("target_model", rm)
        self.assertNotIn("expect", rm)

    def test_reader_prompt(self):
        cases, prompts, man = compile_cases(["R10-A"], REG_DIR, REG, SNAP)
        self.assertEqual(sorted(prompts), ["reader-prompt.md"])
        r = prompts["reader-prompt.md"]
        self.assertIn("R10-A: WITHHELD FILES", r)
        self.assertIn("- `0c-voice-designations`", r)
        self.assertIn("R10-A: LOAD SET, REPEATED", r)
        self.assertIn("Withheld from this condition: `0c-voice-designations`", r)
        self.assertLess(r.index("R10-A: LOAD SET, REPEATED"), r.index("R10-A: OPERATOR REQUEST"))
        self.assertNotIn("FRAMEWORK FILE 2: 0c-voice-designations", r)
        self.assertIn("R10-A: SPECIMEN: The Tyger", r)
        self.assertIn("R10-A: OPERATOR REQUEST", r)
        self.assertNotIn("\r", r)
        # the reader never receives the control documents or any scoring material
        self.assertNotIn("CANONICAL REGRESSION SUITE", r)
        self.assertNotIn("CANONICAL PROMPT REGIME", r)
        self.assertNotIn("scoring", r.split("R10-A: LOAD SET")[0].split("CONDITION MANIFEST")[1])
        self.assertEqual(man["cases"]["R10-A"]["withheld"], ["0c-voice-designations"])
        self.assertEqual(man["multi_case_context_warning"], "Single-case prompt: no cross-case context exposure.")

    def test_no_grader_artifacts(self):
        """The compiler emits one role. Nothing names a grader or a handoff."""
        _, prompts, man = compile_cases(["R1"], REG_DIR, REG, SNAP)
        self.assertEqual(list(prompts), ["reader-prompt.md"])
        self.assertNotIn("handoff_slots", man)
        self.assertEqual(list(man["prompt_sha256"]), ["reader-prompt.md"])
        low = prompts["reader-prompt.md"].lower()
        for word in ("evaluator", "adjudicator", "[paste"):
            self.assertNotIn(word, low)

    def test_multi_case_and_determinism(self):
        _, p1, m1 = compile_cases(["R1", "R3"], REG_DIR, REG, SNAP)
        _, p2, m2 = compile_cases(["R1", "R3"], REG_DIR, REG, SNAP)
        self.assertEqual(m1["prompt_sha256"], m2["prompt_sha256"])
        self.assertIn("more than one case", p1["reader-prompt.md"])
        with self.assertRaises(RegressionError):
            compile_cases(["R1", "R1"], REG_DIR, REG, SNAP)
        with self.assertRaises(RegressionError):
            compile_cases(["R99"], REG_DIR, REG, SNAP)

    def test_write(self):
        with tempfile.TemporaryDirectory() as td:
            _, prompts, man = compile_cases(["R9"], REG_DIR, REG, SNAP)
            written = write_regression(Path(td), prompts, man)
            self.assertEqual([p.name for p in written],
                             ["reader-prompt.md", "build-manifest.json"])

    def test_cli_regress(self):
        out, err = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as td:
            with redirect_stdout(out), redirect_stderr(err):
                code = cli.main(["--framework", str(ROOT), "regress", "--cases", "R9", "--out", td])
            self.assertEqual(code, 0, err.getvalue())
            self.assertIn("Scan canon A for apostrophe", out.getvalue())
            with redirect_stdout(out), redirect_stderr(err):
                code = cli.main(["--framework", str(ROOT), "regress", "--explain", "--cases", "R10-B"])
            self.assertEqual(code, 0)
            self.assertIn("Withheld (fault injection): 7-device-inventory-extended", out.getvalue())


class GoldenTests(unittest.TestCase):
    """Pinned load sets. A change here is a change to what a task or a case loads;
    review it, then run tests/update_golden.py."""

    def setUp(self):
        self.golden = json.loads((ROOT / "tests" / "golden.json").read_text(encoding="utf-8"))

    def test_task_load_sets(self):
        sys.path.insert(0, str(ROOT / "tests"))
        from update_golden import TASK_PROBES
        for name, kw in TASK_PROBES.items():
            req = normalize(Request(task=name, **kw), REG)
            line = render_request_line(req, REG)
            plan = resolve(req, REG, SNAP, line)
            self.assertEqual({"request_line": line, "stems": plan.stems()}, self.golden["tasks"][name], name)

    def test_regression_case_load_sets(self):
        seen = set()
        for d in sorted((REG_DIR / "tests").iterdir()):
            if not (d / "manifest.json").is_file():
                continue
            c = load_case(REG_DIR, d.name, REG, SNAP)
            seen.add(c.id)
            self.assertEqual({"request_line": c.request_line, "stems": c.plan.stems(), "withheld": c.plan.withheld},
                             self.golden["regression_cases"][c.id], c.id)
        self.assertEqual(seen, set(self.golden["regression_cases"]))


class DriftTests(unittest.TestCase):
    def test_readme_agrees_with_disk_and_registry(self):
        findings = [f for f in lint(REG, SNAP) if f.check == "readme"]
        self.assertEqual(findings, [], [str(f) for f in findings])

    def test_readme_check_fires(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            for f in ROOT.glob("*.md"):
                shutil.copy(f, d / f.name)
            t = (d / "README.md").read_text(encoding="utf-8")
            t = t.replace("| `0c-voice-designations` | 0.8 |", "| `0c-voice-designations` | 0.6 |")
            t = t.replace("| Quick reading | `0a`, `0c` |", "| Quick reading | `0a`, `0c`, `7` |")
            (d / "README.md").write_text(t, encoding="utf-8")
            msgs = [f.message for f in lint(REG, load_snapshot(d, REG)) if f.check == "readme"]
            self.assertTrue(any("0c-voice-designations at 0.6" in m for m in msgs), msgs)
            self.assertTrue(any("task 'Quick reading'" in m for m in msgs), msgs)

    def test_registry_schema(self):
        raw = REG.raw
        for stem, spec in raw["modules"].items():
            self.assertIn("type", spec, stem)
            self.assertIn("load_step", spec, stem)
            self.assertIn("loadable", spec, stem)
            if spec["type"] == "plugin":
                self.assertIn("handle", spec, stem)
                self.assertEqual(spec["load_step"], 7, stem)
            if spec["type"] == "voice":
                self.assertIn("designation", spec, stem)
                self.assertIn("0c-voice-designations", spec.get("requires", []), stem)
        for t in REG.tasks.values():
            for stem in t.modules:
                self.assertTrue(REG.modules[stem].loadable, (t.name, stem))
        self.assertEqual(set(REG.voices), {"ASSAY", "PLUMB", "TARE", "RETICLE", "DATUM"})
        self.assertEqual(set(REG.modes), {"VISE", "JIG"})

    def test_sources_parse_as_python39(self):
        for f in list((ROOT / "dr").glob("*.py")) + list((ROOT / "tests").glob("*.py")) \
                + [ROOT / "regression" / "generate_prompts.py"]:
            ast.parse(f.read_text(encoding="utf-8"), filename=str(f), feature_version=(3, 9))


class RobustnessTests(unittest.TestCase):
    def test_help_renders_for_every_subcommand(self):
        for argv in (["--help"], ["read", "--help"], ["workshop", "--help"], ["scan", "--help"],
                     ["extract", "--help"], ["explain", "read", "--help"], ["list", "--help"],
                     ["lint", "--help"], ["regress", "--help"]):
            out = io.StringIO()
            with redirect_stdout(out), self.assertRaises(SystemExit) as cm:
                cli.main(argv)
            self.assertEqual(cm.exception.code, 0, argv)
            self.assertIn("usage:", out.getvalue())

    def test_non_ascii_round_trip(self):
        text = "Title: Bánh trôi nước\nAuthor: Hồ Xuân Hương\n\nThân em vừa trắng lại vừa tròn\n"
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "sp.txt"
            f.write_text(text, encoding="utf-8")
            sp = load_specimen(f, "specimen", {})
            self.assertEqual(sp.meta["author"], "Hồ Xuân Hương")
            b = build(plan_for(task="quick-read"), REG, SNAP, [sp])
            prompt = b.parts[0][1]
            self.assertIn("Thân em vừa trắng lại vừa tròn", prompt)
            self.assertRegex(prompt, r"Author: +Hồ Xuân Hương")
            written = write(b, Path(td) / "out")
            self.assertIn("Hồ Xuân Hương", written[0].read_text(encoding="utf-8"))

    def test_catalog_text_keeps_diacritics(self):
        self.assertTrue(any("Nôm" in d["definition"] or "Nôm" in d["device"] for d in catalog.devices(SNAP)))

    def test_fence_escaping_at_every_run_length(self):
        from dr.compile import fence
        for n in range(1, 8):
            payload = "a " + "`" * n + " b"
            out = fence(payload)
            opener = out.split("\n", 1)[0]
            ticks = len(opener) - len(opener.lstrip("`"))
            self.assertGreater(ticks, n)
            self.assertTrue(out.rstrip().endswith("`" * ticks))

    def test_shim_forwards_to_regress(self):
        with tempfile.TemporaryDirectory() as td:
            r = subprocess.run([sys.executable, str(ROOT / "regression" / "generate_prompts.py"),
                                "--cases", "R9", "--out", td, "--framework", str(ROOT)],
                               capture_output=True, text=True, cwd=td)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((Path(td) / "reader-prompt.md").is_file())

    def test_explain_matches_compile(self):
        """The plan explain prints is the plan compile embeds."""
        out = io.StringIO()
        with redirect_stdout(out):
            cli.main(["--framework", str(ROOT), "explain", "workshop", "--dial-trial", "--json"])
        explained = [f["stem"] for f in json.loads(out.getvalue())["files"]]
        plan = plan_for(task="workshop", dial_trial="")
        self.assertEqual(explained, plan.stems())



class RunDirTests(unittest.TestCase):
    """The run-directory convention. Nothing here compiles, calls a model, or needs a network."""

    def _prep(self, td, name="couriers", task="read", label=None, text="a poem\n",
              header="", force=False):
        return prepare(name, task, label, Path(td), None if text is None else [text],
                       header, force)

    def test_creates_run_and_cards_the_specimen(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._prep(td, header="Title: X\nAuthor: Y\n\n")
            self.assertTrue(run.created)
            self.assertTrue(run.dir.name.endswith("-couriers"))
            self.assertEqual(run.out.name, "read")
            self.assertEqual(run.specimen.read_text(encoding="utf-8"),
                             "Title: X\nAuthor: Y\n\na poem\n")

    def test_a_supplied_header_is_not_doubled(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._prep(td, text="Title: Already\n\na poem\n", header="Title: Flag\n\n")
            self.assertEqual(run.specimen.read_text(encoding="utf-8"),
                             "Title: Already\n\na poem\n")

    def test_found_by_slug_not_date(self):
        with tempfile.TemporaryDirectory() as td:
            old = Path(td) / "2020-01-01-couriers"
            old.mkdir()
            (old / "specimen.txt").write_text("a poem\n", encoding="utf-8")
            run = prepare("couriers", "workshop", None, Path(td), None, "", False)
            self.assertEqual(run.dir, old)
            self.assertFalse(run.created)

    def test_a_run_is_named_three_ways(self):
        with tempfile.TemporaryDirectory() as td:
            first = self._prep(td)
            folder = first.dir.name
            for name in ("couriers", "Couriers", folder, str(first.dir), str(first.dir) + os.sep,
                         first.dir.as_posix() + "/"):
                with self.subTest(name=name):
                    run = prepare(name, "workshop", None, Path(td), None, "", False)
                    self.assertEqual(run.dir, first.dir)
                    self.assertFalse(run.created)
            self.assertEqual([p.name for p in Path(td).iterdir()], [folder])

    def test_a_dated_name_reaches_the_older_of_two(self):
        with tempfile.TemporaryDirectory() as td:
            for day in ("2020-01-01", "2021-01-01"):
                (Path(td) / f"{day}-swan").mkdir()
                (Path(td) / f"{day}-swan" / "specimen.txt").write_text("a\n", encoding="utf-8")
            def found(name):
                return prepare(name, "read", None, Path(td), None, "", True).dir.name
            self.assertEqual(found("swan"), "2021-01-01-swan")
            self.assertEqual(found("2020-01-01-swan"), "2020-01-01-swan")

    def test_a_dated_name_that_is_not_there_makes_no_second_date(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(RunDirError):
                self._prep(td, name="2020-01-01-swan", text=None)
            self.assertEqual(list(Path(td).iterdir()), [])
            self.assertEqual(self._prep(td, name="2020-01-01-swan").dir.name, "2020-01-01-swan")

    def test_a_path_to_a_run_kept_elsewhere_is_refused(self):
        with tempfile.TemporaryDirectory() as td:
            other = Path(td) / "archive" / "2020-01-01-swan"
            other.mkdir(parents=True)
            with self.assertRaises(RunDirError) as caught:
                prepare(str(other), "read", None, Path(td) / "runs", ["a\n"], "", False)
            self.assertIn("--runs-dir", str(caught.exception))
            self.assertFalse((Path(td) / "runs").exists())

    def test_verify_takes_the_same_names(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._prep(td)
            reply = run.out / "output.md"
            reply.write_text("a reading\n", encoding="utf-8")
            for name, code in (("couriers", 0), (run.dir.name, 0), (str(run.dir), 0), ("nope", 2)):
                with self.subTest(name=name), redirect_stdout(io.StringIO()), \
                        redirect_stderr(io.StringIO()):
                    self.assertEqual(cli.main(["--framework", str(ROOT), "verify", str(reply),
                                               "--run", name, "--runs-dir", td]), code)

    def test_second_compile_reuses_the_specimen(self):
        with tempfile.TemporaryDirectory() as td:
            first = self._prep(td)
            run = prepare("couriers", "workshop", None, Path(td), None, "", False)
            self.assertEqual(run.out.name, "workshop")
            self.assertEqual(run.specimen, first.specimen)

    def test_label_puts_a_variant_beside_it(self):
        with tempfile.TemporaryDirectory() as td:
            self._prep(td)
            run = prepare("couriers", "read", "vise", Path(td), None, "", False)
            self.assertEqual(run.out.name, "read-vise")

    def test_refuses_to_replace_the_specimen(self):
        with tempfile.TemporaryDirectory() as td:
            self._prep(td, text="a poem\n")
            with self.assertRaises(RunDirError):
                self._prep(td, task="workshop", text="a different poem\n")
            run = self._prep(td, task="workshop", text="a different poem\n", force=True)
            self.assertEqual(run.specimen.read_text(encoding="utf-8"), "a different poem\n")

    def test_identical_specimen_resupplied_is_not_an_error(self):
        with tempfile.TemporaryDirectory() as td:
            self._prep(td, text="a poem\n")
            run = self._prep(td, task="workshop", text="a poem\n")
            self.assertEqual(run.out.name, "workshop")

    def test_a_windows_specimen_is_saved_with_bare_newlines(self):
        """Through the command, because the carriage returns came in where the file is read."""
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "poem.txt"
            src.write_bytes("Title: T\r\n\r\na line\r\n\r\nanother\r\n".encode("utf-8"))
            argv = ["--framework", str(ROOT), "read", "--run", "x", "--runs-dir", td,
                    "--specimen", str(src)]
            with redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main(argv), 0)
                run = next(Path(td).glob("*-x"))
                saved = (run / "specimen.txt").read_bytes()
                # The same file again is the same text, so a second compile is not refused.
                self.assertEqual(cli.main(argv + ["--label", "again"]), 0)
            self.assertEqual(saved, b"Title: T\nKind: poem\n\na line\n\nanother\n")
            self.assertNotIn(b"\r", (run / "read" / "prompt.md").read_bytes())

    def test_line_endings_do_not_change_the_hash(self):
        with tempfile.TemporaryDirectory() as td:
            a, b = Path(td) / "a.txt", Path(td) / "b.txt"
            a.write_bytes(b"one\ntwo\n")
            b.write_bytes(b"one\r\ntwo\r\n")
            self.assertEqual(load_specimen(a, "specimen", {}).sha256,
                             load_specimen(b, "specimen", {}).sha256)

    def test_refuses_to_overwrite_a_compile(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._prep(td)
            (run.out / "prompt.md").write_text("x", encoding="utf-8")
            with self.assertRaises(RunDirError):
                self._prep(td)
            self._prep(td, force=True)

    def test_a_refused_run_leaves_nothing_behind(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(RunDirError):
                prepare("neverseen", "read", None, Path(td), None, "", False)
            self.assertEqual(list(Path(td).iterdir()), [])

    def test_compiles_in_lists_only_finished_compiles(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._prep(td)
            self.assertEqual(compiles_in(run.dir), [])
            (run.out / "build-manifest.json").write_text("{}", encoding="utf-8")
            self.assertEqual(compiles_in(run.dir), ["read"])

    def test_split_on_blank_runs(self):
        text = "one\nline\n\n\ntwo\nline\n\n\n\nthree\n"
        self.assertEqual(split_specimens(text, "blank", False),
                         ["one\nline", "two\nline", "three"])

    def test_single_blank_line_is_a_stanza_break_not_a_split(self):
        text = "stanza one\nline\n\nstanza two\nline\n"
        self.assertEqual(split_specimens(text, "blank", False), ["stanza one\nline\n\nstanza two\nline"])

    def test_split_on_a_separator_line(self):
        text = "one\n---\ntwo\n---\nthree\n"
        self.assertEqual(split_specimens(text, "---", False), ["one", "two", "three"])

    def test_separator_is_matched_stripped_and_consumed(self):
        text = "one\n   ---  \ntwo\n"
        self.assertEqual(split_specimens(text, "---", False), ["one", "two"])

    def test_empty_pieces_are_dropped(self):
        self.assertEqual(split_specimens("one\n---\n\n---\ntwo\n", "---", False), ["one", "two"])

    def test_split_titles_lifts_a_first_line_followed_by_a_blank(self):
        text = "Dawn Song\n\nthe poem\nmore\n\n\nNight Song\n\nthe other\nmore\n"
        got = split_specimens(text, "blank", True)
        self.assertEqual(got[0], "Title: Dawn Song\n\nthe poem\nmore")
        self.assertEqual(got[1], "Title: Night Song\n\nthe other\nmore")

    def test_split_titles_leaves_a_chunk_with_no_blank_second_line_alone(self):
        text = "just\nlines\nhere\n"
        self.assertEqual(split_specimens(text, "blank", True), ["just\nlines\nhere"])

    def test_split_titles_does_not_double_an_existing_header(self):
        text = "Title: Given\n\nthe poem\n"
        self.assertEqual(split_specimens(text, "blank", True), ["Title: Given\n\nthe poem"])

    def test_split_refuses_when_nothing_comes_out(self):
        with self.assertRaises(RunDirError):
            split_specimens("\n\n\n", "blank", False)

    def test_several_specimens_are_numbered_and_one_is_not(self):
        self.assertEqual(specimen_names(1), ["specimen.txt"])
        self.assertEqual(specimen_names(3),
                         ["specimen-1.txt", "specimen-2.txt", "specimen-3.txt"])

    def test_run_places_several_and_reuses_them(self):
        with tempfile.TemporaryDirectory() as td:
            run = prepare("suite", "read", None, Path(td), ["a\n", "b\n", "c\n"], "", False)
            self.assertEqual([p.name for p in run.specimens],
                             ["specimen-1.txt", "specimen-2.txt", "specimen-3.txt"])
            again = prepare("suite", "workshop", None, Path(td), None, "", False)
            self.assertEqual(run.specimens, again.specimens)

    def test_changing_the_specimen_count_is_refused(self):
        with tempfile.TemporaryDirectory() as td:
            prepare("suite", "read", None, Path(td), ["a\n", "b\n"], "", False)
            with self.assertRaises(RunDirError):
                prepare("suite", "workshop", None, Path(td), ["a\n"], "", False)

    def test_flags_merge_into_each_split_piece(self):
        with tempfile.TemporaryDirectory() as td:
            header = "Author: Anne Carson\nEdition: Autobiography of Red\n\n"
            pieces = split_specimens("I\n\none\n\n\nII\n\ntwo\n", "blank", True)
            run = prepare("ded", "read", None, Path(td), pieces, header, False)
            first = run.specimens[0].read_text(encoding="utf-8")
            self.assertTrue(first.startswith("Title: I\n"))
            self.assertIn("Author: Anne Carson", first)
            self.assertIn("Edition: Autobiography of Red", first)
            self.assertTrue(first.endswith("\n\none\n"))

    def test_a_piece_key_beats_the_shared_flag(self):
        with tempfile.TemporaryDirectory() as td:
            run = prepare("x", "read", None, Path(td),
                          ["Title: Own\nAuthor: Piece\n\nbody\n"],
                          "Title: Flag\nAuthor: Shared\nEdition: E\n\n", False)
            got = run.specimens[0].read_text(encoding="utf-8")
            self.assertIn("Title: Own", got)
            self.assertIn("Author: Piece", got)
            self.assertNotIn("Shared", got)
            self.assertIn("Edition: E", got)

    def test_card_keys_come_out_in_their_canonical_order(self):
        with tempfile.TemporaryDirectory() as td:
            run = prepare("x", "read", None, Path(td), ["body\n"],
                          "Copyright: c\nTitle: t\nAuthor: a\n\n", False)
            head = run.specimens[0].read_text(encoding="utf-8").split("\n\n")[0].split("\n")
            self.assertEqual(head, ["Title: t", "Author: a", "Copyright: c"])

    def test_a_wrapped_card_value_is_refused(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(RunDirError) as cm:
                prepare("x", "read", None, Path(td),
                        ["Title: A Long Title\nThat Wrapped\nAuthor: X\n\nbody\n"], "", False)
            self.assertIn("single line", str(cm.exception))

    def test_an_uncarded_piece_with_no_flags_is_left_alone(self):
        with tempfile.TemporaryDirectory() as td:
            run = prepare("x", "read", None, Path(td), ["just the poem\n"], "", False)
            self.assertEqual(run.specimens[0].read_text(encoding="utf-8"), "just the poem\n")

    def test_slug(self):
        self.assertEqual(slugify("The Couriers!"), "the-couriers")
        self.assertEqual(slugify("  Cold  Slab  "), "cold-slab")
        with self.assertRaises(RunDirError):
            slugify("   ")



class DocCommandTests(unittest.TestCase):
    """Every `python -m dr` command shown in the docs parses against the real grammar.

    Prose in two READMEs cannot be diffed. A command either parses or it does not, and a
    flag removed from the parser but left in a code block is the drift that actually bites.
    """

    def _write(self, td, body):
        p = Path(td) / "README.md"
        p.write_text(body, encoding="utf-8")
        return Path(td)

    def test_the_real_docs_all_parse(self):
        self.assertEqual([f.message for f in _lint_doc_commands(ROOT) if f.level == "error"], [])

    def test_catches_a_flag_the_parser_no_longer_has(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._write(td, "```\npython -m dr regress --cases R1 --reader-model X\n```\n")
            errs = [f for f in _lint_doc_commands(root) if f.level == "error"]
            self.assertEqual(len(errs), 1)
            self.assertIn("README.md:2", errs[0].message)
            self.assertIn("--reader-model", errs[0].message)

    def test_catches_a_typo(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._write(td, "```\npython -m dr read --spilt-on\n```\n")
            self.assertEqual(len(_lint_doc_commands(root)), 1)

    def test_ignores_commands_outside_a_fence(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._write(td, "Run python -m dr read --nonsense to do the thing.\n")
            self.assertEqual(_lint_doc_commands(root), [])

    def test_ignores_a_usage_synopsis(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._write(td, "```\npython -m dr read [--quick | --sidecar] [--voices V ...]\n"
                                   "python -m dr list modules | tasks | voices\n```\n")
            self.assertEqual(_lint_doc_commands(root), [])

    def test_ignores_help(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._write(td, "```\npython -m dr read --help\n```\n")
            self.assertEqual(_lint_doc_commands(root), [])

    def test_strips_an_inline_annotation(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._write(td, "```\npython -m dr list voices          what each one fires on\n```\n")
            self.assertEqual(_lint_doc_commands(root), [])

    def test_a_quoted_argument_keeps_its_single_spaces(self):
        self.assertEqual(_strip_annotation('python -m dr read --author "Robert Frost"'),
                         'python -m dr read --author "Robert Frost"')
        self.assertEqual(_strip_annotation('python -m dr read --author "Robert Frost"   note here'),
                         'python -m dr read --author "Robert Frost"')

    def test_joins_a_continuation(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._write(td, "```\npython -m dr read --run x \\\n    --specimen - --nonsense\n```\n")
            errs = _lint_doc_commands(root)
            self.assertEqual(len(errs), 1)
            self.assertIn("--nonsense", errs[0].message)



class InspectTests(unittest.TestCase):
    """What the compiler will see, before anything is written."""

    def _file(self, td, body):
        p = Path(td) / "s.txt"
        p.write_text(body, encoding="utf-8")
        return p

    def test_unsplit_file_is_one_piece(self):
        with tempfile.TemporaryDirectory() as td:
            pieces, raw = inspect(self._file(td, "a poem\nmore\n"), None, False, {})
            self.assertEqual(len(pieces), 1)
            self.assertEqual(pieces[0].name, "specimen.txt")
            self.assertEqual(pieces[0].lines, 2)

    def test_flags_show_in_every_piece(self):
        with tempfile.TemporaryDirectory() as td:
            p = self._file(td, "Title: One\n\na\n---\nTitle: Two\n\nb\n")
            pieces, _ = inspect(p, "---", False, {"author": "A. Poet", "copyright": "in copyright"})
            self.assertEqual([x.card["title"] for x in pieces], ["One", "Two"])
            self.assertTrue(all(x.card["author"] == "A. Poet" for x in pieces))
            self.assertTrue(all(x.titled for x in pieces))

    def test_an_untitled_piece_is_flagged(self):
        with tempfile.TemporaryDirectory() as td:
            p = self._file(td, "Title: One\n\na\n---\nno card here\n")
            pieces, _ = inspect(p, "---", False, {})
            self.assertTrue(pieces[0].titled)
            self.assertFalse(pieces[1].titled)

    def test_a_broken_card_is_reported_not_raised(self):
        with tempfile.TemporaryDirectory() as td:
            p = self._file(td, "Title: A Long One\nThat Wrapped\nAuthor: X\n\nbody\n")
            pieces, _ = inspect(p, None, False, {})
            self.assertIsNotNone(pieces[0].error)
            self.assertIn("single line", pieces[0].error)


class VerifyTests(unittest.TestCase):
    """What a reading did with its specimen. Arithmetic only."""

    POEM = "Title: P\nCopyright: in copyright\n\nthe cat sat on the mat\nand then it rained all day\n"

    def _spec(self, td, body=None):
        p = Path(td) / "specimen.txt"
        p.write_text(body or self.POEM, encoding="utf-8")
        return p

    def test_nothing_quoted(self):
        with tempfile.TemporaryDirectory() as td:
            r = reassembly(self._spec(td), "A reading that quotes nothing at all.")
            self.assertEqual(r.reproduced, 0)
            self.assertEqual(r.longest, 0)
            self.assertEqual(r.whole_lines, [])

    def test_a_short_quote_is_found_and_measured(self):
        with tempfile.TemporaryDirectory() as td:
            r = reassembly(self._spec(td), 'the phrase "the cat sat" does the work')
            self.assertEqual(r.longest, 3)
            self.assertEqual(r.reproduced, 3)
            self.assertEqual(r.whole_lines, [])

    def test_a_whole_line_is_named(self):
        with tempfile.TemporaryDirectory() as td:
            r = reassembly(self._spec(td), "it says the cat sat on the mat and stops")
            self.assertEqual(r.whole_lines, [1])

    def test_consecutive_lines_are_named(self):
        with tempfile.TemporaryDirectory() as td:
            out = "the cat sat on the mat\nand then it rained all day"
            r = reassembly(self._spec(td), out)
            self.assertEqual(r.whole_lines, [1, 2])
            self.assertEqual(r.consecutive, [1])

    def test_two_word_overlaps_are_not_counted(self):
        with tempfile.TemporaryDirectory() as td:
            r = reassembly(self._spec(td), "on the matter of rain, and then some")
            self.assertEqual(r.longest, 0)

    def test_the_ceiling_binds_only_on_in_copyright_work(self):
        with tempfile.TemporaryDirectory() as td:
            yes = reassembly(self._spec(td), "x")
            self.assertTrue(yes.ceiling_binds)
            pd = self.POEM.replace("Copyright: in copyright", "Copyright: public domain")
            self.assertFalse(reassembly(self._spec(td, pd), "x").ceiling_binds)
            unk = self.POEM.replace("Copyright: in copyright", "Copyright: unknown")
            self.assertFalse(reassembly(self._spec(td, unk), "x").ceiling_binds)

    def test_copyright_field_wordings(self):
        for value, status in (
                ("in copyright", "in copyright"), ("Copyrighted", "in copyright"),
                ("Copyright \u00a9 2010 by A. Poet", "in copyright"),
                ("\u00a9 A. Poet", "in copyright"), ("(c) 2010 A. Poet", "in copyright"),
                ("Copyright 2010 A. Poet", "in copyright"),
                ("All rights reserved", "in copyright"),
                ("not in the public domain", "in copyright"),
                ("public domain", "public domain"), ("not in copyright", "public domain"),
                ("no longer under copyright", "public domain"),
                ("the user's", "the user's"), ("the user\u2019s", "the user's"),
                ("unknown", "unknown"), ("copyright unknown", "unknown"), ("", "unknown"),
                ("yes", ""), ("A. Poet", "")):
            with self.subTest(value=value):
                self.assertEqual(copyright_status(value), status)

    def test_a_pasted_notice_turns_the_ceiling_on(self):
        with tempfile.TemporaryDirectory() as td:
            body = self.POEM.replace("in copyright", "Copyright \u00a9 2010 by A. Poet")
            code, out = self._verify_code(
                td, "the cat sat on the mat\nand then it rained all day", body=body)
            self.assertEqual(code, 1, out)
            self.assertIn("OVER", out)

    def test_an_unreadable_copyright_value_is_reported(self):
        with tempfile.TemporaryDirectory() as td:
            body = self.POEM.replace("in copyright", "yes")
            code, out = self._verify_code(td, "nothing quoted", body=body)
            self.assertEqual(code, 0, out)
            self.assertIn("NOT RECOGNIZED", out)
            buf = io.StringIO()
            with redirect_stdout(buf):
                cli.main(["--framework", str(ROOT), "inspect", str(self._spec(td, body))])
            self.assertIn("NOT RECOGNIZED", buf.getvalue())

    def _verify_code(self, td, output, body=None):
        op = Path(td) / "output.md"
        op.write_text(output, encoding="utf-8")
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli.main(["--framework", str(ROOT), "verify", str(op),
                             "--specimen", str(self._spec(td, body))])
        return code, buf.getvalue()

    LONG = ("Title: P\nCopyright: in copyright\n\n"
            "the cat sat on the mat\nand then it rained all day\n"
            "a third line of plain words here\na fourth to carry the count\n"
            "a fifth that keeps the poem long\na sixth and then the poem ends\n")

    def test_one_whole_line_is_permitted(self):
        """Exposure Level 2 is one line, so a single whole line is not a fault.

        The kernel's ceiling restricts the total and two consecutive lines. A tool that
        fails a run for quoting one line fails it for doing what the ladder allows.
        """
        with tempfile.TemporaryDirectory() as td:
            code, out = self._verify_code(td, "it says the cat sat on the mat and stops",
                                          body=self.LONG)
            self.assertEqual(code, 0, out)
            self.assertNotIn("<<<", out)
            self.assertIn("whole lines quoted", out)

    def test_consecutive_lines_are_flagged(self):
        with tempfile.TemporaryDirectory() as td:
            code, out = self._verify_code(
                td, "the cat sat on the mat\nand then it rained all day")
            self.assertEqual(code, 1, out)
            self.assertIn("<<<", out)
            self.assertIn("CONSECUTIVE LINES", out)

    def test_source_names_reports_line_numbers(self):
        hits = source_names("clean line\nthe Rother module\nalso Rother again\n", ["Rother", "Kowit"])
        self.assertEqual(hits, {"Rother": [2, 3]})


class RunsSurveyTests(unittest.TestCase):
    """Where each run was left off, read off the disk.

    The question a long gap produces is what was I in the middle of. These pin the
    stages the disk can actually show, and the one it cannot.
    """

    def _run(self, root, name, *flags):
        spec = Path(root) / f"{name}-src.txt"
        spec.write_text("Title: T\n\na line of verse\n", encoding="utf-8")
        cli.main(["--framework", str(ROOT), "read", "--run", name,
                  "--runs-dir", str(root), "--specimen", str(spec), *flags])
        return next(Path(root).glob(f"*-{name}"))

    def _survey(self, run):
        from dr.rundir import survey
        return survey(run)

    def test_a_fresh_compile_wants_its_reply(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._run(td, "alpha")
            s = self._survey(run)
            self.assertTrue(s.tracked)
            self.assertEqual(s.specimens, 1)
            self.assertEqual([c.name for c in s.compiles], ["read"])
            self.assertEqual(s.next_step, "save the reply as output.md in read")

    def test_an_empty_output_file_does_not_count_as_a_reply(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._run(td, "alpha")
            (run / "read" / "output.md").write_text("", encoding="utf-8")
            self.assertEqual(self._survey(run).next_step,
                             "save the reply as output.md in read")

    def test_each_unanswered_compile_is_named(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._run(td, "alpha")
            cli.main(["--framework", str(ROOT), "workshop", "--run", "alpha",
                      "--runs-dir", str(td)])
            (run / "read" / "output.md").write_text("a reading\n", encoding="utf-8")
            self.assertEqual(self._survey(run).next_step,
                             "save the reply as output.md in workshop")

    def test_the_stub_card_is_not_mistaken_for_a_filled_one(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._run(td, "alpha")
            (run / "read" / "output.md").write_text("a reading\n", encoding="utf-8")
            s = self._survey(run)
            self.assertEqual(s.card, "stub")
            self.assertEqual(s.next_step, "fill the run card")

    def test_a_finished_run_says_done(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._run(td, "alpha")
            (run / "read" / "output.md").write_text("a reading\n", encoding="utf-8")
            (run / "RUN-CARD.md").write_text("# Run card\n\nall filled in\n",
                                             encoding="utf-8")
            s = self._survey(run)
            self.assertEqual(s.card, "filled")
            self.assertEqual(s.todos, 0)
            self.assertEqual(s.next_step, "done")

    def test_compiles_with_no_specimen_or_card_prescribe_nothing(self):
        """--out is for a one-off that does not need a run, so it gets no next step."""
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "loose" / "read"
            spec = Path(td) / "p.txt"
            spec.write_text("a line\n", encoding="utf-8")
            cli.main(["--framework", str(ROOT), "read", "--specimen", str(spec),
                      "--out", str(out)])
            s = self._survey(Path(td) / "loose")
            self.assertFalse(s.tracked)
            self.assertEqual(s.next_step, "")

    def test_the_listing_separates_runs_from_loose_compiles(self):
        with tempfile.TemporaryDirectory() as td:
            self._run(td, "alpha")
            spec = Path(td) / "p.txt"
            spec.write_text("a line\n", encoding="utf-8")
            cli.main(["--framework", str(ROOT), "read", "--specimen", str(spec),
                      "--out", str(Path(td) / "loose" / "read")])
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = cli.main(["--framework", str(ROOT), "runs", "--runs-dir", str(td)])
            out = buf.getvalue()
            self.assertEqual(code, 0)
            self.assertRegex(out, r"\d{4}-\d{2}-\d{2}-alpha")
            self.assertIn("so not runs:", out)
            self.assertIn("loose", out.split("so not runs:")[1])
            self.assertIn("1 of 1 run with something left to do", out)

    def test_pending_hides_what_is_done(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._run(td, "alpha")
            (run / "read" / "output.md").write_text("a reading\n", encoding="utf-8")
            (run / "RUN-CARD.md").write_text("# Run card\n", encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                cli.main(["--framework", str(ROOT), "runs", "--runs-dir", str(td),
                          "--pending"])
            self.assertIn("nothing pending", buf.getvalue())

    def test_json_carries_every_run_and_its_next_step(self):
        with tempfile.TemporaryDirectory() as td:
            self._run(td, "alpha")
            buf = io.StringIO()
            with redirect_stdout(buf):
                cli.main(["--framework", str(ROOT), "runs", "--runs-dir", str(td),
                          "--json"])
            rows = json.loads(buf.getvalue())
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["next"], "save the reply as output.md in read")
            self.assertFalse(rows[0]["compiles"][0]["answered"])

    def test_an_absent_root_is_not_an_error(self):
        with tempfile.TemporaryDirectory() as td:
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = cli.main(["--framework", str(ROOT), "runs",
                                 "--runs-dir", str(Path(td) / "nope")])
            self.assertEqual(code, 0)
            self.assertIn("no runs under", buf.getvalue())


class RunCardTypedCommandTests(unittest.TestCase):
    """The command the operator typed is not the command the manifest can rebuild.

    The replay command reads the specimens on disk; the typed one may have read a source
    file, split it, and written the cards. The manifest cannot hold it, so the compile
    writes it to command.txt and the card reads it from there.
    """

    def _script(self):
        spec = importlib.util.spec_from_file_location("rc", ROOT / "tools" / "run-card.py")
        rc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rc)
        return rc

    def _run_dir(self, td):
        run = Path(td) / "a-run"
        out = run / "read"
        out.mkdir(parents=True)
        spec = run / "specimen.txt"
        spec.write_text("Title: T\n\na line of verse\n", encoding="utf-8")
        cli.main(["--framework", str(ROOT), "read", "--specimen", str(spec),
                  "--out", str(out)])
        return run

    def _card(self, rc, run, *flags):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc.main([str(run), *flags])
        return (run / "RUN-CARD.md").read_text(encoding="utf-8"), buf.getvalue()

    def test_the_compile_records_its_own_command(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._run_dir(td)
            recorded = (run / "read" / "command.txt").read_text(encoding="utf-8").strip()
            self.assertTrue(recorded.startswith("python -m dr "), recorded)
            self.assertIn("--specimen", recorded)
            card, said = self._card(self._script(), run)
            self.assertIn(recorded, card, "the card ignored the recorded command")
            self.assertIn("read the typed command from command.txt", said)

    def test_quoting_survives_the_round_trip(self):
        """argv arrives split, so a value with a space has to be re-quoted to paste back."""
        with tempfile.TemporaryDirectory() as td:
            run = Path(td) / "a-run"
            out = run / "read"
            out.mkdir(parents=True)
            spec = run / "specimen.txt"
            spec.write_text("a line of verse\n", encoding="utf-8")
            cli.main(["--framework", str(ROOT), "read", "--specimen", str(spec),
                      "--author", "A N Other", "--out", str(out)])
            line = (out / "command.txt").read_text(encoding="utf-8").strip()
            self.assertIn("A N Other", line)
            self.assertEqual(shlex.split(line, posix=(os.name != "nt")).count("A N Other")
                             + line.count('"A N Other"'), 1,
                             f"the author value is not quoted as one argument: {line}")

    def test_a_hand_written_command_survives_an_update(self):
        """A run compiled before command.txt existed keeps whatever was pasted in."""
        rc = self._script()
        with tempfile.TemporaryDirectory() as td:
            run = self._run_dir(td)
            (run / "read" / "command.txt").unlink()
            self._card(rc, run)
            card = run / "RUN-CARD.md"
            typed = 'python -m dr read --run x --split-on=--- --author "A N Other"'
            card.write_text(card.read_text(encoding="utf-8").replace(
                rc.TYPED_PLACEHOLDER, typed), encoding="utf-8")
            after, said = self._card(rc, run)
            self.assertIn(typed, after, "the regenerate ate the typed command")
            self.assertNotIn(rc.TYPED_PLACEHOLDER, after)
            self.assertIn("carried forward a hand-written command", said)

    def test_the_whole_previous_card_is_kept(self):
        rc = self._script()
        with tempfile.TemporaryDirectory() as td:
            run = self._run_dir(td)
            self._card(rc, run)
            card = run / "RUN-CARD.md"
            card.write_text(card.read_text(encoding="utf-8") +
                            "\na note written by hand\n", encoding="utf-8")
            self._card(rc, run)
            prev = run / "RUN-CARD.prev.md"
            self.assertTrue(prev.is_file())
            self.assertIn("a note written by hand", prev.read_text(encoding="utf-8"))

    def _rebuilt(self, change, times=2):
        """Write a card, let `change` edit it as the operator would, and rebuild it."""
        rc = self._script()
        with tempfile.TemporaryDirectory() as td:
            run = self._run_dir(td)
            self._card(rc, run)
            card = run / "RUN-CARD.md"
            card.write_text(change(card.read_text(encoding="utf-8")), encoding="utf-8")
            for _ in range(times):
                text, said = self._card(rc, run)
            return rc, text, said

    def test_notes_in_any_format_survive_every_rebuild(self):
        """The backup holds one card back, so a second rebuild used to lose the notes."""
        def change(text):
            lines = text.split("\n")
            at = next(i for i, x in enumerate(lines) if x.startswith("TODO Model"))
            lines[at:at + 2] = ["Model:  Muse.  ", "Told here is a self-contained reading."]
            return "\n".join(lines)
        rc, text, said = self._rebuilt(change)
        self.assertIn("Model:  Muse.  \nTold here is a self-contained reading.\nTODO Fired", text)
        self.assertNotIn("TODO Model", text)
        self.assertIn("kept what you wrote under: read", said)

    def test_an_answer_beside_the_todo_survives(self):
        rc, text, _ = self._rebuilt(lambda t: t.replace(
            "how it got the prompt.", "how it got the prompt. Muse, uploaded."))
        self.assertIn("Muse, uploaded.", text)

    def test_notes_anywhere_else_survive(self):
        def change(text):
            text = text.replace("## Environment\n", "above the first heading\n\n## Environment\n")
            text = text.replace("Load set:\n", "between the tables\n\nLoad set:\n")
            text = text.replace("| Compiler |", "| Room | the kitchen |\n| Compiler |")
            return text + "\n## My ear\n\nThe pitchfork again.\n"
        rc, text, _ = self._rebuilt(change, times=3)
        for note in ("above the first heading", "between the tables", "the kitchen",
                     "## My ear", "The pitchfork again."):
            self.assertEqual(text.count(note), 1, note)

    def test_a_deleted_question_stays_deleted(self):
        rc, text, _ = self._rebuilt(lambda t: "\n".join(
            x for x in t.split("\n") if not x.startswith("TODO Limits")))
        self.assertNotIn("TODO Limits", text)
        self.assertIn("TODO Checks", text)

    def test_an_untouched_card_is_not_reported_as_notes(self):
        rc, text, said = self._rebuilt(lambda t: t)
        self.assertNotIn("kept what you wrote", said)
        for block in rc.QUESTIONS.values():
            for line in block[0]:
                self.assertEqual(text.count(line), 1, line)

    def test_an_old_untouched_block_takes_the_new_wording(self):
        def change(text):
            for new, old in ((x[0], x[1]) for x in rc0.QUESTIONS.values() if len(x) > 1):
                text = text.replace("\n".join(new), "\n".join(old))
            return text
        rc0 = self._script()
        rc, text, said = self._rebuilt(change)
        self.assertIn("TODO Model", text)
        self.assertNotIn("TODO which model", text)
        self.assertNotIn("kept what you wrote", said)

    def test_a_new_compile_is_added_beside_the_notes(self):
        rc = self._script()
        with tempfile.TemporaryDirectory() as td:
            run = self._run_dir(td)
            self._card(rc, run)
            card = run / "RUN-CARD.md"
            card.write_text(card.read_text(encoding="utf-8").replace(
                rc.QUESTIONS["compile"][0][0], "Model: Muse."), encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                cli.main(["--framework", str(ROOT), "read", "--quick", "--specimen",
                          str(run / "specimen.txt"), "--out", str(run / "read-quick")])
            text, said = self._card(rc, run)
            self.assertIn("added a section for: read-quick", said)
            first, second = text.split("## read-quick")
            self.assertIn("Model: Muse.", first)
            self.assertNotIn("TODO Model", first)
            self.assertIn("TODO Model", second)
            self.assertEqual(text.count("## Specimen"), 1)
            again, said = self._card(rc, run)
            self.assertEqual(again, text)
            self.assertNotIn("added a section", said)

    def test_force_is_accepted_and_changes_nothing(self):
        """Updating keeps everything, so the flag guards nothing. Old commands carry it."""
        rc = self._script()
        with tempfile.TemporaryDirectory() as td:
            run = self._run_dir(td)
            self._card(rc, run)
            plain, _ = self._card(rc, run)
            forced, _ = self._card(rc, run, "--force")
            self.assertEqual(plain, forced)
            self.assertIn("| Card rebuilt |", plain)

    def test_the_card_script_takes_the_names_dr_takes(self):
        rc = self._script()
        with tempfile.TemporaryDirectory() as td:
            made = self._run_dir(td)
            run = Path(td) / "2020-01-01-swan"
            made.rename(run)
            for name in ("swan", run.name, str(run)):
                with self.subTest(name=name), redirect_stdout(io.StringIO()):
                    self.assertEqual(rc.main([name, "--runs-dir", td]), 0)
            with redirect_stderr(io.StringIO()) as err:
                self.assertEqual(rc.main(["nope", "--runs-dir", td]), 2)
            self.assertIn("no run named nope", err.getvalue())

    def test_a_run_wins_over_a_directory_of_the_same_name(self):
        with tempfile.TemporaryDirectory() as td:
            run = Path(td) / "2020-01-01-tests"
            run.mkdir()
            self.assertTrue((ROOT / "tests").is_dir())
            self.assertEqual(existing_run("tests", Path(td)), run)

    def test_the_first_date_and_commit_are_kept(self):
        rc, text, _ = self._rebuilt(lambda t: "\n".join(
            "| Date | 2020-01-01 |" if x.startswith("| Date") else x for x in t.split("\n")))
        self.assertIn("| Date | 2020-01-01 |", text)
        self.assertEqual(text.count("| Card rebuilt |"), 1)

    def test_notes_on_the_stub_survive(self):
        """The stub is not backed up, so text typed onto it was gone at the first fill."""
        rc = self._script()
        with tempfile.TemporaryDirectory() as td:
            spec = Path(td) / "p.txt"
            spec.write_text("Title: T\n\na line of verse\n", encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                cli.main(["--framework", str(ROOT), "read", "--run", "x", "--runs-dir", td,
                          "--specimen", str(spec)])
            run = next(Path(td).glob("*-x"))
            stub = (run / "RUN-CARD.md").read_text(encoding="utf-8")
            text, said = self._card(rc, run)
            self.assertNotIn("kept what you wrote", said, "the stub's own text was taken for notes")
            (run / "RUN-CARD.md").write_text(stub + "\nran it on Muse\n", encoding="utf-8")
            text, said = self._card(rc, run)
            self.assertIn("ran it on Muse", text)

    def test_with_nothing_recorded_the_placeholder_stays(self):
        rc = self._script()
        with tempfile.TemporaryDirectory() as td:
            run = self._run_dir(td)
            (run / "read" / "command.txt").unlink()
            card, said = self._card(rc, run)
            self.assertIn(rc.TYPED_PLACEHOLDER, card)
            self.assertNotIn("carried forward", said)


class RunCardRequestRowTests(unittest.TestCase):
    """A workshop request can run to several lines, and its table row cannot."""

    _script, _card = RunCardTypedCommandTests._script, RunCardTypedCommandTests._card

    def _workshop(self, td, *extra):
        run = Path(td) / "a-run"
        out = run / "workshop"
        out.mkdir(parents=True)
        spec = run / "specimen.txt"
        spec.write_text("Title: T\n\na line of verse\n", encoding="utf-8")
        code = cli.main(["--framework", str(ROOT), "workshop", "--specimen", str(spec),
                         "--no-dial-trials", "--rewrite-whole", *extra, "--out", str(out)])
        self.assertEqual(code, 0)
        request = json.loads((out / "build-manifest.json").read_text(encoding="utf-8"))["request_line"]
        self.assertIn("\n", request)
        return run, request

    def test_a_request_of_several_lines_is_one_row(self):
        with tempfile.TemporaryDirectory() as td:
            run, request = self._workshop(td, "--ask", "weigh `phoning` | the title")
            card, _ = self._card(self._script(), run)
            table = card.split("## workshop", 1)[1].split("|---|---|\n", 1)[1]
            rows = table.split("\n\nLoad set:", 1)[0].splitlines()
            self.assertEqual(len(rows), 6, rows)
            self.assertTrue(all(r.startswith("| ") and r.endswith(" |") for r in rows), rows)
            self.assertEqual(rows[0].count("<br>"), len(request.splitlines()) - 1)
            self.assertIn("weigh `phoning` \\| the title", rows[0])

    def test_rebuilding_a_card_with_a_split_row_mends_it(self):
        """The spilled lines were taken for notes and copied again at every rebuild."""
        with tempfile.TemporaryDirectory() as td:
            run, request = self._workshop(td)
            rc = self._script()
            card, _ = self._card(rc, run)
            row = next(x for x in card.splitlines() if x.startswith("| Request line |"))
            split = card.replace(row, f"| Request line | `{request}` |")
            split = split.replace("TODO Model: which model ran it, and how it got the prompt.",
                                  "Model: one I trust")
            (run / "RUN-CARD.md").write_text(split, encoding="utf-8")
            for _ in range(2):
                card, _ = self._card(rc, run)
                self.assertIn(row, card)
                self.assertEqual(card.count("Model: one I trust"), 1)
                for line in request.splitlines()[1:]:
                    self.assertEqual(card.count(line), 1, f"{line!r} was copied as a note")


class RunCardCommandTests(unittest.TestCase):
    """The run card reconstructs a command from the manifest, not from what was typed.

    The only check that means anything is whether running it back compiles the same
    prompt, so that is the check.
    """

    def _card_command(self, out_dir):
        spec = importlib.util.spec_from_file_location("rc", ROOT / "tools" / "run-card.py")
        rc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rc)
        m = json.loads((out_dir / "build-manifest.json").read_text(encoding="utf-8"))
        return rc.command_for(out_dir.name, m, out_dir.as_posix())

    def _sha(self, out_dir):
        m = json.loads((out_dir / "build-manifest.json").read_text(encoding="utf-8"))
        return m["parts"][0]["sha256"]

    def _round_trip(self, *argv):
        with tempfile.TemporaryDirectory() as td:
            first = Path(td) / "a"
            spec = Path(td) / "p.txt"
            spec.write_text("Title: T\n\na line of verse\nand another\n", encoding="utf-8")
            args = [a.replace("SPEC", str(spec)) for a in argv]
            code = cli.main(["--framework", str(ROOT), *args, "--out", str(first)])
            self.assertEqual(code, 0)
            cmd = self._card_command(first)
            self.assertTrue(cmd.startswith("python -m dr "), cmd)
            again = Path(td) / "b"
            rerun = shlex.split(cmd)[3:]
            rerun = rerun[:rerun.index("--out")] if "--out" in rerun else rerun
            code = cli.main(["--framework", str(ROOT), *rerun, "--out", str(again)])
            self.assertEqual(code, 0, cmd)
            self.assertEqual(self._sha(first), self._sha(again),
                             f"the card's command compiles a different prompt:\n  {cmd}")

    def test_sidecar_round_trips(self):
        self._round_trip("read", "--specimen", "SPEC")

    def test_vise_and_spine_survive(self):
        self._round_trip("read", "--voices", "ASSAY", "--vise", "--spine", "ASSAY",
                         "--specimen", "SPEC")

    def test_triangulation_and_verdict_survive(self):
        self._round_trip("read", "--triangulate", "--voices", "ASSAY", "PLUMB",
                         "--verdict", "PLUMB", "--specimen", "SPEC")

    def test_all_survives(self):
        self._round_trip("read", "--all", "--specimen", "SPEC")
        self._round_trip("read", "--all", "--vise", "--verdict", "PLUMB", "--specimen", "SPEC")
        self._round_trip("workshop", "--all", "--specimen", "SPEC")

    def test_values_with_spaces_survive(self):
        self._round_trip("read", "--quick", "--ask", "What should I listen for?",
                         "--specimen", "SPEC")
        self._round_trip("workshop", "--rewrite-under", "axis: upward",
                         "--rewrite-at", "diction altitude:high", "--specimen", "SPEC")
        self._round_trip("workshop", "--no-dial-trials", "--specimen", "SPEC")

    def test_blind_and_rewrite_whole_survive(self):
        self._round_trip("read", "--quick", "--blind", "--specimen", "SPEC")
        self._round_trip("workshop", "--blind", "all", "--rewrite-whole", "--specimen", "SPEC")
        self._round_trip("workshop", "--rewrite-whole", "--rewrite-at", "tempo:slow", "--specimen", "SPEC")

    def test_all_is_shorthand_and_can_be_narrowed(self):
        def explained(*argv):
            buf, err = io.StringIO(), io.StringIO()
            with redirect_stdout(buf), redirect_stderr(err):
                code = cli.main(["--framework", str(ROOT), "explain", *argv, "--json"])
            return code, json.loads(buf.getvalue()) if code == 0 else err.getvalue()
        short = explained("read", "--all")[1]
        self.assertEqual(short, explained("read", "--triangulate", "--voices", "all",
                                          "--extensions", "all")[1])
        self.assertFalse(short["request"]["vise"])
        two = explained("read", "--all", "--voices", "ASSAY", "PLUMB")[1]
        self.assertEqual(two["request"]["voices"], ["ASSAY", "PLUMB"])
        self.assertTrue(two["request"]["extensions"])
        code, message = explained("read", "--all", "--quick")
        self.assertEqual(code, 2)
        self.assertIn("--quick", message)
        shop = explained("workshop", "--all", "--no-dial-trials")[1]
        self.assertTrue(shop["request"]["rewrites"])
        self.assertIsNone(shop["request"]["dial_trial"])

    def test_quick_survives(self):
        self._round_trip("read", "--quick", "--specimen", "SPEC")

    def test_workshop_round_trips(self):
        self._round_trip("workshop", "--specimen", "SPEC")

    def test_extensions_and_withhold_survive(self):
        self._round_trip("read", "--voices", "ASSAY", "--extensions", "martino",
                         "--withhold", "7-device-inventory-extended", "--specimen", "SPEC")

    def test_scan_round_trips(self):
        self._round_trip("scan", "canon", "--category", "A", "--devices", "apostrophe")

    def test_every_registry_task_is_reachable(self):
        """A task the registry knows that the reconstruction does not is a silent wrong command."""
        spec = importlib.util.spec_from_file_location("rc", ROOT / "tools" / "run-card.py")
        rc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rc)
        known = set(json.loads((ROOT / "dr" / "framework-registry.json")
                               .read_text(encoding="utf-8"))["tasks"])
        for task in sorted(known):
            cmd = rc.command_for(task, {"request": {"task": task}, "specimens": []})
            self.assertTrue(cmd.startswith("python -m dr "), f"{task}: {cmd}")
            verb = cmd.split()[3]
            self.assertIn(verb, {"read", "workshop", "scan", "extract"},
                          f"task {task!r} reconstructs to an unknown subcommand: {cmd}")
            if task not in ("workshop", "scan", "extract"):
                self.assertEqual(verb, "read", f"task {task!r} should be a read mode: {cmd}")
                self.assertTrue(cmd.split()[4].startswith("--"), f"{task}: {cmd}")

    def test_the_task_is_a_read_mode_not_a_subcommand(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "a"
            spec = Path(td) / "p.txt"
            spec.write_text("a line\n", encoding="utf-8")
            cli.main(["--framework", str(ROOT), "read", "--specimen", str(spec), "--out", str(out)])
            cmd = self._card_command(out)
            self.assertIn("python -m dr read --sidecar", cmd)
            self.assertNotIn("dr sidecar", cmd)

if __name__ == "__main__":
    unittest.main()
