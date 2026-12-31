# POC — Evidence-link claims verifier (claimcheck v2): Phase 0 report

**Verdict: Go (software only)** — under the pre-registered gate in
`proposals/01-evidence-link-claims-verifier.md`, the prototype catches all 15
seeded evidence-link defects across all 5 classes (the current shape-only
claims lint catches 0/15), raises 0 false flags on the 16 frozen real
artifacts, and runs in ~0.25 s on the Python standard library only. It also
flags 6 real evidence gaps the current lint passes, all adjudicated as true
findings. "Software only" because this is a report-only prototype: it is not
wired into `scripts/claimcheck.py` or the advisory workflow.

Date: 2026-12-31.

## Headline results

All numbers are from `python3 claims-evidence-verifier/run_poc.py`
(`results.json`, this folder).

| metric | result | gate |
| --- | --- | --- |
| seeded defects caught by prototype | **15 / 15** | Go bar: ≥12 |
| defect classes with ≥1 seed caught | **5 / 5** | Go bar: ≥4 |
| seeded defects caught by current `scripts/claimcheck.py` | **0 / 15** | baseline |
| false flags on 16 frozen real artifacts | **0** | Go bar: ≤1 |
| real-artifact flags (all hand-adjudicated) | **6** (6 true findings, 0 false flags) | reported |
| wall time (15 seeds + 16 artifacts) | **0.25 s** | Go bar: <10 s |
| sensitivity: unscoped number rule flags | **7** real bullets (all derived statistics) | reported, not gated |

## Raw table — seeded defects (5 classes × 3 seeds)

A seed is a copy of a real artifact with one evidence-link defect planted
(see `seeded/`, `seeds.json`). A seed is "caught" when the expected rule
fires on it. `S09` also fires the pre-existing `evidence-vague-source`
finding that the source copy of `generative-ui-diagnostic-lens/REPORT.md`
carries at line 194.

| id | class | expected rule | source artifact:line | old → new | baseline lint | prototype |
| --- | --- | --- | --- | --- | --- | --- |
| S01 | missing-path | evidence-missing-path | address-to-bem-roofer/REPORT.md:120 | `queries/tnm_lpc_*.json` → `does/not/exist.json` | missed | caught |
| S02 | missing-path | evidence-missing-path | check-answerable/REPORT.md:162 | `check-answerable/frozen_questions.json` → `does/not/exist.json` | missed | caught |
| S03 | missing-path | evidence-missing-path | code-mode-mcp/REPORT.md:128 | `code-mode-mcp/results.json` → `does/not/exist.json` | missed | caught |
| S04 | bad-line | evidence-line-out-of-range | address-to-bem-roofer/REPORT.md:120 | `queries/coverage_results.json` → `:99999` | missed | caught |
| S05 | bad-line | evidence-line-out-of-range | check-answerable/REPORT.md:162 | `check-answerable/frozen_questions.json` → `:99999` | missed | caught |
| S06 | bad-line | evidence-line-out-of-range | code-mode-mcp/REPORT.md:128 | `code-mode-mcp/results.json` → `:99999` | missed | caught |
| S07 | number-mismatch | evidence-number-mismatch | check-answerable/REPORT.md:162 | `24` → `987654321` | missed | caught |
| S08 | number-mismatch | evidence-number-mismatch | code-mode-mcp/REPORT.md:129 | `15` → `987654321` | missed | caught |
| S09 | number-mismatch | evidence-number-mismatch | generative-ui-diagnostic-lens/REPORT.md:190 | `14` → `987654321` | missed | caught |
| S10 | source-empty | evidence-vague-source | address-to-bem-roofer/REPORT.md:120 | source → `the run in this slice` | missed | caught |
| S11 | source-empty | evidence-vague-source | check-answerable/REPORT.md:162 | source → `the run in this slice` | missed | caught |
| S12 | source-empty | evidence-vague-source | code-mode-mcp/REPORT.md:128 | source → `the run in this slice` | missed | caught |
| S13 | inference-uncited | evidence-inference-uncited | check-answerable/REPORT.md:167 | inference → uncited claim | missed | caught |
| S14 | inference-uncited | evidence-inference-uncited | drawing-verifier/REPORT.md:693 | inference → uncited claim | missed | caught |
| S15 | inference-uncited | evidence-inference-uncited | federated-calibration/REPORT.md:272 | inference → uncited claim | missed | caught |

