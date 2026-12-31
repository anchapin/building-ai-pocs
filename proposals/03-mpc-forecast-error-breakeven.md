# Proposal 3 — Forecast-error break-even for HVAC MPC

Status: Proposed. Type: new POC (building control). Estimated effort: 20–30 h.
Needs: CityLearn 3.2.0 and the RESStock neighbourhood sets already used by
`world-model-hvac-control` (downloaded once, not committed).

## Question

How large must a day-ahead weather forecast error be before a perfect-model
MPC controller's energy saving over a comfort-safe rule-based baseline drops
below half of its perfect-forecast saving, on the three RESStock climates?

## Why the repository points here

- `world-model-hvac-control` is No-go: the world-model + MPC arm failed the
  ≥5%-at-equal-comfort gate on train and both unseen sets in two runs. That
  test mixed model error and forecast error.
- The same POC built a fixed action/observation contract and a rule-based
  fixed-setpoint controller (`world-model-hvac-control/citylearn_env.py`),
  and used one fixed June week (start step 4368, 168 steps) with three
  buildings: Texas (train), Vermont and California (unseen).
- That POC also found the datasets use a zero-width comfort band (setpoints
  track the baseline indoor-temperature trajectory), so "equal comfort" must
  be defined explicitly before running.

## Hypotheses

- H1: With oracle weather, an MPC with a perfect model cuts net electricity
  by ≥5% relative to the rule-based baseline at equal comfort on at least 2
  of 3 sets.
- H2: With forecast error increasing from 0.5 to 3.0 °C RMSE, MPC saving
  stays above half of the oracle saving up to and including 1.5 °C RMSE on
  at least 2 of 3 sets.
- H3: A persistence forecast (tomorrow = today) has lower saving than a
  forecast with the same RMSE but unbiased noise? (secondary; reported, not
  gating.)

## Pre-registered definitions

- **Comfort**: explicit ±0.5 °C band around the baseline trajectory; a
  comfort violation is the summed excursion outside that band in degC-steps.
  "Equal comfort" means the controller's violation is within +10% of the
  rule-based baseline's violation.
- **Forecast error**: additive zero-mean Gaussian noise on outdoor air
  temperature with RMSE levels 0, 0.5, 1.0, 1.5, 2.0, 3.0 °C, fixed seeds
  (0, 1, 2), perfect forecast for all other channels.
- **Metric**: net electricity kWh per 168-step episode; saving relative to
  oracle MPC.

## Phase 0 (slice 1)

1. Reuse the fixed June window and the three sets; run the rule-based
   baseline and a perfect-model MPC with oracle weather (deterministic
   planning, no learned model).
2. Add the forecast-error sweep over the six RMSE levels × 3 seeds; plot
   saving against RMSE per climate and find the break-even RMSE where saving
   = 50% of oracle saving.
3. Report energy and comfort separately in the raw table; no score blends
   them.

## Pre-registered gate (fixed before the run)

- **Go**: oracle MPC meets the ≥5% saving at equal comfort on ≥2 of 3 sets
  AND the break-even RMSE is ≥1.5 °C on ≥2 of 3 sets.
- **Conditional**: oracle saving met, break-even between 1.0 and 1.5 °C.
- **No-go**: break-even <1.0 °C on ≥2 of 3 sets, OR the oracle arm fails the
  ≥5%-at-equal-comfort gate (then MPC is not viable here even with perfect
  information).
- **Blocked (environment)**: CityLearn/datasets unavailable; recorded.

## Anti-goals

- No learned world model in this slice; the point is to isolate forecast
  error with a perfect model.
- No claim of real-building savings. All results are simulation only.
- No reuse of the closed world-model verdict as evidence for this one.

## Claims

- [observed] The world-model + MPC arm failed the ≥5%-at-equal-comfort gate on train and both unseen sets in two independent runs — source: `world-model-hvac-control/REPORT.md:3-6`.
- [observed] The evaluation window is start step 4368 for 168 steps with three RESStock sets (Texas train, Vermont and California unseen) and the comfort band in these datasets is zero-width — source: `world-model-hvac-control/README.md` (Evaluation sets section).
- [inference] Because model error and forecast error were entangled in the closed POC, a perfect-model forecast-error sweep is a distinct and cheaper question — from the two observations above.
- [unsupported] That a perfect-model MPC will save ≥5% at equal comfort on these sets — carried as an assumption; NOT a premise for any verdict in this artifact.
