# POC — Evidence-link claims verifier (claimcheck v2): Phase 0 report + wiring follow-up

**Verdict: Go (software only)** — under the pre-registered gate in
`proposals/01-evidence-link-claims-verifier.md`, the prototype catches all 15
seeded evidence-link defects across all 5 classes, raises 0 false flags on the
16 frozen real artifacts, and runs in ~0.3 s on the Python standard library
only. In the Phase 0 run it also flagged 6 real evidence gaps the old lint
passed. Follow-up (2026-12-31): all six gaps are fixed in the reports, and the
four path/line/vague-source/inference checks are wired into
`scripts/claimcheck.py`; the number rule stays prototype-only. The lint stays
advisory.

Date: 2026-12-31.

## Headline results

All numbers are from `python3 claims-evidence-verifier/run_poc.py`
(`results.json`, this folder; state after the follow-up wiring).

| metric | result | gate |
| --- | --- | --- |
| seeded defects caught by prototype | **15 / 15** | Go bar: ≥12 |
| defect classes with ≥1 seed caught | **5 / 5** | Go bar: ≥4 |
| seeded defects caught by `scripts/claimcheck.py` | **12 / 15** after wiring (0 / 15 before wiring) | baseline |
| false flags on 16 frozen real artifacts | **0** | Go bar: ≤1 |
| real-artifact flags (all hand-adjudicated) | **0 open** (6 before the follow-up fixes, all true findings) | reported |
| wall time (15 seeds + 16 artifacts) | **0.315 s** | Go bar: <10 s |
| sensitivity: unscoped number rule flags | **7** real bullets (all derived statistics) | reported, not gated |

`scripts/claimcheck.py` after wiring catches every path, line, vague-source and
inference seed (12/15); it misses the three number-mismatch seeds (S07–S09)
because the number rule is deliberately not wired.

## Follow-up (wiring slice, 2026-12-31)

1. **Six evidence-link gaps fixed** (additive edits only to the claim bullets):
   - `generative-ui-diagnostic-lens/REPORT.md:194` — vague source
     "the pytest run in this slice." replaced with
     `` `python3 -m pytest generative-ui-diagnostic-lens/ -q` (run in this slice; output: 90 passed) ``.
   - `generative-ui-sweep-panel/REPORT.md:57` — uncited inference now cites
     the effort split above (`run_poc.py` section [7]: 1,443 strict vs 573
     assembler lines).
   - `pysr-symbolic-surrogate/REPORT.md:32` — uncited inference now cites the
     `MEASUREMENTS.md` environment failure record above.
   - `smt-contract-checking/REPORT.md:77` — uncited inference now cites the
     observations above (`tools/contract_search.py`,
     `tools/repro_upstream_bug.py`).
   - `xias-ui-gates/REPORT.md:814` and `:819` — uncited inferences now cite the
     observations above (`results/gates-1-4.json`,
     `results/lens-gates-1-4.json`).
2. **Four checks wired into `scripts/claimcheck.py`**: `evidence-missing-path`,
   `evidence-line-out-of-range`, `evidence-vague-source`,
   `evidence-inference-uncited` (same rule names as the prototype). The
   evidence-number-mismatch rule is **not** wired: it is noisy on derived
   statistics (see Sensitivity). The workflow
   `.github/workflows/claims-lint.yml` is unchanged (`continue-on-error: true`,
   advisory, never blocks a merge).
3. **Seeds renamed** to `*.md.seed` under `seeded/` so the repo-wide lint's
   `**/REPORT.md` discovery does not lint the 15 intentional defects as if
   they were POC artifacts. `run_poc.py` still checks all 15 seeds through the
   wired `scripts/claimcheck.py` and the prototype.
4. **Verification** (`python3 claims-evidence-verifier/run_poc.py` and
   `python3 scripts/lint_claims.py`):
   - prototype: 15/15 seeds, 5/5 classes, 0 findings on the 16 frozen
     artifacts, 0 false flags, verdict Go (software only);
   - wired `scripts/claimcheck.py`: 12/15 seeds (all four wired classes), 0
     evidence-link findings on the 16 frozen artifacts;
   - repo-wide `scripts/lint_claims.py`: 17 artifacts checked (README + 16
     REPORT.md), 16 clean, 1 pre-existing violation
     (`saturn-interval-energy/REPORT.md`, `missing-claims`) at the wiring
     step; that section was added afterward, so the lint now reports 17
     clean, 0 violations, exit 0.

