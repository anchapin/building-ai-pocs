# Proposals — repository review and six new POC ideas

Date: 2026-12-31. Status: **proposals** — five briefs only; proposal 1 is now
implemented as `claims-evidence-verifier/` (Go (software only)).
Each brief below follows the repository rules: one narrow question, fixed
baselines, and a go/no-go gate written before any result is seen. A POC starts
from its brief as a new slice issue and lands as its own folder with code,
tests, and a `REPORT.md` that leads with one label.

## 1. What the review found

### Strengths

- The fixed-gate discipline is real and produces recorded negative results:
  SS-DFA (No-go), neural-operator surrogate (No-go), world-model HVAC control
  (No-go), federated calibration (No-go), Saturn encoder (Kill). Losers are
  kept with their numbers, not deleted.
- Evidence discipline is improving: supervisor re-runs and typed `## Claims`
  are present in most reports.
- Cheap deterministic checks have the best hit rate so far: the symbolic
  drawing checker found real classes of injected errors; the media QA floor
  caught all 5 seeded defect kinds; the answerable table agreed 24/24.

### Gaps that the new ideas target

1. **Claims lint was shape-only and advisory (addressed in the follow-up).**
   At review time `python3 scripts/lint_claims.py` checked 16 files and
   reported 15 clean, 1 FAIL: `saturn-interval-energy/REPORT.md` had no
   `## Claims` section (exit 1). The checker also accepted any text after
   `source:` (`scripts/claimcheck.py:65`, `scripts/claimcheck.py:103`) — it
   never checked that a cited path exists, that a cited line exists, or that a
   cited number matches the cited file. That is the gap Idea 1 tested; four
   evidence-link checks are now wired into `scripts/claimcheck.py`, and the
   Saturn report now has a typed `## Claims` section. The lint stays advisory.
2. **The POC status board is stale.**
   The root `README.md` POC table has 8 rows (`README.md:49-56`), and its
   closing note (`README.md:58`) says every POC is closed except
   `drawing-verifier/` plus two not-started POCs. Ten existing POC folders are
   absent from the table and have their own recorded verdicts or statuses:
   `address-to-bem-roofer`, `check-answerable`, `code-mode-mcp`,
   `generative-ui-diagnostic-lens`, `generative-ui-sweep-panel`,
   `media-qa-gate`, `pysr-symbolic-surrogate`, `saturn-interval-energy`,
   `smt-contract-checking`, `xias-ui-gates`.
3. **Several recorded open gaps are still open.**
   - `smt-contract-checking` is Conditional only because CrossHair/Z3 could
     not be installed; the bounded search already found a real upstream
     overlap bug (`0.020 m` true overlap reported as `9.960 m`).
   - `generative-ui-sweep-panel` is Conditional because solver-run
     equivalence was never observed (Fluxion is not in this repo).
   - `address-to-bem-roofer` Phase 0 is PROCEED with two committed CityJSON
     outputs, but Phase 1 (CityJSON to simulation) was never started.
   - `world-model-hvac-control` and `saturn-interval-energy` produce findings
     that suggest next questions (forecast error vs model error; cross-home
     transfer of a change-point baseline).
4. **Two POCs do not reproduce from a fresh clone.**
   `code-mode-mcp/README.md:23` hardcodes
   `/home/hatch/workspace/fixtrees/bap50-venv/bin/python` and
   `code-mode-mcp/README.md:13` points to a server outside the repo;
   `address-to-bem-roofer/REPORT.md:154` and `REPORT.md:222` hardcode
   `/home/alex/muse-workers/...`. A fresh-clone run needs edits. The other
   POCs are not checked here (that could be a small side task, not a POC).

## 2. The six proposed ideas (ranked by value per hour)

| # | Brief | Type | Phase 0 effort | Needs |
| --- | --- | --- | --- | --- |
| 1 | [Evidence-link claims verifier](01-evidence-link-claims-verifier.md) | New — repo tooling | 8–12 h | stdlib only, in-repo data |
| 2 | [SMT leg completion](02-smt-leg-completion.md) | Resolve a Conditional | 8–12 h | CrossHair + Z3 install |
| 3 | [MPC forecast-error break-even](03-mpc-forecast-error-breakeven.md) | New — building control | 20–30 h | CityLearn + RESStock sets |
| 4 | [Cross-home baseline transfer](04-cross-home-baseline-transfer.md) | New — building analytics | 20–30 h | REFIT download |
| 5 | [CityJSON-to-simulation round trip](05-cityjson-to-simulation-roundtrip.md) | Close address-to-bem Phase 1 | 25–40 h | EnergyPlus / OpenStudio |
| 6 | [Sweep-panel solver round trip](06-sweep-panel-solver-roundtrip.md) | Close sweep-panel Conditional | 15–25 h | Fluxion checkout |

Ideas 1 and 2 are cheap enough to run as a single slice each. Ideas 3–6 need
an external data set or engine; each brief names the Blocked (environment)
outcome explicitly so an unavailable engine is recorded, not hidden.

The two existing not-started POCs (`local-first-building-agent/`,
`photo-to-bem-capture/`) remain open and are not re-proposed here.

## 3. How to start one

1. Open an issue that copies the brief's question, baselines, and gate
   verbatim (the gate must not change after results exist).
2. Create `<poc-folder>/` with code, tests, `README.md`, and `REPORT.md`.
3. Run `python3 scripts/claimcheck.py lint <every new markdown file>` and
   `python3 scripts/lint_claims.py` before opening the PR.
4. Record the verdict leading `REPORT.md` with exactly one of the four labels
   in the root README.

## Claims

- [observed] The repo-wide claims lint checks 17 artifacts, reports 17 clean and 0 violations, exit 0 — source: `python3 scripts/lint_claims.py` (run 2026-12-31, after wiring the evidence-link checks, adding `claims-evidence-verifier/`, and adding a typed `## Claims` section to `saturn-interval-energy/REPORT.md`).
- [observed] The root README POC table has 8 rows and the closing note claims all POCs are closed except `drawing-verifier/` plus two not-started POCs — source: `README.md:49-58`.
- [observed] Ten POC folders with their own reports are missing from the root README table (photo-to-bem-capture has no folder) — source: `ls -d */` (18 entries before `proposals/` existed: 17 POC folders plus `scripts/`) compared with `README.md:49-56` (8 rows).
- [observed] The claims checker accepts any non-space text after `source:` — source: `scripts/claimcheck.py:65` and `scripts/claimcheck.py:103`.
- [observed] Reproduce commands in two POCs hardcode absolute home paths — source: grep `-rI "/home/" --include="*.md" --include="*.py" --include="*.sh"` (16 matching lines across 9 files; e.g. `code-mode-mcp/README.md:23`, `address-to-bem-roofer/REPORT.md:222`).
- [inference] The cheap deterministic checks (symbolic verifier, media pixel floor, answerable table) have produced the most reproducible value so far, so the top two ranked ideas are also deterministic and stdlib/offline where possible — from the observations above.
- [unsupported] That any of the six ideas will pass its gate — carried as an assumption; this document is a proposal, NOT a premise for any verdict in this artifact.
