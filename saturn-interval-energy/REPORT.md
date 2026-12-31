# Saturn Phase 0 report: frozen encoder for 15-min building energy prediction

Issue: anchapin/building-ai-pocs #68. Date: 2026-12-10. Phase 0 only, run after Alex's go. Spend: $0. Data: REFIT (public, CC BY 4.0). Model: Saturn-20M (CC BY-NC-SA 4.0, research evaluation only).

## Raw measurements

One row per task, window, split, method, and metric, exactly as recorded in metrics.csv (this folder). Methods: saturn_probe is a linear probe (logistic regression or ridge) on the frozen Saturn-20M attention-pooled embedding (448-d). raw_linear is the same probe head on hand-built raw window features. gbm is HistGradientBoosting on the same raw features. persistence and changepoint appear only where they are meaningful. Splits: walk_forward pools the training homes with per-home chronological 60/40 splits; held_out_home trains on all windows of the six training homes and tests on the fully held-out home (Household 10).

| task | window | split | method | metric | value | n_train | n_test | detail |
|---|---|---|---|---|---|---|---|---|
| regime_occupancy | day | walk_forward | saturn_probe | balanced_accuracy | 0.8363 | 491 | 333 | pos_rate_test=0.871 |
| regime_occupancy | day | walk_forward | raw_linear | balanced_accuracy | 0.8203 | 491 | 333 | pos_rate_test=0.871 |
| regime_occupancy | day | walk_forward | gbm | balanced_accuracy | 0.8897 | 491 | 333 | pos_rate_test=0.871 |
| regime_occupancy | day | held_out_home | saturn_probe | balanced_accuracy | 0.6923 | 824 | 137 | pos_rate_test=0.905 |
| regime_occupancy | day | held_out_home | raw_linear | balanced_accuracy | 0.7633 | 824 | 137 | pos_rate_test=0.905 |
| regime_occupancy | day | held_out_home | gbm | balanced_accuracy | 0.9718 | 824 | 137 | pos_rate_test=0.905 |
| regime_heating | day | walk_forward | saturn_probe | balanced_accuracy | 0.786 | 491 | 333 | pos_rate_test=0.709 |
| regime_heating | day | walk_forward | raw_linear | balanced_accuracy | 0.9028 | 491 | 333 | pos_rate_test=0.709 |
| regime_heating | day | walk_forward | gbm | balanced_accuracy | 0.9212 | 491 | 333 | pos_rate_test=0.709 |
| regime_heating | day | held_out_home | saturn_probe | balanced_accuracy | 0.9733 | 824 | 137 | pos_rate_test=0.956 |
| regime_heating | day | held_out_home | raw_linear | balanced_accuracy | 0.909 | 824 | 137 | pos_rate_test=0.956 |
| regime_heating | day | held_out_home | gbm | balanced_accuracy | 0.8295 | 824 | 137 | pos_rate_test=0.956 |
| event | day | walk_forward | saturn_probe | auroc | 0.8621 | 491 | 333 | event_rate_test=0.054 |
| event | day | walk_forward | raw_linear | auroc | 0.881 | 491 | 333 | event_rate_test=0.054 |
| event | day | walk_forward | gbm | auroc | 0.8977 | 491 | 333 | event_rate_test=0.054 |
| event | day | walk_forward | persistence | auroc | 0.6741 | 491 | 333 | score = last-step elec_kw |
| event | day | held_out_home | all | auroc | not run | 824 | 137 | not run: single-class labels |
| anomaly | day | walk_forward | saturn_probe | pr_auc | 0.7662 | 982 | 666 | anomaly_type=baseload_stepup |
| anomaly | day | walk_forward | saturn_probe | pr_auc | 0.9994 | 982 | 666 | anomaly_type=stuck_schedule |
| anomaly | day | walk_forward | saturn_probe | pr_auc | 0.9711 | 982 | 666 | anomaly_type=extended_runtime |
| anomaly | day | walk_forward | saturn_probe | pr_auc_mean | 0.9122 | 982 | 666 | mean over 3 injected types |
| anomaly | day | walk_forward | raw_linear | pr_auc | 0.9791 | 982 | 666 | anomaly_type=baseload_stepup |
| anomaly | day | walk_forward | raw_linear | pr_auc | 0.9998 | 982 | 666 | anomaly_type=stuck_schedule |
| anomaly | day | walk_forward | raw_linear | pr_auc | 0.9998 | 982 | 666 | anomaly_type=extended_runtime |
| anomaly | day | walk_forward | raw_linear | pr_auc_mean | 0.9929 | 982 | 666 | mean over 3 injected types |
| anomaly | day | walk_forward | gbm | pr_auc | 0.9872 | 982 | 666 | anomaly_type=baseload_stepup |
| anomaly | day | walk_forward | gbm | pr_auc | 0.9999 | 982 | 666 | anomaly_type=stuck_schedule |
| anomaly | day | walk_forward | gbm | pr_auc | 0.9998 | 982 | 666 | anomaly_type=extended_runtime |
| anomaly | day | walk_forward | gbm | pr_auc_mean | 0.9956 | 982 | 666 | mean over 3 injected types |
| anomaly | day | held_out_home | saturn_probe | pr_auc | 0.756 | 1648 | 274 | anomaly_type=baseload_stepup |
| anomaly | day | held_out_home | saturn_probe | pr_auc | 0.9923 | 1648 | 274 | anomaly_type=stuck_schedule |
| anomaly | day | held_out_home | saturn_probe | pr_auc | 0.9455 | 1648 | 274 | anomaly_type=extended_runtime |
| anomaly | day | held_out_home | saturn_probe | pr_auc_mean | 0.898 | 1648 | 274 | mean over 3 injected types |
| anomaly | day | held_out_home | raw_linear | pr_auc | 0.9988 | 1648 | 274 | anomaly_type=baseload_stepup |
| anomaly | day | held_out_home | raw_linear | pr_auc | 0.9993 | 1648 | 274 | anomaly_type=stuck_schedule |
| anomaly | day | held_out_home | raw_linear | pr_auc | 1 | 1648 | 274 | anomaly_type=extended_runtime |
| anomaly | day | held_out_home | raw_linear | pr_auc_mean | 0.9994 | 1648 | 274 | mean over 3 injected types |
| anomaly | day | held_out_home | gbm | pr_auc | 0.9999 | 1648 | 274 | anomaly_type=baseload_stepup |
| anomaly | day | held_out_home | gbm | pr_auc | 0.9991 | 1648 | 274 | anomaly_type=stuck_schedule |
| anomaly | day | held_out_home | gbm | pr_auc | 1 | 1648 | 274 | anomaly_type=extended_runtime |
| anomaly | day | held_out_home | gbm | pr_auc_mean | 0.9997 | 1648 | 274 | mean over 3 injected types |
| value | day | walk_forward | saturn_probe | cv_rmse_pct | 101.4 | 491 | 333 | horizon=next4h |
| value | day | walk_forward | saturn_probe | nmbe_pct | -8.32 | 491 | 333 | horizon=next4h |
| value | day | walk_forward | raw_linear | cv_rmse_pct | 94.92 | 491 | 333 | horizon=next4h |
| value | day | walk_forward | raw_linear | nmbe_pct | 1.2 | 491 | 333 | horizon=next4h |
| value | day | walk_forward | gbm | cv_rmse_pct | 82.28 | 491 | 333 | horizon=next4h |
| value | day | walk_forward | gbm | nmbe_pct | -3.28 | 491 | 333 | horizon=next4h |
| value | day | walk_forward | persistence | cv_rmse_pct | 123.5 | 491 | 333 | horizon=next4h |
| value | day | walk_forward | persistence | nmbe_pct | 54.22 | 491 | 333 | horizon=next4h |
| value | day | held_out_home | saturn_probe | cv_rmse_pct | 69.84 | 824 | 137 | horizon=next4h |
| value | day | held_out_home | saturn_probe | nmbe_pct | 44.13 | 824 | 137 | horizon=next4h |
| value | day | held_out_home | raw_linear | cv_rmse_pct | 49.64 | 824 | 137 | horizon=next4h |
| value | day | held_out_home | raw_linear | nmbe_pct | 0.73 | 824 | 137 | horizon=next4h |
| value | day | held_out_home | gbm | cv_rmse_pct | 49.43 | 824 | 137 | horizon=next4h |
| value | day | held_out_home | gbm | nmbe_pct | 5.38 | 824 | 137 | horizon=next4h |
| value | day | held_out_home | persistence | cv_rmse_pct | 172.7 | 824 | 137 | horizon=next4h |
| value | day | held_out_home | persistence | nmbe_pct | 130.5 | 824 | 137 | horizon=next4h |
| value | day | walk_forward | saturn_probe | cv_rmse_pct | 59.88 | 491 | 333 | horizon=nextday |
| value | day | walk_forward | saturn_probe | nmbe_pct | 14.48 | 491 | 333 | horizon=nextday |
| value | day | walk_forward | raw_linear | cv_rmse_pct | 74.85 | 491 | 333 | horizon=nextday |
| value | day | walk_forward | raw_linear | nmbe_pct | 20.42 | 491 | 333 | horizon=nextday |
| value | day | walk_forward | gbm | cv_rmse_pct | 51.99 | 491 | 333 | horizon=nextday |
| value | day | walk_forward | gbm | nmbe_pct | 6.38 | 491 | 333 | horizon=nextday |
| value | day | walk_forward | persistence | cv_rmse_pct | 41.03 | 491 | 333 | horizon=nextday |
| value | day | walk_forward | persistence | nmbe_pct | -0.67 | 491 | 333 | horizon=nextday |
| value | day | walk_forward | changepoint | cv_rmse_pct | 56.36 | 491 | 333 | horizon=nextday; fit per home on its train segment |
| value | day | walk_forward | changepoint | nmbe_pct | 0.89 | 491 | 333 | horizon=nextday; fit per home on its train segment |
| value | day | held_out_home | saturn_probe | cv_rmse_pct | 34.37 | 824 | 137 | horizon=nextday |
| value | day | held_out_home | saturn_probe | nmbe_pct | -9.16 | 824 | 137 | horizon=nextday |
| value | day | held_out_home | raw_linear | cv_rmse_pct | 37.66 | 824 | 137 | horizon=nextday |
| value | day | held_out_home | raw_linear | nmbe_pct | -22.48 | 824 | 137 | horizon=nextday |
| value | day | held_out_home | gbm | cv_rmse_pct | 35.74 | 824 | 137 | horizon=nextday |
| value | day | held_out_home | gbm | nmbe_pct | -14.17 | 824 | 137 | horizon=nextday |
| value | day | held_out_home | persistence | cv_rmse_pct | 35.12 | 824 | 137 | horizon=nextday |
| value | day | held_out_home | persistence | nmbe_pct | -0.84 | 824 | 137 | horizon=nextday |
| value | day | held_out_home | changepoint | cv_rmse_pct | 29.75 | 824 | 137 | horizon=nextday; fit per home on its train segment |
| value | day | held_out_home | changepoint | nmbe_pct | 3.04 | 824 | 137 | horizon=nextday; fit per home on its train segment |
| regime_occupancy | week | walk_forward | saturn_probe | balanced_accuracy | 0.6667 | 61 | 45 | pos_rate_test=0.933 |
| regime_occupancy | week | walk_forward | raw_linear | balanced_accuracy | 0.5 | 61 | 45 | pos_rate_test=0.933 |
| regime_occupancy | week | walk_forward | gbm | balanced_accuracy | 0.5 | 61 | 45 | pos_rate_test=0.933 |
| regime_occupancy | week | held_out_home | all | balanced_accuracy | not run | 106 | 17 | not run: single-class labels |
| regime_heating | week | walk_forward | saturn_probe | balanced_accuracy | 0.6279 | 61 | 45 | pos_rate_test=0.689 |
| regime_heating | week | walk_forward | raw_linear | balanced_accuracy | 0.8802 | 61 | 45 | pos_rate_test=0.689 |
| regime_heating | week | walk_forward | gbm | balanced_accuracy | 0.8929 | 61 | 45 | pos_rate_test=0.689 |
| regime_heating | week | held_out_home | all | balanced_accuracy | not run | 106 | 17 | not run: single-class labels |
| event | week | walk_forward | saturn_probe | auroc | 0.7727 | 61 | 45 | event_rate_test=0.022 |
| event | week | walk_forward | raw_linear | auroc | 0.9545 | 61 | 45 | event_rate_test=0.022 |
| event | week | walk_forward | gbm | auroc | 0.8182 | 61 | 45 | event_rate_test=0.022 |
| event | week | walk_forward | persistence | auroc | 0.4318 | 61 | 45 | score = last-step elec_kw |
| event | week | held_out_home | all | auroc | not run | 106 | 17 | not run: single-class labels |
| value | week | walk_forward | saturn_probe | cv_rmse_pct | 95.35 | 61 | 45 | horizon=next4h |
| value | week | walk_forward | saturn_probe | nmbe_pct | -10.73 | 61 | 45 | horizon=next4h |
| value | week | walk_forward | raw_linear | cv_rmse_pct | 119.5 | 61 | 45 | horizon=next4h |
| value | week | walk_forward | raw_linear | nmbe_pct | 69.45 | 61 | 45 | horizon=next4h |
| value | week | walk_forward | gbm | cv_rmse_pct | 63.4 | 61 | 45 | horizon=next4h |
| value | week | walk_forward | gbm | nmbe_pct | 1.01 | 61 | 45 | horizon=next4h |
| value | week | walk_forward | persistence | cv_rmse_pct | 133.6 | 61 | 45 | horizon=next4h |
| value | week | walk_forward | persistence | nmbe_pct | 56.06 | 61 | 45 | horizon=next4h |
| value | week | held_out_home | saturn_probe | cv_rmse_pct | 73.92 | 106 | 17 | horizon=next4h |
| value | week | held_out_home | saturn_probe | nmbe_pct | 27.56 | 106 | 17 | horizon=next4h |
| value | week | held_out_home | raw_linear | cv_rmse_pct | 72.24 | 106 | 17 | horizon=next4h |
| value | week | held_out_home | raw_linear | nmbe_pct | 38.02 | 106 | 17 | horizon=next4h |
| value | week | held_out_home | gbm | cv_rmse_pct | 76.52 | 106 | 17 | horizon=next4h |
| value | week | held_out_home | gbm | nmbe_pct | 26.41 | 106 | 17 | horizon=next4h |
| value | week | held_out_home | persistence | cv_rmse_pct | 148.4 | 106 | 17 | horizon=next4h |
| value | week | held_out_home | persistence | nmbe_pct | 107.3 | 106 | 17 | horizon=next4h |
| value | week | walk_forward | saturn_probe | cv_rmse_pct | 60.01 | 61 | 45 | horizon=nextday |
| value | week | walk_forward | saturn_probe | nmbe_pct | 28.77 | 61 | 45 | horizon=nextday |
| value | week | walk_forward | raw_linear | cv_rmse_pct | 113.3 | 61 | 45 | horizon=nextday |
| value | week | walk_forward | raw_linear | nmbe_pct | 26.64 | 61 | 45 | horizon=nextday |
| value | week | walk_forward | gbm | cv_rmse_pct | 33.36 | 61 | 45 | horizon=nextday |
| value | week | walk_forward | gbm | nmbe_pct | 7.46 | 61 | 45 | horizon=nextday |
| value | week | walk_forward | persistence | cv_rmse_pct | 50.22 | 61 | 45 | horizon=nextday |
| value | week | walk_forward | persistence | nmbe_pct | -10.28 | 61 | 45 | horizon=nextday |
| value | week | held_out_home | saturn_probe | cv_rmse_pct | 26.19 | 106 | 17 | horizon=nextday |
| value | week | held_out_home | saturn_probe | nmbe_pct | -1.05 | 106 | 17 | horizon=nextday |
| value | week | held_out_home | raw_linear | cv_rmse_pct | 25.55 | 106 | 17 | horizon=nextday |
| value | week | held_out_home | raw_linear | nmbe_pct | -18.23 | 106 | 17 | horizon=nextday |
| value | week | held_out_home | gbm | cv_rmse_pct | 29.88 | 106 | 17 | horizon=nextday |
| value | week | held_out_home | gbm | nmbe_pct | -21.93 | 106 | 17 | horizon=nextday |
| value | week | held_out_home | persistence | cv_rmse_pct | 34.29 | 106 | 17 | horizon=nextday |
| value | week | held_out_home | persistence | nmbe_pct | -16.42 | 106 | 17 | horizon=nextday |