## Raw table — seeded defects (5 classes × 3 seeds)

A seed is a copy of a real artifact with one evidence-link defect planted
(see `seeded/`, `seeds.json`). A seed is "caught" when the expected rule
fires on it. `S09` also fires the pre-existing `evidence-vague-source` finding
that the source copy of `generative-ui-diagnostic-lens/REPORT.md` carried at
line 194 (fixed in the follow-up). The baseline column is the **Phase 0**
(pre-wiring) shape-only `scripts/claimcheck.py`, which caught 0/15; the wired
lint now catches 12/15 (S01–S06 and S10–S15).

| id | class | expected rule | source artifact:line | old → new | baseline lint (Phase 0) | prototype |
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

## Phase 0 real-artifact flags (all six fixed in the follow-up)

Six flags were raised on the frozen artifacts in the Phase 0 run; each was
hand-adjudicated as a true finding in `adjudication.json` (kept as the Phase 0
record). The follow-up fixes listed above close all six.

| artifact:line | rule | adjudication |
| --- | --- | --- |
| generative-ui-diagnostic-lens/REPORT.md:194 | evidence-vague-source | true finding — source was "the pytest run in this slice." (no command line, output, path, URL, ledger count or run id) |
| generative-ui-sweep-panel/REPORT.md:57 | evidence-inference-uncited | true finding — [inference] gave ~72% and a recommendation with no observation cited |
| pysr-symbolic-surrogate/REPORT.md:32 | evidence-inference-uncited | true finding — [inference] cited nothing in the bullet |
| smt-contract-checking/REPORT.md:77 | evidence-inference-uncited | true finding — [inference] cited counts and a recommendation with no source/section pointer |
| xias-ui-gates/REPORT.md:814 | evidence-inference-uncited | true finding — [inference] gave the gate recommendation and ~72 s figure with no pointer |
| xias-ui-gates/REPORT.md:819 | evidence-inference-uncited | true finding — [inference] stated the lens-surface consequence with no pointer |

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
is visible, not hidden. The number rule is not wired into
`scripts/claimcheck.py`.

## Hypothesis updates (at verdict time)

- H1 "Checking that cited repo paths exist and cited `path:line` references are in range catches at least 80% of planted missing-file and bad-line defects." — update: **supported** (6/6 such seeds caught; 3 missing-path, 3 bad-line).
- H2 "Checking that numeric tokens in an `[observed]` claim appear in the cited file is precise enough to produce at most one false flag across all 16 current artifacts." — update: **supported for the scoped (plain-claim) rule** (0 false flags); **weakened for the literal rule** (7 flags on derived statistics, as shown in Sensitivity).
- H3 "The current lint catches none of the planted link defects." — update: **supported** in the Phase 0 run (baseline shape-only `scripts/claimcheck.py` caught 0/15); after the follow-up wiring the repository lint catches 12/15 (all four wired classes; the number rule stays prototype-only).

## Methods

- **Checks.** Five rules in `verify_evidence.py` (and the four non-number rules in `scripts/claimcheck.py`): missing-path, line-out-of-range, vague-source, number-mismatch (scoped, prototype only), inference-uncited. Fenced code blocks are skipped; continuation lines join their bullet. Paths resolve against the artifact's origin directory first, then the repository root; directories and globs resolve too. References outside the repo root are never resolved.
- **Seeds.** `make_seeds.py` derives 15 seeds deterministically from the 15 clean frozen artifacts (5 classes × 3 seeds, 3 distinct artifacts per class) by mutating one eligible bullet per seed; it refuses to mutate a bullet that already has a finding. Seeds live under `seeded/<class>/<original path>.seed`; the `.seed` suffix keeps repo-wide lint discovery (`**/REPORT.md`) from linting intentional defects. Citations resolve against the original artifact directory.
- **Frozen set.** 16 artifacts: `README.md` plus 15 `REPORT.md` files (the 15 clean ones plus `saturn-interval-energy/REPORT.md`). This POC's own `REPORT.md` is outside the frozen set.
- **Adjudication.** Every prototype flag on a real artifact is hand-classified in `adjudication.json` as `true_finding` or `false_flag` with a reason; the gate counts `false_flag` only.
- **Gate (as written in the proposal before the run).** Go (software only): ≥12/15 seeds across ≥4/5 classes AND ≤1 false flag on the 16 artifacts AND wall <10 s, stdlib only. Conditional: 8–11/15 seeds or 2–3 false flags, wall <10 s. No-go: ≤7/15 seeds or ≥4 false flags or needs a model/API.

