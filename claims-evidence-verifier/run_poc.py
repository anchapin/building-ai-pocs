#!/usr/bin/env python3
"""run_poc.py - measurement runner for POC 1 (claims evidence verifier).

Runs the current shape-only claims lint (`scripts/claimcheck.py`) and the
evidence-link prototype (`verify_evidence.py`) on the 15 seeded defects and on
the 16 frozen real artifacts, adjudicates the real-artifact flags from
`adjudication.json` (written by hand after inspecting the flags), applies the
pre-registered gate from `proposals/01-evidence-link-claims-verifier.md`, and
writes `results.json`.

Usage::

    python3 claims-evidence-verifier/run_poc.py
"""

from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
SCRIPTS_DIR = os.path.join(REPO_ROOT, "scripts")
for p in (HERE, SCRIPTS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import verify_evidence as V  # noqa: E402
import claimcheck  # noqa: E402

SEEDS_JSON = os.path.join(HERE, "seeds.json")
ADJUDICATION_JSON = os.path.join(HERE, "adjudication.json")
RESULTS_JSON = os.path.join(HERE, "results.json")

# Pre-registered gate (proposals/01-evidence-link-claims-verifier.md)
GO_MIN_CAUGHT = 12
GO_MIN_CLASSES = 4
GO_MAX_FALSE_FLAGS = 1
COND_MAX_FALSE_FLAGS = 3
COND_MIN_CAUGHT = 8
NOGO_MAX_CAUGHT = 7
NOGO_MIN_FALSE_FLAGS = 4
WALL_LIMIT_S = 10.0


def _rel(path):
    return os.path.relpath(path, REPO_ROOT).replace(os.sep, "/")


def run():
    with open(SEEDS_JSON, "r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    adjudication = {}
    if os.path.isfile(ADJUDICATION_JSON):
        with open(ADJUDICATION_JSON, "r", encoding="utf-8") as handle:
            adjudication = json.load(handle).get("flags", {})

    # --- 1. seeded defects -------------------------------------------------
    seed_results = []
    baseline_caught = 0
    t0 = time.perf_counter()
    for seed in manifest["seeds"]:
        seed_abs = os.path.join(REPO_ROOT, seed["seed_file"])
        artifact_abs = os.path.join(REPO_ROOT, seed["source_artifact"])
        origin_dir = os.path.dirname(artifact_abs)

        # Baseline: the repository claims lint (`scripts/claimcheck.py`).
        # After the wiring slice this includes the four evidence-link rules;
        # in the Phase 0 run (before wiring) it was the shape-only lint and
        # caught 0/15.
        baseline_violations = claimcheck.check_file(
            seed_abs, origin_dir=origin_dir, repo_root=REPO_ROOT)
        baseline_hit = bool(baseline_violations)

        # Prototype: evidence-link verifier.
        findings = V.check_file(seed_abs, origin_dir=origin_dir,
                                repo_root=REPO_ROOT)
        rules = sorted({f["rule"] for f in findings})
        caught = seed["expected_rule"] in rules
        if baseline_hit:
            baseline_caught += 1
        seed_results.append({
            "id": seed["id"],
            "defect_class": seed["defect_class"],
            "expected_rule": seed["expected_rule"],
            "source_artifact": seed["source_artifact"],
            "source_line": seed["source_line"],
            "seed_file": seed["seed_file"],
            "baseline_lint_caught": baseline_hit,
            "baseline_rules": sorted({v[1] for v in baseline_violations}),
            "prototype_caught": caught,
            "prototype_rules": rules,
        })

    # --- 2. real artifacts (false-flag check) ------------------------------
    real_findings = []
    for artifact in sorted(manifest_artifacts()):
        abs_path = os.path.join(REPO_ROOT, artifact)
        findings = V.check_file(abs_path, origin_dir=os.path.dirname(abs_path),
                                repo_root=REPO_ROOT)
        for f in findings:
            key = "%s:%d:%s" % (artifact, f["line"], f["rule"])
            adj = adjudication.get(key)
            real_findings.append({
                "key": key,
                "file": artifact,
                "line": f["line"],
                "rule": f["rule"],
                "message": f["message"],
                "adjudication": adj["verdict"] if adj else "unadjudicated",
                "reason": adj["reason"] if adj else "",
            })
    wall_s = time.perf_counter() - t0

    # --- 3. sensitivity: unscoped number rule ------------------------------
    sensitivity = []
    for artifact in sorted(manifest_artifacts()):
        abs_path = os.path.join(REPO_ROOT, artifact)
        for f in V.check_file(abs_path, origin_dir=os.path.dirname(abs_path),
                              repo_root=REPO_ROOT, derived_scope=False):
            if f["rule"] == "evidence-number-mismatch":
                sensitivity.append({
                    "file": artifact, "line": f["line"],
                    "message": f["message"],
                })

    # --- 4. gate ------------------------------------------------------------
    caught_total = sum(1 for r in seed_results if r["prototype_caught"])
    classes = sorted({r["defect_class"] for r in seed_results})
    classes_caught = sorted({
        r["defect_class"] for r in seed_results if r["prototype_caught"]})
    false_flags = sum(1 for f in real_findings
                      if f["adjudication"] == "false_flag")
    true_findings = sum(1 for f in real_findings
                        if f["adjudication"] == "true_finding")
    unadjudicated = sum(1 for f in real_findings
                        if f["adjudication"] == "unadjudicated")

    if (caught_total >= GO_MIN_CAUGHT and len(classes_caught) >= GO_MIN_CLASSES
            and false_flags <= GO_MAX_FALSE_FLAGS and wall_s < WALL_LIMIT_S):
        verdict = "Go (software only)"
    elif caught_total <= NOGO_MAX_CAUGHT or false_flags >= NOGO_MIN_FALSE_FLAGS:
        verdict = "No-go"
    elif wall_s < WALL_LIMIT_S and (
            COND_MIN_CAUGHT <= caught_total <= 11
            or 2 <= false_flags <= COND_MAX_FALSE_FLAGS):
        verdict = "Conditional"
    else:
        verdict = "No-go"

    results = {
        "poc": "claims-evidence-verifier",
        "generated_by": "claims-evidence-verifier/run_poc.py",
        "baseline_checker": ("scripts/claimcheck.py (shape rules + the four "
                             "wired evidence-link rules; 0/15 before wiring)"),
        "frozen_artifacts": sorted(manifest_artifacts()),
        "seed_count": len(seed_results),
        "classes": classes,
        "seeds": seed_results,
        "summary": {
            "seeds_caught": caught_total,
            "seeds_total": len(seed_results),
            "classes_caught": classes_caught,
            "classes_total": len(classes),
            "baseline_lint_caught": baseline_caught,
            "real_artifact_findings": len(real_findings),
            "real_true_findings": true_findings,
            "real_false_flags": false_flags,
            "real_unadjudicated": unadjudicated,
            "wall_time_s": round(wall_s, 4),
            "sensitivity_unscoped_number_flags": len(sensitivity),
        },
        "real_findings": real_findings,
        "sensitivity_unscoped_number": sensitivity,
        "gate": {
            "go": {"min_seeds_caught": GO_MIN_CAUGHT,
                   "min_classes": GO_MIN_CLASSES,
                   "max_false_flags": GO_MAX_FALSE_FLAGS,
                   "wall_limit_s": WALL_LIMIT_S},
            "conditional": {"seed_range": [COND_MIN_CAUGHT, 11],
                            "false_flag_range": [2, COND_MAX_FALSE_FLAGS],
                            "wall_limit_s": WALL_LIMIT_S},
            "no_go": {"max_seeds_caught": NOGO_MAX_CAUGHT,
                      "min_false_flags": NOGO_MIN_FALSE_FLAGS},
            "verdict": verdict,
        },
    }
    with open(RESULTS_JSON, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(results, indent=2, sort_keys=True) + "\n")

    # --- 5. print headline --------------------------------------------------
    print("Seeded defects (5 classes x 3):")
    for r in seed_results:
        print("  %s %-18s %-28s baseline=%-5s prototype=%-5s rules=%s"
              % (r["id"], r["defect_class"], r["expected_rule"],
                 "caught" if r["baseline_lint_caught"] else "missed",
                 "caught" if r["prototype_caught"] else "missed",
                 ",".join(r["prototype_rules"])))
    print()
    print("Seeds caught: scripts/claimcheck.py (wired) %d/%d, prototype %d/%d "
          "(%d/%d classes)"
          % (baseline_caught, len(seed_results), caught_total,
             len(seed_results), len(classes_caught), len(classes)))
    print("Real artifacts: %d flags, %d adjudicated true findings, "
          "%d false flags, %d unadjudicated"
          % (len(real_findings), true_findings, false_flags, unadjudicated))
    if real_findings:
        for f in real_findings:
            print("  [%s] %s: %s" % (f["adjudication"], f["key"], f["reason"]))
    print("Sensitivity (unscoped number rule): %d real-artifact flag(s)"
          % len(sensitivity))
    for s in sensitivity:
        print("  %s:%d: %s" % (s["file"], s["line"], s["message"]))
    print("Wall time (prototype over 15 seeds + 16 artifacts): %.3f s" % wall_s)
    print("Verdict: %s" % verdict)
    return 0


_MANIFEST = None


def manifest_artifacts():
    global _MANIFEST
    if _MANIFEST is None:
        with open(os.path.join(HERE, "frozen_artifacts.json"), "r",
                  encoding="utf-8") as handle:
            _MANIFEST = json.load(handle)["all"]
    return _MANIFEST


if __name__ == "__main__":
    sys.exit(run())