## Verdict: KILL (per the pre-registered criteria in issue #68)

The issue's Kill criterion is: the frozen-embedding probes lose to the raw-feature gradient boosting baseline on at least 2 of the 3 state tasks. On the primary configuration (day windows, walk-forward split), the Saturn probe loses to the GBM on all three state tasks, and it also loses on the held-out home split for two of the three:

- Regime classification (balanced accuracy, day, walk-forward): occupancy, Saturn 0.836 vs GBM 0.890. Heating, Saturn 0.786 vs GBM 0.921. Held-out home: occupancy 0.692 vs 0.972 (loss); heating 0.973 vs 0.830 (the probe's only state-task win anywhere, on a test segment that is 95.6 percent heating-positive, so about 6 negative windows decide it).
- Anomaly identification (PR-AUC, mean over the three injected types, day): walk-forward Saturn 0.912 vs GBM 0.996; held-out home 0.898 vs 1.000. The probe's weakest cell is the overnight baseload step-up (0.766 walk-forward, 0.756 held-out), the most fault-like of the three injections.
- Event forecasting (AUROC, day, walk-forward): Saturn 0.862 vs GBM 0.898. The held-out home event task did not run: the held-out home's sampled windows contain no events above its own train-segment 90th percentile at t+4h, so the labels are single-class there (recorded as not run in the table, not imputed).

Value forecasting (the honesty test) also fails the Go bar, which required the regression head's CV-RMSE to be no more than 10 percent worse than the GBM forecaster. Day windows, walk-forward: next-4h Saturn 101.4 percent vs GBM 82.3 percent (23 percent worse); next-day 59.9 vs 52.0 (15 percent worse). Held-out home: next-4h 69.8 vs 49.4 (41 percent worse); next-day 34.4 vs 35.7 (Saturn marginally better). Week windows are mixed at small n (held-out next-day: Saturn 26.2 vs GBM 29.9 on 17 test windows). Persistence beats every learned method on walk-forward next-day (41.0 percent), and the ASHRAE change-point model is the best next-day method on the held-out home (29.8 percent). No configuration makes the frozen embedding the best available representation for kW values.

Because the state tasks fail on the pre-registered count, the verdict is Kill, not Conditional: the Conditional branch requires the state tasks to win. No follow-up filing draft is included, per the issue (drafts are produced on a Go or Conditional verdict only).

## Methods

Code in this folder: prep_data.py builds the per-home 15-minute frames; evaluate.py builds windows, extracts frozen embeddings, and runs every task and baseline on identical splits. Sampling, stated in full: evaluation period 2014-11-01 to 2015-04-01 (the heating season, and the period the smart-home sensors cover). Training homes are figshare Households 2, 4, 8, 9, 11, 13; the held-out home is Household 10. Day windows (96 steps) start at each midnight: 961 windows total. Week windows (672 steps) start every 7 days: 123 windows total. Windows with under 90 percent electricity coverage, or without a complete 96-step future, were dropped.

Channels (7): electricity aggregate kW (Strathclyde cleaned mains resampled from about 8 s to 15-minute means), gas m3 per 15-minute step (figshare gas readings are per-30-minute consumption; each reading is split across its two 15-minute bins), campus weather (air temperature, relative humidity, solar irradiance, all native 15-minute), motion event fraction, and mean radiator surface temperature (native 30-minute, binned to the grid). The house mapping proven in Step 0 was applied explicitly: figshare Household N is electricity House N for N up to 13, and House N+1 for N from 14 to 20 (all homes used here are 13 or below, so the mapping is the identity for this sample, but it is applied in code regardless).

Solar choice: figshare Households 1, 3, 6, 7, and 20 have PV arrays and are excluded from every task, so net and gross load are never mixed. Household 5 was dropped from the original sample because the survey records no gas meter variable for it; Household 13 replaced it.

Labels: occupied means at least 25 percent of the window's intervals have at least one motion sensor reporting an event. Heating means radiator surface temperature at or above 30 C in at least 25 percent of intervals. REFIT is UK heating-dominated and no cooling label is derivable, so the regime task's second half is heating vs not-heating, as the issue allows. Event means elec_kw at window end plus 4 h exceeds the home's 90th percentile computed on its train segment. Value targets are mean kW over the next 4 h and the next day.

Motion channel caveat, with the evidence: the RWE motion sensors do not report a 0/1 state. Each reading is an event report carrying a device code (code -10004 in Jul to Aug 2014, code -10003 from Sep 2014 onward; only -10003 occurs in the evaluation window). The readings cluster in active hours (about 83 percent fall between 08:00 and 20:00 and about 1 percent between 00:00 and 05:00) at irregular intervals, which is event traffic, not a state poll. The channel therefore counts event reports per bin, code-agnostically. An earlier prep pass that treated the codes as states produced a constant-zero channel and single-class occupancy labels; that run was discarded and everything was rerun with the corrected channel (the label balance is then 88.2 percent occupied over day windows, with genuinely quiet days present in every home).

Anomalies were injected into copies only, never into the source frames: baseload_stepup adds 0.4 kW to the electricity channel between 00:00 and 06:00; stuck_schedule pins the motion channel at its window maximum and raises night electricity 15 percent; extended_runtime pins gas at the window's 90th percentile and adds 0.2 kW from step 72 on. Detectors were trained on train-segment normal windows plus injected copies of those same windows, and scored on test-segment normal windows plus injected copies (PR-AUC). This measures separability of the injected fault signatures, not detection of real faults, which REFIT does not label.

Baselines: persistence scores the event task by last-step kW and forecasts value as the last-16-step (next-4h) or last-day (next-day) mean. The change-point model is an ASHRAE inverse 3-parameter model fit per home on its train segment (daily mean kW vs daily mean outdoor temperature, balance point grid 6 to 22 C) and predicts the next-day mean using the actual next-day mean temperature, so it has perfect weather foresight and is still only mid-pack. Saturn inference ran on CPU at the Step 0 rate (about 0.33 s per warm week window); total Phase 0 compute was roughly 25 minutes of wall clock including data prep.

## Caveats

- One held-out home is one transfer test, not a distribution. The heating win there rests on about 6 negative test windows.
- The event task's held-out cell did not run (no positive events in the held-out home's sampled windows). The Kill count does not depend on it: the walk-forward event loss already counts, and regime plus anomaly losses settle the criterion on their own.
- Occupancy labels are an activity proxy from motion events, not ground-truth occupancy; a quiet day at home reads as unoccupied. This biases all methods equally on identical labels.
- The anomaly numbers are optimistic for every method (injected signatures are clean and the detector is trained on the same injection family). The ranking across methods on identical injections is the informative part.
- The probe heads are linear for the embedding and for the raw features; a nonlinear head on the embedding might close some of the gap. That was out of scope for Phase 0 as briefed, and the GBM comparison the issue pre-registered is against raw features, which is the comparison reported.
- Saturn was pretrained on synthetic physical-systems data with per-window self-normalization; absolute level information (for example, how large a home's baseload is) is largely removed by that normalization, which is consistent with its weakest results being the baseload anomaly and the value tasks.

## Bottom line

On 15-minute REFIT data, a frozen Saturn-20M embedding plus a linear probe does not beat plain raw-feature gradient boosting on regime, anomaly, or event tasks, and it is not competitive as a value forecaster. The encoder is not useless in absolute terms (AUROC 0.86 on the event task, PR-AUC 0.91 pooled on injected anomalies, walk-forward), but nothing in Phase 0 justifies building on it in preference to the baselines. Verdict: Kill. The spike closes here; the data prep, the house mapping, and the motion-code findings remain reusable for any future REFIT work.

## Claims

- [observed] On day windows with the walk-forward split, the Saturn probe loses to the GBM baseline on all three state tasks: occupancy balanced accuracy 0.836 vs 0.890, heating 0.786 vs 0.921, pooled anomaly PR-AUC 0.912 vs 0.996, and event AUROC 0.862 vs 0.898 — source: `metrics.csv:2`, `metrics.csv:4`, `metrics.csv:8`, `metrics.csv:10`, `metrics.csv:22`, `metrics.csv:30`, `metrics.csv:14`, `metrics.csv:16`.
- [observed] On the held-out home (day windows), the probe loses to GBM on occupancy (0.692 vs 0.972) and pooled anomaly PR-AUC (0.898 vs 0.9997), and wins only on heating (0.973 vs 0.830), where the test segment is 0.956 heating-positive — source: `metrics.csv:5`, `metrics.csv:7`, `metrics.csv:34`, `metrics.csv:42`, `metrics.csv:11`, `metrics.csv:13`.
- [observed] Value forecasting misses the Go bar on the primary configuration: day walk-forward next-4h CV-RMSE is 101.4 for Saturn vs 82.28 for GBM, and next-day is 59.88 vs 51.99; on the held-out home next-4h is 69.84 vs 49.43; persistence is best on walk-forward next-day at 41.03 and the change-point model is best on held-out next-day at 29.75 — source: `metrics.csv:43`, `metrics.csv:47`, `metrics.csv:59`, `metrics.csv:63`, `metrics.csv:51`, `metrics.csv:55`, `metrics.csv:65`, `metrics.csv:77`.
- [observed] The held-out-home day event cell did not run because the labels are single-class; it is recorded as not run on that row — source: `metrics.csv:18`.
- [observed] The pre-registered Kill criterion is that the frozen-embedding probes lose to the raw-feature gradient boosting baseline on at least 2 of the 3 state tasks — source: https://github.com/anchapin/building-ai-pocs/issues/68 (issue #68, quoted in the Verdict section above).
- [inference] The Kill criterion is met on the primary day walk-forward configuration because the probe loses on occupancy, heating and anomaly, and the value-forecasting Go bar also fails — from the `metrics.csv` rows and observations cited above.
- [unsupported] That a nonlinear probe head on the frozen embedding would not close the gap to GBM — carried as an assumption; it was not tested in Phase 0 and is NOT a premise for the Kill verdict.
- [decision] Phase 0 closes under the pre-registered criteria with verdict Kill; the spike closes here — Alex, 2026-12-10.
