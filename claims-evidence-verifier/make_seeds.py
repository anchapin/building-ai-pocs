#!/usr/bin/env python3
"""make_seeds.py - build the 15 seeded evidence-link defects for POC 1.

Deterministic: the same repository produces byte-identical seeds.json and
seeded files.  The 15 clean artifacts are frozen by path (the pre-registered
set from `proposals/01-evidence-link-claims-verifier.md`: README.md plus 14
REPORT.md files; saturn-interval-energy/REPORT.md is the 16th artifact and
already has a `missing-claims` violation).

Five defect classes x 3 seeds = 15 defects, one seed per distinct clean
artifact where possible:

  missing-path      replace a cited resolvable path with does/not/exist.json
  bad-line          append :99999 (past EOF) to a cited resolvable file path
  number-mismatch   replace a cited plain number with an absent value
  source-empty      replace the source text after `source:` with a vague phrase
  inference-uncited replace an [inference] bullet's text with an uncited claim

Seeds that share a source artifact get separate files under
seeded/<defect-class>/<source-artifact>.seed (no path collisions; the .seed
suffix keeps the repository-wide lint, which globs **/REPORT.md, from linting
intentional defects as if they were POC artifacts).

Usage::

    python3 claims-evidence-verifier/make_seeds.py
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import verify_evidence as V  # noqa: E402

SEEDED_DIR = os.path.join(HERE, "seeded")
SEEDS_JSON = os.path.join(HERE, "seeds.json")
FROZEN_JSON = os.path.join(HERE, "frozen_artifacts.json")

# Frozen pre-registered artifact set (2026-12-31): the 16 artifacts the
# brief's gate names.  README.md and 14 REPORT.md are clean under the current
# claims lint; saturn-interval-energy/REPORT.md fails `missing-claims`.
CLEAN_ARTIFACTS = [
    "README.md",
    "address-to-bem-roofer/REPORT.md",
    "check-answerable/REPORT.md",
    "code-mode-mcp/REPORT.md",
    "drawing-verifier/REPORT.md",
    "federated-calibration/REPORT.md",
    "generative-ui-diagnostic-lens/REPORT.md",
    "generative-ui-sweep-panel/REPORT.md",
    "media-qa-gate/REPORT.md",
    "neural-operator-surrogate/REPORT.md",
    "pysr-symbolic-surrogate/REPORT.md",
    "smt-contract-checking/REPORT.md",
    "ss-dfa-surrogate-poc/REPORT.md",
    "world-model-hvac-control/REPORT.md",
    "xias-ui-gates/REPORT.md",
]
ALL_ARTIFACTS = sorted(CLEAN_ARTIFACTS + ["saturn-interval-energy/REPORT.md"])

CLASSES = [
    ("missing-path", "evidence-missing-path"),
    ("bad-line", "evidence-line-out-of-range"),
    ("number-mismatch", "evidence-number-mismatch"),
    ("source-empty", "evidence-vague-source"),
    ("inference-uncited", "evidence-inference-uncited"),
]

ABSENT_TOKEN = "987654321"


def _sha256(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def _read(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def _current_lines_with_findings(artifact):
    abs_path = os.path.join(REPO_ROOT, artifact)
    origin = os.path.dirname(abs_path)
    findings = V.check_file(abs_path, origin_dir=origin, repo_root=REPO_ROOT)
    return {f["line"] for f in findings}


def _replace_bullet(lines, bullet, new_text):
    out = list(lines)
    out[bullet["start"]:bullet["end"]] = ["- " + new_text]
    return out


def _source_parts(text):
    """Return (prefix, source_segment) splitting at the `source:` marker."""
    m = V.EXPLICIT_SOURCE_RE.search(text)
    if not m:
        return text, ""
    return text[:m.end()], text[m.end():]


def _candidate_refs(text, artifact, only_kinds=None):
    """Resolvable refs cited in the source segment of a bullet."""
    _, seg = _source_parts(text)
    abs_artifact = os.path.join(REPO_ROOT, artifact)
    origin = os.path.dirname(abs_artifact)
    out = []
    for ref in V.extract_refs(seg):
        if only_kinds is not None and ref["kind"] not in only_kinds:
            continue
        resolved = V.resolve_ref(ref, origin, REPO_ROOT)
        if resolved["ok"]:
            out.append((ref, resolved))
    return out


def _collect_tagged(artifact):
    """Return {start_line: {"bullet", "tag", "lines"}} for one artifact."""
    abs_path = os.path.join(REPO_ROOT, artifact)
    lines = _read(abs_path).splitlines()
    out = {}
    for bullet in V.iter_bullets(lines):
        tag, _, _, _ = V.split_source(bullet["text"])
        out[bullet["line"]] = {"bullet": bullet, "tag": tag, "lines": lines}
    return out


def _pick_missing_path(artifact, artifact_lines, flagged):
    for line in sorted(artifact_lines):
        if line in flagged:
            continue
        info = artifact_lines[line]
        if info["tag"] != "observed":
            continue
        bullet = info["bullet"]
        refs = _candidate_refs(bullet["text"], artifact)
        if not refs:
            continue
        ref, _ = refs[0]
        prefix, seg = _source_parts(bullet["text"])
        token = ref["token"]
        if token not in seg:
            continue
        new_seg = seg.replace(token, "does/not/exist.json", 1)
        return bullet, prefix + new_seg, {
            "mutation": "replace cited %s %r with %r"
                        % (ref["kind"], token, "does/not/exist.json"),
            "old": token, "new": "does/not/exist.json",
        }
    return None


def _pick_bad_line(artifact, artifact_lines, flagged):
    for line in sorted(artifact_lines):
        if line in flagged:
            continue
        info = artifact_lines[line]
        if info["tag"] != "observed":
            continue
        bullet = info["bullet"]
        refs = _candidate_refs(bullet["text"], artifact, only_kinds={"path"})
        for ref, resolved in refs:
            if not os.path.isfile(resolved["path"]):
                continue
            prefix, seg = _source_parts(bullet["text"])
            raw = ref["token"] + (":%d" % ref["line"]
                                  if ref["line"] is not None else "")
            if raw not in seg:
                continue
            replacement = ref["token"] + ":99999"
            new_seg = seg.replace(raw, replacement, 1)
            return bullet, prefix + new_seg, {
                "mutation": "keep cited path %r and append a line past EOF "
                            "(:99999)" % ref["token"],
                "old": raw, "new": replacement,
            }
    return None


def _pick_number_mismatch(artifact, artifact_lines, flagged):
    abs_artifact = os.path.join(REPO_ROOT, artifact)
    origin = os.path.dirname(abs_artifact)
    for line in sorted(artifact_lines):
        if line in flagged:
            continue
        info = artifact_lines[line]
        if info["tag"] != "observed":
            continue
        bullet = info["bullet"]
        sm = V.EXPLICIT_SOURCE_RE.search(bullet["text"])
        if not sm:
            continue
        claim = bullet["text"][:sm.start()]
        seg = bullet["text"][sm.end():]
        if V.DERIVATION_CUE_RE.search(claim):
            continue
        data_files = []
        for ref, resolved in _candidate_refs(bullet["text"], artifact,
                                             only_kinds={"path"}):
            path = resolved["path"]
            if not os.path.isfile(path) or not V.DATA_EXT_RE.search(path):
                continue
            if os.path.abspath(path) == os.path.abspath(abs_artifact):
                continue
            if path not in data_files:
                data_files.append(path)
        if not data_files:
            continue
        values = set()
        for path in data_files:
            values |= V.file_numbers(path)
        tokens = V.claim_numbers(claim)
        if not tokens:
            continue
        chosen = None
        for tok in tokens:
            if V.number_present(tok, values):
                chosen = tok
                break
        if chosen is None:
            continue
        decimals = len(chosen.split(".")[1]) if "." in chosen else 0
        if "," in chosen:
            new_tok = "987,654,321"
        elif decimals:
            new_tok = ABSENT_TOKEN + "." + "1" * decimals
        else:
            new_tok = ABSENT_TOKEN
        while V.number_present(new_tok, values):
            new_tok = new_tok + "1"
        idx = claim.find(chosen)
        if idx < 0:
            continue
        new_claim = claim[:idx] + new_tok + claim[idx + len(chosen):]
        new_text = new_claim + bullet["text"][sm.start():]
        return bullet, new_text, {
            "mutation": "replace numeric token %r with absent value %r in a "
                        "plain [observed] claim" % (chosen, new_tok),
            "old": chosen, "new": new_tok,
        }
    return None


def _pick_source_empty(artifact, artifact_lines, flagged):
    for line in sorted(artifact_lines):
        if line in flagged:
            continue
        info = artifact_lines[line]
        if info["tag"] != "observed":
            continue
        bullet = info["bullet"]
        sm = V.EXPLICIT_SOURCE_RE.search(bullet["text"])
        if not sm:
            continue
        prefix = bullet["text"][:sm.start()]
        if prefix.rstrip().endswith("("):
            new_text = prefix + "source: the run in this slice)"
        else:
            new_text = prefix + "source: the run in this slice."
        return bullet, new_text, {
            "mutation": "replace the source text after `source:` with the "
                        "vague phrase 'the run in this slice'",
            "old": bullet["text"][sm.start():],
            "new": new_text[len(prefix):],
        }
    return None


def _pick_inference_uncited(artifact, artifact_lines, flagged):
    for line in sorted(artifact_lines):
        if line in flagged:
            continue
        info = artifact_lines[line]
        if info["tag"] != "inference":
            continue
        bullet = info["bullet"]
        new_text = ("[inference] The result follows directly and holds in "
                    "every case.")
        return bullet, new_text, {
            "mutation": "replace the [inference] bullet with an uncited claim "
                        "(no source, file, section, number or above/from cue)",
            "old": bullet["text"], "new": new_text,
        }
    return None


PICKERS = {
    "missing-path": _pick_missing_path,
    "bad-line": _pick_bad_line,
    "number-mismatch": _pick_number_mismatch,
    "source-empty": _pick_source_empty,
    "inference-uncited": _pick_inference_uncited,
}


def build_seeds():
    """Return (manifest, files): manifest dict and {rel_path: text}."""
    seeds = []
    files = {}
    counter = 0
    for defect_class, expected_rule in CLASSES:
        used_artifacts = set()
        picker = PICKERS[defect_class]
        for artifact in CLEAN_ARTIFACTS:
            if len(used_artifacts) >= 3:
                break
            if artifact in used_artifacts:
                continue
            abs_artifact = os.path.join(REPO_ROOT, artifact)
            if not os.path.isfile(abs_artifact):
                continue
            flagged = _current_lines_with_findings(artifact)
            tagged = _collect_tagged(artifact)
            picked = picker(artifact, tagged, flagged)
            if picked is None:
                continue
            bullet, new_text, meta = picked
            lines = tagged[bullet["line"]]["lines"]
            mutated = _replace_bullet(lines, bullet, new_text)
            seed_rel = "claims-evidence-verifier/seeded/%s/%s.seed" % (
                defect_class, artifact)
            counter += 1
            files[seed_rel] = "\n".join(mutated) + "\n"
            used_artifacts.add(artifact)
            seeds.append({
                "id": "S%02d" % counter,
                "defect_class": defect_class,
                "expected_rule": expected_rule,
                "source_artifact": artifact,
                "source_artifact_sha256": _sha256(abs_artifact),
                "source_line": bullet["line"],
                "seed_file": seed_rel,
                "mutation": meta["mutation"],
                "old": meta["old"],
                "new": meta["new"],
            })
    manifest = {
        "generated_by": "claims-evidence-verifier/make_seeds.py",
        "note": ("15 seeded evidence-link defects, 5 classes x 3 seeds, "
                 "derived deterministically from the frozen clean artifacts."),
        "seeds": seeds,
    }
    return manifest, files


def write_all():
    manifest, files = build_seeds()
    if os.path.isdir(SEEDED_DIR):
        shutil.rmtree(SEEDED_DIR)
    for rel_path, text in sorted(files.items()):
        _write(os.path.join(REPO_ROOT, rel_path), text)
    _write(SEEDS_JSON, json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    frozen = {
        "note": ("Frozen pre-registered artifact set for POC 1 (2026-12-31). "
                 "16 artifacts: README.md + 15 REPORT.md; 15 are clean under "
                 "scripts/claimcheck.py, saturn-interval-energy/REPORT.md has "
                 "a pre-existing missing-claims violation."),
        "all": ALL_ARTIFACTS,
        "clean": CLEAN_ARTIFACTS,
    }
    _write(FROZEN_JSON, json.dumps(frozen, indent=2, sort_keys=True) + "\n")
    return manifest


def main():
    manifest = write_all()
    by_class = {}
    for seed in manifest["seeds"]:
        by_class.setdefault(seed["defect_class"], []).append(seed)
    for defect_class, _rule in CLASSES:
        batch = by_class.get(defect_class, [])
        print("%-18s %d seed(s): %s"
              % (defect_class, len(batch),
                 ", ".join("%s:%d" % (s["source_artifact"], s["source_line"])
                           for s in batch)))
    print("make_seeds.py: %d seeds written under %s"
          % (len(manifest["seeds"]),
             os.path.relpath(SEEDED_DIR, REPO_ROOT)))


if __name__ == "__main__":
    main()
