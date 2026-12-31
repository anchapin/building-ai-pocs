# Proposal 6 — Sweep-panel solver round trip with Fluxion

Status: Proposed. Type: close the recorded Conditional of
`generative-ui-sweep-panel`. Estimated effort: 15–25 h.
Needs: a Fluxion checkout and a runnable simulation path (external repo).

## Question

When a generated sweep configuration passes the strict schema layer and is
applied through Fluxion's real simulation path, does the resulting run equal
the run from the hand-written configuration, and does every invalid value
still get rejected before it reaches the solver?

## Why the repository points here

- `generative-ui-sweep-panel/REPORT.md` is **Conditional**: configuration
  equivalence is 5/5 byte-for-byte (SHA-256 identical), 14/14 panel bindings
  valid, 33/33 adversarial configs rejected, but solver-run equivalence was
  not observed because Fluxion is not in this repo.
- The same POC found the strict schema layer dominated the build effort and
  recommended treating the schema as the Fluxion feature first.
- `retrofit-copilot` and the diagnostic lens POCs also connect to Fluxion
  results, so the round trip is reusable across POCs.

## Hypotheses

- H1: Generated and hand-written equivalent configurations produce run
  outputs equal within the pre-registered tolerance (or byte-identical) on
  the frozen 5-configuration set.
- H2: All 33 adversarial configurations are rejected at the schema layer and
  none reaches the solver command.
- H3: The strict schema layer is the part that must live in Fluxion; panel
  generation remains cheap and replaceable.

## Pre-registered definitions

- **Equivalence tolerance**: numeric output fields relative difference
  ≤1e-9 (effectively byte-identical after canonical JSON), because both
  configurations encode the same 15 frozen parameter values.
- **Rejection**: the generated configuration is refused before the Fluxion
  simulation starts; the refusal reason cites the offending field.

## Phase 0 (slice 1)

1. **Environment probe first.** Clone Fluxion at a pinned commit; run its
   smallest documented simulation to confirm it runs here. If it cannot run
   in the VM, stop and record **Blocked (environment)**.
2. For each of the 5 frozen equivalent configurations, write both the
   generated and the hand-written config, apply through Fluxion, run the
   fixed simulation, and compare canonical output JSON fields.
3. Replay the 33 adversarial configs against the schema-to-Fluxion boundary
   and record how many are rejected before any solver process starts.
4. Report wall time for the strict layer vs panel generation separately.

## Pre-registered gate (fixed before the run)

- **Go**: 5/5 generated configs match the hand-written run within tolerance
  AND 33/33 invalid configs are rejected before the solver starts.
- **Conditional**: 5/5 match, but 1–2 invalid configs are only caught by
  Fluxion itself rather than the schema layer (still rejected, late).
- **No-go**: any generated config silently diverges from the hand-written
  run, OR ≥1 invalid config reaches the solver and produces a run.
- **Blocked (environment)**: Fluxion cannot be checked out or run; recorded.

## Anti-goals

- No generated code is executed; the panel remains spec-only.
- No protocol adoption (A2UI / AG-UI / MCP Apps).
- Do not tune parameters to force equivalence; the 15 values are frozen.

## Claims

- [observed] The sweep panel is Conditional: configuration equivalence is 5/5 byte-for-byte with SHA-256 shown, panel binding validity is 14/14, and 33/33 adversarial configs are rejected — source: `generative-ui-sweep-panel/README.md` and `generative-ui-sweep-panel/REPORT.md` (Headline results).
- [observed] Solver-run equivalence was not observed because Fluxion is not in this repository — source: `generative-ui-sweep-panel/REPORT.md:3-5`.
- [inference] Because the configuration layer is already proven equivalent, the only missing evidence is the solver run, so this POC tests a boundary rather than building a new panel — from the observations above.
- [unsupported] That Fluxion's simulation path can run in the POC environment — carried as an assumption; a failed probe is a recorded Blocked outcome, NOT a premise for any verdict in this artifact.