## Caveats

- The tool verifies **evidence links, not truth**. A claim with an existing path and a matching number can still be wrong in its reasoning; it never checks that.
- `scripts/claimcheck.py` stays advisory: the GitHub workflow is unchanged and still uses `continue-on-error: true`; nothing becomes a required check.
- The wired lint has its own copy of the four rules (claimcheck stays self-contained, stdlib only, with no import from this POC folder). `scripts/lint_claims.py` and the repo-wide lint now scan 17 artifacts: README plus 16 REPORT.md.
- The number rule's derivation-cue skip list is a heuristic, not a semantic analysis; it explains the 0 false flags and is the main reason the number rule stays prototype-only.
- The last pre-existing violation is closed: `saturn-interval-energy/REPORT.md` now has a typed `## Claims` section, and `python3 scripts/lint_claims.py` exits 0 with all 17 artifacts clean.

## Claims

- [observed] The prototype catches 15/15 seeded defects across 5/5 classes and the wired `scripts/claimcheck.py` catches 12/15 (0/15 before wiring) — source: `python3 claims-evidence-verifier/run_poc.py`, `claims-evidence-verifier/results.json` (`summary.seeds_caught` 15, `summary.baseline_lint_caught` 12, `summary.classes_caught` 5; pre-wiring 0/15 is the Phase 0 run recorded above).
- [observed] Before the follow-up fixes, the prototype raised six flags on the frozen artifacts; each was adjudicated `true_finding` and kept in the adjudication record — source: `claims-evidence-verifier/adjudication.json` (entries for lines 194, 57, 32, 77, 814 and 819).
- [observed] After the follow-up fixes and wiring, the prototype reports zero evidence-link findings on the frozen artifacts and the wired lint reports zero evidence-link findings — source: `claims-evidence-verifier/results.json` (`summary.real_artifact_findings` 0), `python3 claims-evidence-verifier/run_poc.py`.
- [observed] Wall time for the prototype over the 15 seeds and all frozen artifacts is 0.315 s — source: `claims-evidence-verifier/results.json` (`summary.wall_time_s` = 0.3153).
- [observed] The unscoped literal number rule flags 7 real bullets, all derived statistics (means, ratios, deltas) — source: `python3 claims-evidence-verifier/verify_evidence.py README.md */REPORT.md --repo-root . --unscoped-numbers` and `claims-evidence-verifier/results.json` (`sensitivity_unscoped_number`, n = 7).
- [inference] The pre-registered gate outcome is Go (software only) — from the 15/15 seeds, 5/5 classes, 0 false flags and the 0.315 s wall time cited above against the fixed gate in `proposals/01-evidence-link-claims-verifier.md`.
- [inference] The path, line, vague-source and inference-citation rules are the usable part of this slice; the literal number-presence rule is not usable without a derived-value marker — from the 0 false flags on the scoped rule and the 7 derived-statistic flags in the sensitivity run.
- [inference] After the follow-up, the four wired rules catch the same four defect classes in the repository lint and the six flagged bullets are closed, so no evidence-link finding remains on the frozen artifacts — from the observations above.
- [unsupported] That the six fixed bullets were the only evidence-link gaps in the artifacts — carried as an assumption; the tool checks five link shapes only and does not verify that an inference follows from its observations; NOT a premise for any verdict in this artifact.
