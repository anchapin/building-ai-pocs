# Proposal 2 — Finish the SMT leg on the drawing-verifier geometry slice

Status: Proposed. Type: resolve a recorded Conditional. Estimated effort: 8–12 h.
Needs: `crosshair-tool` + `z3-solver` installable (PyPI or wheel cache).

## Question

In an environment where CrossHair and Z3 install, does symbolic execution
find a reachable counterexample on the `drawing-verifier` geometry slice that
the bounded 50 mm grid and Hypothesis search missed, and can it prove the
clean functions clean within a fixed time budget?

## Why the repository points here

- `smt-contract-checking/REPORT.md` records **Conditional (env-blocked)**:
  the SMT leg never ran because PyPI was unreachable in the worker sandbox.
- The fallback bounded grid search already found 2,605 `overlap_flag`
  violations, classified as 1,263 real-bug inputs and 1,342 contract-error
  inputs, and one real upstream bug: a true 0.020 m overlap with a 0.050 m
  tolerance is reported as a 9.960 m overlap by `drawing-verifier/checker.py`.
- Five tests are xfailed on known contract/bug cases; the slice suite is 21
  passed, 5 xfailed.
- This is the cheapest open Conditional: the code and contracts already exist.

## Hypotheses

- H1: CrossHair completes on all 8 slice functions within the time budget.
- H2: CrossHair finds at least one reachable counterexample the grid missed,
  or proves a function clean where the grid and Hypothesis only sampled.
- H3: The `glazed_area` contract error (missing precondition that upstream
  `validate_model` enforces) disappears when the precondition is added in a
  copy, without losing reachable counterexamples.

## Phase 0 (slice 1)

0. **Environment probe first (0.5 h).** Try to install `crosshair-tool` and
   `z3-solver` in a fresh venv. If the install fails, stop and record
   **Blocked (environment)** — do not spend more than the probe on it.
1. Run the recorded `tools/run_crosshair.sh` invocation on `contracts.py` /
   `geometry_slice.py` with a fixed per-function time budget (e.g. 60 s,
   total <15 min).
2. Compare every CrossHair counterexample against the grid results
   (`tools/contract_search.py`): new reachable bug, known real bug, or
   contract error.
3. Apply only the contract-precondition correction in a copy; re-run. File
   the upstream overlap bug against `drawing-verifier/checker.py` separately —
   do not fix upstream in this POC.
4. Optionally run the same setup on the full `checker.py` functions if time
   remains; report that as a second table, not as the gate.

## Pre-registered gate (fixed before the run)

- **Go**: all 8 slice functions finish within budget AND (≥1 new reachable
  counterexample OR ≥5 of 8 functions reported clean with no false alarm),
  with the precondition-corrected copy passing its tests.
- **Conditional**: 5–7 functions finish and only known counterexamples are
  found.
- **No-go**: ≥4 of 8 functions time out, or CrossHair reports only inputs the
  grid already found.
- **Blocked (environment)**: the packages cannot be installed; allowed
  outcome, recorded with the install output.

## Anti-goals

- No change to `drawing-verifier/` in this POC; the upstream bug stays a
  separate issue.
- No weakening contracts to get a clean run; any contract edit is recorded
  with the reason.

## Claims

- [observed] `smt-contract-checking` is recorded Conditional (env-blocked) because CrossHair/Z3 could not be installed — source: `smt-contract-checking/REPORT.md:3-7`.
- [observed] The bounded grid search found 1,263 real-bug and 1,342 contract-error `overlap_flag` violations, and the upstream reproduction emits a 9.960 m overlap for a true 0.020 m overlap under a 0.050 m tolerance — source: `smt-contract-checking/REPORT.md` (Claims section, commands re-run by the supervisor).
- [observed] The slice test suite is 21 passed, 5 xfailed — source: `smt-contract-checking/REPORT.md` (Claims section).
- [inference] Because the contracts and tools already exist, the missing evidence is only the SMT run, so a probe-first slice resolves the Conditional at low cost — from the observations above.
- [unsupported] That CrossHair will produce a new counterexample or prove clean functions clean — carried as an assumption; NOT a premise for any verdict in this artifact.
