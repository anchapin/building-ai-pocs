#!/usr/bin/env python3
"""Tests for the evidence-link claims verifier (POC 1).

Run with either:
    python3 -m unittest discover -s claims-evidence-verifier/tests -q
    python3 -m pytest claims-evidence-verifier/ -q
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
POC_DIR = os.path.dirname(HERE)
REPO_ROOT = os.path.dirname(POC_DIR)
if POC_DIR not in sys.path:
    sys.path.insert(0, POC_DIR)

import verify_evidence as V  # noqa: E402
import make_seeds  # noqa: E402
_SCRIPTS_DIR = os.path.join(REPO_ROOT, "scripts")
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)
import claimcheck  # noqa: E402


def _write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    return path


def _artifact(root, body, rel="poc/REPORT.md"):
    return _write(root, rel, "# Report\n\n## Claims\n\n" + body + "\n")


def _rules(findings):
    return sorted(f["rule"] for f in findings)


class CleanAndCitedPaths(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_clean_artifact_produces_no_findings(self):
        _write(self.tmp, "poc/results.json", '{"value": 42, "rmse": 1.4572}\n')
        path = _artifact(
            self.tmp,
            "- [observed] Value is 42 units — source: `results.json` (n = 42).\n"
            "- [inference] The value is stable — from the observation above.\n",
        )
        self.assertEqual(
            V.check_file(path, origin_dir=os.path.dirname(path),
                         repo_root=self.tmp), [])

    def test_missing_path_is_flagged(self):
        path = _artifact(
            self.tmp,
            "- [observed] A fact — source: `does/not/exist.json`.\n",
        )
        self.assertEqual(
            _rules(V.check_file(path, origin_dir=os.path.dirname(path),
                                repo_root=self.tmp)),
            ["evidence-missing-path"])

    def test_directory_and_glob_resolve(self):
        _write(self.tmp, "poc/data/a.json", "{}")
        path = _artifact(
            self.tmp,
            "- [observed] Files exist — source: `data/` and `data/*.json`.\n",
        )
        self.assertEqual(
            V.check_file(path, origin_dir=os.path.dirname(path),
                         repo_root=self.tmp), [])

    def test_line_range(self):
        _write(self.tmp, "poc/data.json", "1\n2\n3\n")
        good = _artifact(
            self.tmp, "- [observed] A fact — source: `data.json:2`.\n",
            rel="poc/good/REPORT.md")
        self.assertEqual(
            V.check_file(good, origin_dir=os.path.join(self.tmp, "poc"),
                         repo_root=self.tmp), [])
        bad = _artifact(
            self.tmp, "- [observed] A fact — source: `data.json:99`.\n",
            rel="poc/bad/REPORT.md")
        self.assertEqual(
            _rules(V.check_file(bad, origin_dir=os.path.join(self.tmp, "poc"),
                                repo_root=self.tmp)),
            ["evidence-line-out-of-range"])


class SourceAndInferenceRules(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_vague_source_flagged_and_command_passes(self):
        _write(self.tmp, "poc/tools/report.py", "print(1)\n")
        vague = _artifact(
            self.tmp,
            "- [observed] A fact — source: the run in this slice.\n",
            rel="poc/vague/REPORT.md")
        self.assertEqual(
            _rules(V.check_file(vague,
                                origin_dir=os.path.join(self.tmp, "poc"),
                                repo_root=self.tmp)),
            ["evidence-vague-source"])
        command = _artifact(
            self.tmp,
            "- [observed] A fact — source: "
            "`python3 tools/report.py` printed exit 0.\n",
            rel="poc/cmd/REPORT.md")
        self.assertEqual(
            V.check_file(command, origin_dir=os.path.join(self.tmp, "poc"),
                         repo_root=self.tmp), [])

    def test_ledger_and_url_are_concrete_sources(self):
        path = _artifact(
            self.tmp,
            "- [observed] A fact (n = 24) — source: n = 24.\n"
            "- [observed] A web fact — source: https://example.org/x.\n",
        )
        self.assertEqual(
            V.check_file(path, origin_dir=os.path.dirname(path),
                         repo_root=self.tmp), [])

    def test_inference_must_cite_an_observation(self):
        uncited = _artifact(
            self.tmp,
            "- [inference] The result follows directly and holds.\n",
            rel="poc/uncited/REPORT.md")
        self.assertEqual(
            _rules(V.check_file(uncited,
                                origin_dir=os.path.dirname(uncited),
                                repo_root=self.tmp)),
            ["evidence-inference-uncited"])
        _write(self.tmp, "poc/uncited/table.json", "{}")
        cited = _artifact(
            self.tmp,
            "- [inference] The result follows — from the observations above; "
            "see table.json.\n",
            rel="poc/cited/REPORT.md")
        self.assertEqual(
            V.check_file(cited, origin_dir=os.path.dirname(cited),
                         repo_root=self.tmp), [])

    def test_fenced_template_is_ignored(self):
        path = _write(
            self.tmp, "poc/README.md",
            "# Readme\n\n## Claims\n\n```markdown\n"
            "- [observed] placeholder — source: missing.json\n"
            "untagged bullet\n"
            "```\n")
        self.assertEqual(
            V.check_file(path, origin_dir=os.path.dirname(path),
                         repo_root=self.tmp), [])


class NumberRule(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        _write(self.tmp, "poc/results.json",
               '{"rmse": 1.4572, "count": 24, "ratio": 2.2018}\n')

    def test_rounded_present_number_passes(self):
        path = _artifact(
            self.tmp,
            "- [observed] RMSE is 1.457 over 24 homes — "
            "source: `results.json`.\n",
        )
        self.assertEqual(
            V.check_file(path, origin_dir=os.path.dirname(path),
                         repo_root=self.tmp), [])

    def test_absent_plain_number_is_flagged(self):
        path = _artifact(
            self.tmp,
            "- [observed] RMSE is 9.999 over 24 homes — "
            "source: `results.json`.\n",
        )
        self.assertEqual(
            _rules(V.check_file(path, origin_dir=os.path.dirname(path),
                                repo_root=self.tmp)),
            ["evidence-number-mismatch"])

    def test_derived_claim_skips_number_rule(self):
        path = _artifact(
            self.tmp,
            "- [observed] Mean RMSE is 9.999 across seeds — "
            "source: `results.json` (per-seed values).\n",
        )
        self.assertEqual(
            V.check_file(path, origin_dir=os.path.dirname(path),
                         repo_root=self.tmp), [])
        unscoped = V.check_file(path, origin_dir=os.path.dirname(path),
                                repo_root=self.tmp, derived_scope=False)
        self.assertEqual(_rules(unscoped), ["evidence-number-mismatch"])


class SeedsAndRepository(unittest.TestCase):
    def test_seed_manifest_and_catch(self):
        with open(os.path.join(POC_DIR, "seeds.json"), encoding="utf-8") as h:
            manifest = json.load(h)
        seeds = manifest["seeds"]
        self.assertEqual(len(seeds), 15)
        per_class = {}
        for seed in seeds:
            per_class.setdefault(seed["defect_class"], []).append(seed)
        self.assertEqual(len(per_class), 5)
        for defect_class, expected_rule in make_seeds.CLASSES:
            batch = per_class[defect_class]
            self.assertEqual(len(batch), 3)
            self.assertEqual(len({s["source_artifact"] for s in batch}), 3)
            for seed in batch:
                self.assertEqual(seed["expected_rule"], expected_rule)
                seed_abs = os.path.join(REPO_ROOT, seed["seed_file"])
                self.assertTrue(os.path.isfile(seed_abs), seed_abs)
                origin = os.path.dirname(
                    os.path.join(REPO_ROOT, seed["source_artifact"]))
                rules = _rules(V.check_file(seed_abs, origin_dir=origin,
                                            repo_root=REPO_ROOT))
                self.assertIn(expected_rule, rules, seed)

    def test_make_seeds_is_deterministic(self):
        m1, f1 = make_seeds.build_seeds()
        m2, f2 = make_seeds.build_seeds()
        self.assertEqual(m1, m2)
        self.assertEqual(f1, f2)
        self.assertEqual(len(f1), 15)

    def test_real_artifact_findings_are_adjudicated(self):
        with open(os.path.join(POC_DIR, "frozen_artifacts.json"),
                  encoding="utf-8") as h:
            artifacts = json.load(h)["all"]
        with open(os.path.join(POC_DIR, "adjudication.json"),
                  encoding="utf-8") as h:
            adjudicated = json.load(h)["flags"]
        self.assertEqual(len(artifacts), 16)
        for artifact in artifacts:
            abs_path = os.path.join(REPO_ROOT, artifact)
            findings = V.check_file(abs_path, origin_dir=os.path.dirname(abs_path),
                                    repo_root=REPO_ROOT)
            self.assertEqual(findings, [], artifact)
            for f in findings:
                key = "%s:%d:%s" % (artifact, f["line"], f["rule"])
                self.assertIn(key, adjudicated, key)
                self.assertIn(adjudicated[key]["verdict"],
                              ("true_finding", "false_flag"))

    def test_wired_claimcheck_catches_seeds(self):
        with open(os.path.join(POC_DIR, "seeds.json"), encoding="utf-8") as h:
            seeds = json.load(h)["seeds"]
        for seed in seeds:
            seed_abs = os.path.join(REPO_ROOT, seed["seed_file"])
            origin = os.path.dirname(
                os.path.join(REPO_ROOT, seed["source_artifact"]))
            rules = {v[1] for v in claimcheck.check_file(
                seed_abs, origin_dir=origin, repo_root=REPO_ROOT)}
            if seed["expected_rule"] == "evidence-number-mismatch":
                # The number rule stays prototype-only (not wired).
                self.assertNotIn(seed["expected_rule"], rules, seed)
            else:
                self.assertIn(seed["expected_rule"], rules, seed)

    def test_wired_claimcheck_clean_on_real_artifacts(self):
        with open(os.path.join(POC_DIR, "frozen_artifacts.json"),
                  encoding="utf-8") as h:
            artifacts = json.load(h)["all"]
        for artifact in artifacts:
            abs_path = os.path.join(REPO_ROOT, artifact)
            rules = {v[1] for v in claimcheck.check_file(
                abs_path, origin_dir=os.path.dirname(abs_path),
                repo_root=REPO_ROOT)}
            evidence_rules = {r for r in rules if r.startswith("evidence-")}
            self.assertEqual(evidence_rules, set(), artifact)


if __name__ == "__main__":
    unittest.main()
