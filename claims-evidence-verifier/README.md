# claims-evidence-verifier — evidence-link checks on top of the claims lint

Phase 0 slice of proposal 1 (`proposals/01-evidence-link-claims-verifier.md`).
**Verdict: Go (software only)** — see `REPORT.md`.

`scripts/claimcheck.py` checks claim *shape* (is the tag there? does a
`source:` exist at all?). This prototype checks the *evidence links* the
README's claim-typing rules require. It is Python standard library only and
has no LLM in any path. Follow-up (2026-12-31): the four path, line,
vague-source and inference-uncited rules are now wired into
`scripts/claimcheck.py` (which stays advisory); the number rule remains
prototype-only.

## Rules

| Rule | Fires when | In `scripts/claimcheck.py` |
| --- | --- | --- |
| `evidence-missing-path` | a cited repo path, directory, or glob does not resolve (artifact directory first, then repo root) | wired |
| `evidence-line-out-of-range` | a cited `path:line` is past EOF or before line 1 | wired |
| `evidence-vague-source` | an `[observed]` source segment has no cited path, URL, `n = N`, run/PR id, or backticked command | wired |
| `evidence-number-mismatch` | a number in a plain (non-derived) `[observed]` claim is absent from the cited data file(s); claims with derivation cues (`mean`, `%`, `±`, `×`, `vs`, `→`, `ratio`, change words) are skipped on purpose | prototype only |
| `evidence-inference-uncited` | an `[inference]` bullet cites no observation (no `source:`, URL, `n = N`, `§`, file name, backticked token, or `from`/`above`/`cited` cue) | wired |

Fenced code blocks are skipped, so README.md's copyable template is ignored.
Continuation lines are joined to their bullet.

## Reproduce

```sh
# rebuild the 15 seeded defects (5 classes x 3) and frozen artifact list
python3 claims-evidence-verifier/make_seeds.py

# run baseline lint + prototype on seeds and on the 16 frozen artifacts;
# prints the headline table and gate verdict, writes results.json
python3 claims-evidence-verifier/run_poc.py

# tests (unittest; also works under pytest if installed)
python3 -m unittest discover -s claims-evidence-verifier/tests -q
```

Single-artifact CLI (report-only, exit 1 on findings):

```sh
python3 claims-evidence-verifier/verify_evidence.py README.md */REPORT.md --repo-root .
```

## Layout

| Path | What it is |
| --- | --- |
| `verify_evidence.py` | the five checks, path resolution, CLI |
| `make_seeds.py` | deterministic builder for the 15 seeds + frozen artifact list |
| `run_poc.py` | measurement runner: baseline lint, prototype, adjudication, gate, `results.json` |
| `seeded/` | 15 mutated copies of real artifacts, one per defect (`seeded/<class>/<artifact>.seed`; the suffix keeps repo-wide lint discovery from linting intentional defects) |
| `seeds.json` | seed manifest: class, expected rule, source artifact/line, mutation |
| `frozen_artifacts.json` | the pre-registered set: 16 artifacts (README + 15 REPORT.md) |
| `adjudication.json` | hand adjudication of every flag on a real artifact |
| `results.json` | raw numbers behind `REPORT.md` |
| `tests/test_verify_evidence.py` | rule, seed-integrity, determinism and adjudication tests |
| `REPORT.md` | verdict, raw table, sensitivity, methods, typed claims |

## Method notes

- **Frozen set.** 16 artifacts: `README.md` plus 15 `REPORT.md` files as of
  2026-12-31 (the 15 clean ones plus `saturn-interval-energy/REPORT.md`).
  This POC's own `REPORT.md` is outside the frozen set.
- **Seed resolution.** A seed lives at `seeded/<class>/<original path>.seed`;
  the runner resolves its citations against the *original* artifact directory
  and then the repo root, exactly as for the unmutated artifact.
- **Number rule scope.** The brief named numeric-token checking. Real reports
  also state derived statistics (means, ratios, deltas, percentages) whose
  cited per-seed JSON files legitimately do not contain the computed value.
  The rule therefore skips claims with derivation cues; the unscoped literal
  version is measured separately as a sensitivity row in `REPORT.md`
  (`--unscoped-numbers`).
- **Adjudication.** Every flag the prototype raises on a real artifact is
  listed in `adjudication.json` as `true_finding` or `false_flag`, with a
  reason. The gate counts false flags.
