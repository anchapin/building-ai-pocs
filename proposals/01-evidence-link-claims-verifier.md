# Proposal 1 — Evidence-link claims verifier (claimcheck v2)

Status: Implemented — Go (software only); see `claims-evidence-verifier/REPORT.md`. Type: new POC (repo tooling). Estimated effort: 8–12 h.
Needs: Python standard library and this repository only. No LLM, no network.

## Question

Does a deterministic verifier that resolves the evidence an `[observed]` claim
cites — repo path exists, cited line exists, a cited number matches the cited
file — catch planted evidence defects that the current shape-only claims lint
misses, while flagging at most one of the 16 clean/dirty artifacts today?

## Why the repository points here

- `scripts/claimcheck.py` checks four rules only: missing `## Claims`,
  untagged bullet, `[observed]` without a source, and `[unsupported]` in a
  verdict/ask position. "Has a source" is a regex match: any non-space text
  after `source:` passes (`scripts/claimcheck.py:65`, `scripts/claimcheck.py:103`).
- A claim like `[observed] temperature rose 3.2 C — source: results/run.json`
  passes even when `results/run.json` does not exist, has no such number, or
  the file is from another POC.
- At review time (2026-12-31) `python3 scripts/lint_claims.py` found 15 of 16
  artifacts clean and one violation (missing Claims section in
  `saturn-interval-energy/REPORT.md`); the Saturn section and the evidence-link
  gap are fixed in the follow-up. The lint is advisory and never blocks a merge.

## Hypotheses

- H1: Checking that cited repo paths exist and cited `path:line` references
  are in range catches at least 80% of planted missing-file and bad-line
  defects.
- H2: Checking that numeric tokens in an `[observed]` claim appear in the
  cited file is precise enough to produce at most one false flag across all
  16 current artifacts.
- H3: The current lint catches none of the planted link defects (it only sees
  shape violations).

## Phase 0 (slice 1) — builds this, in one day

1. **Seeded defect set.** Script mutations of the 15 currently clean real
   artifacts into a `seeded/` folder. Five classes, 3 seeds each = 15 defects:
   - `missing-path`: replace the cited path with `does/not/exist.json`;
   - `bad-line`: keep the path but set the line number past EOF;
   - `number-mismatch`: change a number in the claim so it is absent from the
     cited file;
   - `source-empty`: leave `source:` with only a vague phrase and no
     resolvable path/command/URL;
   - `inference-uncited`: an `[inference]` bullet with no observation cited.
   Each seed records its source artifact, line, and expected rule.
2. **Prototype** `verify_evidence.py` (stdlib only, report-only, exit 1 on
   findings). It parses `## Claims` bullets, extracts backticked repo-relative
   paths (with optional `:line`), and checks existence and line range; for
   JSON/CSV/MD cited files, checks numeric tokens; flags the two other classes
   with conservative rules.
3. **Measurement.** Run the current `scripts/claimcheck.py` and the prototype
   on the 15 seeds and on all 16 real artifacts. Print per-class recall,
   per-artifact false flags, and wall time. Every prototype flag on a real
   artifact is adjudicated by hand and listed.

## Pre-registered gate (fixed before the run)

- **Go (software only)**: prototype catches ≥12/15 seeds across ≥4 of 5
  classes AND produces ≤1 false flag on the 16 real artifacts AND wall time
  <10 s on stdlib only.
- **Conditional**: catches 8–11/15 seeds, or 2–3 false flags, with wall time
  <10 s.
- **No-go**: catches ≤7/15 seeds, or ≥4 false flags, or needs a model/API to
  reach the bar.

## Anti-goals and limits

- It verifies **evidence links**, not truth. A claim with a real path and a
  real number can still be a wrong inference; the tool never decides that.
- It must not replace human adjudication or block merges. Keep the existing
  advisory workflow.
- No LLM in the pass/fail path; no change to `scripts/claimcheck.py` in this
  slice — the prototype is standalone and compared against it.

## Claims

- [observed] The claims checker's source test is a regex requiring non-space text after `source:` — source: `scripts/claimcheck.py:65` and `scripts/claimcheck.py:103`.
- [observed] The repo-wide lint checks 16 artifacts, 15 clean and 1 FAIL (`saturn-interval-energy/REPORT.md`, `missing-claims`), exit 1 — source: `python3 scripts/lint_claims.py` (run 2026-12-31, before the follow-up fixes).
- [inference] Because the current lint is shape-only and the artifacts are all in-repo markdown, a deterministic link checker can be measured with seeded mutations and no external data — from the two observations above.
- [unsupported] That the prototype will reach the Go bar — carried as an assumption; NOT a premise for any verdict in this artifact.