## Real-artifact flags (16 frozen artifacts)

Six flags; every one is adjudicated in `adjudication.json`:

| artifact:line | rule | adjudication |
| --- | --- | --- |
| generative-ui-diagnostic-lens/REPORT.md:194 | evidence-vague-source | true finding — source is "the pytest run in this slice." (no command line, output, path, URL, ledger count or run id; the claim prose carries the command and output, the source clause does not) |
| generative-ui-sweep-panel/REPORT.md:57 | evidence-inference-uncited | true finding — [inference] gives ~72% and a recommendation with no observation cited |
| pysr-symbolic-surrogate/REPORT.md:32 | evidence-inference-uncited | true finding — [inference] cites nothing in the bullet (MEASUREMENTS.md is cited only in the previous bullet) |
| smt-contract-checking/REPORT.md:77 | evidence-inference-uncited | true finding — [inference] cites counts and a recommendation with no source/section pointer |
| xias-ui-gates/REPORT.md:814 | evidence-inference-uncited | true finding — [inference] gives the gate recommendation and ~72 s figure with no pointer |
| xias-ui-gates/REPORT.md:819 | evidence-inference-uncited | true finding — [inference] states the lens-surface consequence with no pointer |

No missing-path or line-out-of-range flag fires on the real artifacts: the one
real `path:line` citation (`generative-ui-diagnostic-lens/renderer.py:112`,
323 lines) is in range, and every cited path/dir/glob resolves.

## Sensitivity — the unscoped number rule

The brief named numeric-token checking. Run literally on all `[observed]`
claims (no derivation-cue scope; `--unscoped-numbers`), the rule raises **7**
flags on real artifacts:

| artifact:line | numeric tokens absent from the cited file |
| --- | --- |
| code-mode-mcp/REPORT.md:130 | 1.165, 1.702 (wall-time values in prose) |
| ss-dfa-surrogate-poc/REPORT.md:225 | 1.457, 0.662, 0.041, 0.051 |
| ss-dfa-surrogate-poc/REPORT.md:226 | 2.20 |
| ss-dfa-surrogate-poc/REPORT.md:227 | 0.355, 0.008, 0.271, 0.020, 0.236, 0.007, 1.108, 0.628 |
| ss-dfa-surrogate-poc/REPORT.md:229 | 0.026, 12.5 |
| world-model-hvac-control/REPORT.md:498 | 42.1 (computed energy delta) |
| world-model-hvac-control/REPORT.md:499 | 42.1 (computed energy delta) |

Each flagged number is a derived statistic (mean, ratio, or delta): the
ss-dfa bullets explicitly cite "per-seed `rollout.temp.rmse`", and the means
and ratios are computed from those per-seed values. Under the brief's H2 the
literal rule would fail the gate (≥4 false flags). The shipped rule therefore
checks only plain, non-derived numeric claims (derivation cue list in
`verify_evidence.py`), and this sensitivity row is reported so the limitation
is visible, not hidden. A stricter "number must appear in the cited file"
rule is **not** recommended without a marker for derived values.

## Hypothesis updates (at verdict time)

- H1 "Checking that cited repo paths exist and cited `path:line` references are in range catches at least 80% of planted missing-file and bad-line defects." — update: **supported** (6/6 such seeds caught; 3 missing-path, 3 bad-line).
- H2 "Checking that numeric tokens in an `[observed]` claim appear in the cited file is precise enough to produce at most one false flag across all 16 current artifacts." — update: **supported for the scoped (plain-claim) rule** (0 false flags); **weakened for the literal rule** (7 flags on derived statistics, as shown in Sensitivity).
- H3 "The current lint catches none of the planted link defects." — update: **supported** (baseline `scripts/claimcheck.py` caught 0/15).

## Methods

