# Proposal 4 — Cross-home transfer: change-point vs gradient boosting by data volume

Status: Proposed. Type: new POC (building analytics). Estimated effort: 20–30 h.
Needs: REFIT data (public, CC BY 4.0) downloaded as in the Saturn POC; the
repo's sampling code in `saturn-interval-energy/prep_data.py`.

## Question

On a home never seen in training, how many days of that home's own data does
a per-home refit of an ASHRAE 3-parameter change-point model need before a
gradient-boosting model trained on other homes beats it on next-day mean
electricity?

## Why the repository points here

- `saturn-interval-energy` (verdict Kill) found the change-point model was
  the best next-day method on the held-out home (CV-RMSE 29.75% vs GBM
  35.74%), while GBM won in walk-forward training-home splits, and no
  learned method beat persistence on walk-forward next-day.
- That POC used one held-out home and one evaluation window; it did not test
  how the ranking changes with the amount of target-home data.
- The data prep (house mapping, motion-code caveat, solar exclusion, heating
  season window) is documented and reusable.

## Hypotheses

- H1: With 0 days of target-home data, gradient boosting (trained on other
  homes) beats an uncalibrated nominal change-point model on most held-out
  homes.
- H2: As target-home calibration data grows (1, 3, 7, 14 days), the
  change-point model's error falls monotonically and it beats GBM by ≥10%
  CV-RMSE at some threshold ≤7 days on ≥5 of 7 held-out homes.
- H3: There is a crossover: above that threshold GBM beats the change-point
  model by ≥10% (if not, one method dominates and the "adaptive baseline"
  story is false).

## Phase 0 (slice 1)

1. Pre-register the sample: reuse the Saturn evaluation period
   (2014-11-01 to 2015-04-01) and its 15-minute-to-hourly pipeline; exclude
   PV homes (1, 3, 6, 7, 20) as before. Use leave-one-home-out over all
   eligible homes (target ≥7 held-out homes; if fewer after coverage
   filtering, report the actual count and do not pad).
2. For each held-out home and each calibration volume V in {0, 1, 3, 7, 14}
   days (from that home's chronological first segment, before the test
   period): fit the 3-parameter change-point model on the V days; fit GBM on
   the other homes only; score both on the same held-out test segment with
   next-day mean CV-RMSE and NMBE.
3. Report a per-home × V table; do not average a single home into a
   distribution.

## Pre-registered gate (fixed before the run)

- **Go**: a change-point win of ≥10% CV-RMSE over GBM at some V ≤7 days on
  ≥5 of 7 (or ≥70% of actually eligible) held-out homes, AND a GBM win of
  ≥10% at V = 14 days on ≥5 held-out homes.
- **Conditional**: the change-point win exists at V ≤7 days but the 14-day
  crossover is absent.
- **No-go**: no V ≤7 days gives a ≥10% change-point win on ≥5 homes, OR one
  method wins at every V by ≥10% (no crossover).
- **Blocked (environment)**: REFIT download unavailable; recorded.

## Anti-goals

- No sensor-level occupancy claims; the motion sensor is event traffic, not
  a state poll, per the Saturn report.
- No assertion that one held-out home is a distribution.
- No new neural encoder; this tests two cheap baselines.

## Claims

- [observed] On the held-out home, the ASHRAE 3-parameter change-point model achieved 29.75% next-day CV-RMSE vs 35.74% for gradient boosting, while GBM won on the walk-forward split — source: `saturn-interval-energy/REPORT.md` (Raw measurements table, value/day/held_out_home vs walk_forward rows).
- [observed] The Saturn evaluation period is 2014-11-01 to 2015-04-01, PV homes 1, 3, 6, 7, 20 are excluded, and the motion channel records event traffic rather than a state — source: `saturn-interval-energy/REPORT.md` (Methods and motion channel caveat).
- [inference] Because the ranking flipped between splits and rested on one held-out home, the calibration-data-volume crossover is the missing evidence before treating a change-point baseline as the transfer default — from the observations above.
- [unsupported] That a crossover exists at or below 7 days of target-home data — carried as an assumption; NOT a premise for any verdict in this artifact.