- **Checks.** Five rules in `verify_evidence.py`: missing-path, line-out-of-range, vague-source, number-mismatch (scoped), inference-uncited. Fenced code blocks are skipped; continuation lines join their bullet. Paths resolve against the artifact's origin directory first, then the repository root; directories and globs resolve too. References outside the repo root are never resolved.
- **Seeds.** `make_seeds.py` derives 15 seeds deterministically from the 15 clean frozen artifacts (5 classes × 3 seeds, 3 distinct artifacts per class) by mutating one eligible bullet per seed; it refuses to mutate a bullet that already has a finding. Seeds live under `seeded/<class>/<original path>`; citations resolve against the original artifact directory.
- **Frozen set.** 16 artifacts: `README.md` plus 15 `REPORT.md` files (the 15 clean ones plus `saturn-interval-energy/REPORT.md`). This POC's own `REPORT.md` is outside the frozen set.
- **Adjudication.** Every prototype flag on a real artifact is hand-classified in `adjudication.json` as `true_finding` or `false_flag` with a reason; the gate counts `false_flag` only.
- **Gate (as written in the proposal before the run).** Go (software only): ≥12/15 seeds across ≥4/5 classes AND ≤1 false flag on the 16 artifacts AND wall <10 s, stdlib only. Conditional: 8–11/15 seeds or 2–3 false flags, wall <10 s. No-go: ≤7/15 seeds or ≥4 false flags or needs a model/API.

## Caveats

- The tool verifies **evidence links, not truth**. A claim with an existing path and a matching number can still be wrong in its reasoning; it never checks that.
- It is not wired into `scripts/claimcheck.py`, `scripts/lint_claims.py`, or the advisory workflow; this slice is report-only. The six real findings are recommendations for a separate cleanup, not edits to other POCs in this PR.
- The number rule's derivation-cue skip list is a heuristic, not a semantic analysis; it explains the 0 false flags and is the main reason the unscoped rule is reported separately.
- Single-digit integers (`3`, `5`) and percentages are not number-checked; central claims with small counts are covered only by presence of their source path.
- The frozen artifact set is a snapshot (2026-12-31); the repo-wide lint now also scans this POC's `REPORT.md`.
- Pre-existing and untouched: `python3 scripts/lint_claims.py` still exits 1 on `saturn-interval-energy/REPORT.md` (`missing-claims`), which this POC does not modify.

## Claims

- [observed] The prototype catches 15/15 seeded defects across 5/5 classes and the current claims lint catches 0/15 — source: `python3 claims-evidence-verifier/run_poc.py`, `claims-evidence-verifier/results.json` (`summary.seeds_caught` 15, `summary.baseline_lint_caught` 0).
- [observed] The prototype raises 6 flags on the 16 frozen real artifacts and every flag is adjudicated `true_finding` in `adjudication.json`, with 0 false flags — source: `claims-evidence-verifier/adjudication.json` (6 entries), `claims-evidence-verifier/results.json` (`summary.real_artifact_findings` 6, `summary.real_false_flags` 0).
- [observed] Wall time for the prototype over 15 seeds and 16 artifacts is 0.25 s — source: `claims-evidence-verifier/results.json` (`summary.wall_time_s` = 0.2483).
- [observed] The unscoped literal number rule flags 7 real bullets, all derived statistics (means, ratios, deltas) — source: `python3 claims-evidence-verifier/verify_evidence.py README.md */REPORT.md --repo-root . --unscoped-numbers` and `claims-evidence-verifier/results.json` (`sensitivity_unscoped_number`, n = 7).
- [inference] The pre-registered gate outcome is Go (software only) — from the 15/15 seeds, 5/5 classes, 0 false flags and 0.25 s wall time cited above against the fixed gate in `proposals/01-evidence-link-claims-verifier.md`.
- [inference] The path, line, vague-source and inference-citation rules are the usable part of this slice; the literal number-presence rule is not usable without a derived-value marker — from the 0 false flags on the scoped rule and the 7 derived-statistic flags in the sensitivity run.
- [unsupported] That the six flagged bullets are the only evidence-link gaps in the artifacts — carried as an assumption; the tool checks five link shapes only and does not verify that an inference follows from its observations; NOT a premise for any verdict in this artifact.
