"""Phase 0 evaluation for the Saturn spike (building-ai-pocs #68).

Compares, on identical splits and identical windows:
  - saturn_probe : frozen Saturn-20M embedding (448-d, attention pooled) + a
    small probe head (logistic regression / ridge), the encoder never trained.
  - raw_linear   : the same probe heads on hand-built raw window features.
  - gbm          : HistGradientBoosting on the raw window features
    (lag + weather features included).
  - persistence  : where meaningful (event score, value forecasts).
  - changepoint  : ASHRAE inverse 3-parameter change-point model, task 4
    next-day horizon only.

Splits: walk-forward (per home, first 60 percent of windows train, last 40
percent test, pooled over the training homes) and held_out_home (train on all
windows of the training homes, test on the fully held-out home).

Labels and targets are derived from the prepared 15-minute frames:
  - occupied: at least 25 percent of the day window's intervals have any
    motion sensor active (activity-based occupancy proxy, see REPORT.md).
  - heating: radiator surface temperature at or above 30 C in at least 25
    percent of intervals. REFIT is UK heating-dominated; no cooling label is
    derivable, so the task is heating vs not-heating.
  - event: elec_kw at window end + 4 h above the home's 90th percentile
    (percentile from that home's train segment).
  - value: mean elec_kw over the next 4 h and the next day after the window.

Anomalies are injected into copies only (never into the source frames):
  - baseload_stepup: +0.4 kW on the elec channel between 00:00 and 06:00.
  - stuck_schedule: motion proxy pinned at its window maximum for all steps
    and elec raised 15 percent between 22:00 and 06:00.
  - extended_runtime: from step 72 on, gas pinned at the window's 90th
    percentile and elec raised by 0.2 kW (heating left running).

Metrics are appended to metrics.csv as each task finishes, so a late failure
does not lose completed tasks.
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (average_precision_score, balanced_accuracy_score,
                             roc_auc_score)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

CHANNELS = ["elec_kw", "gas_m3_per_step", "temp_out", "rh_out",
            "solar_kw_m2", "motion_frac", "rad_temp_c"]
TRAIN_HOMES = [2, 4, 8, 9, 11, 13]
HELD_OUT_HOME = 10
RESULTS = []


def record(cache, task, window, split, method, metric, value, n_train, n_test, detail=""):
    RESULTS.append(dict(task=task, window=window, split=split, method=method,
                        metric=metric, value=value, n_train=n_train,
                        n_test=n_test, detail=detail))
    pd.DataFrame(RESULTS).to_csv(os.path.join(cache, "metrics.csv"), index=False)
    print(f"  {task}/{window}/{split}/{method}: {metric}={value} (ntr={n_train}, nte={n_test}) {detail}", flush=True)


def load_frames(cache):
    frames = {}
    for n in TRAIN_HOMES + [HELD_OUT_HOME]:
        df = pd.read_csv(os.path.join(cache, f"home_{n}.csv"), parse_dates=["time"], index_col="time")
        frames[n] = df
    return frames


def build_windows(frames, kind):
    """Return list of dicts: home, start, X (steps, channels), label fields."""
    length = 96 if kind == "day" else 672
    stride = 96 if kind == "day" else 672
    out = []
    for home, df in frames.items():
        arr = df[CHANNELS]
        cov = df["elec_kw"].notna().to_numpy()
        vals = arr.interpolate(limit=8).ffill().bfill()
        X = vals.to_numpy(dtype=np.float32)
        times = df.index
        n = len(df)
        for s in range(0, n - length - 96, stride):
            if cov[s:s + length].mean() < 0.9:
                continue
            w = X[s:s + length]
            fut = X[s + length: s + length + 96, 0]
            if len(fut) < 96 or np.isnan(fut).any():
                continue
            motion_active = (w[:, 5] > 0).mean()
            heating_frac = (w[:, 6] >= 30).mean()
            out.append(dict(
                home=home, start=times[s], X=w,
                occupied=int(motion_active >= 0.25),
                heating=int(heating_frac >= 0.25),
                event_elec=float(X[s + length + 16, 0]) if s + length + 16 < n else np.nan,
                next4=float(fut[:16].mean()), nextday=float(fut.mean()),
                last_elec=float(w[-1, 0]), last16=float(w[-16:, 0].mean()),
                lastday=float(w[-96:, 0].mean()),
            ))
    return out


def raw_features(w):
    X = w["X"]
    feats = []
    for c in range(X.shape[1]):
        col = X[:, c]
        feats += [col.mean(), col.std(), col.min(), col.max(), col[-1], col[0],
                  col[-4:].mean(), col[:4].mean()]
    feats += [w["last_elec"], w["last16"], w["lastday"],
              np.sin(2 * np.pi * w["start"].hour / 24), np.cos(2 * np.pi * w["start"].hour / 24),
              np.sin(2 * np.pi * w["start"].dayofweek / 7), np.cos(2 * np.pi * w["start"].dayofweek / 7),
              (X[:, 0] > np.median(X[:, 0])).mean()]
    return np.array(feats, dtype=np.float32)


def embed_all(model, windows, cache, tag):
    path = os.path.join(cache, f"emb_{tag}.npz")
    if os.path.exists(path):
        z = np.load(path)
        if len(z["emb"]) == len(windows):
            print(f"reusing cached embeddings {tag}: {z['emb'].shape}")
            return z["emb"]
    from saturn import embed
    embs = []
    bs = 32 if windows[0]["X"].shape[0] <= 96 else 8
    for i in range(0, len(windows), bs):
        batch = np.stack([w["X"] for w in windows[i:i + bs]])
        with torch.no_grad():
            z = embed(model, torch.tensor(batch))
        embs.append(z.numpy())
        print(f"  embed {tag}: {min(i + bs, len(windows))}/{len(windows)}", flush=True)
    E = np.concatenate(embs)
    np.savez(path, emb=E)
    return E


def split_idx(windows):
    """Per-home chronological 60/40 split indices."""
    by_home = {}
    for i, w in enumerate(windows):
        by_home.setdefault(w["home"], []).append(i)
    train_seg, test_seg = set(), set()
    for home, idxs in by_home.items():
        idxs = sorted(idxs, key=lambda i: windows[i]["start"])
        cut = int(0.6 * len(idxs))
        train_seg.update(idxs[:cut])
        test_seg.update(idxs[cut:])
    return train_seg, test_seg


def clf_heads():
    return {
        "saturn_probe": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=1.0)),
        "raw_linear": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=1.0)),
        "gbm": HistGradientBoostingClassifier(max_iter=250, learning_rate=0.08),
    }


def reg_heads():
    return {
        "saturn_probe": make_pipeline(StandardScaler(), Ridge(alpha=10.0)),
        "raw_linear": make_pipeline(StandardScaler(), Ridge(alpha=10.0)),
        "gbm": HistGradientBoostingRegressor(max_iter=300, learning_rate=0.08),
    }


def feats_for(windows, E, idxs, kind):
    if kind == "saturn_probe":
        return E[idxs]
    return np.stack([raw_features(windows[i]) for i in idxs])


def run_classification(cache, windows, E, kind, task, label_key):
    tr_seg, te_seg = split_idx(windows)
    tr_homes = [i for i in tr_seg if windows[i]["home"] != HELD_OUT_HOME]
    te_homes = [i for i in te_seg if windows[i]["home"] != HELD_OUT_HOME]
    held = [i for i in range(len(windows)) if windows[i]["home"] == HELD_OUT_HOME]
    all_train_homes = [i for i in range(len(windows)) if windows[i]["home"] != HELD_OUT_HOME]
    y = np.array([w[label_key] for w in windows])
    for split, tr, te in [("walk_forward", tr_homes, te_homes), ("held_out_home", all_train_homes, held)]:
        if len(set(y[te])) < 2 or len(set(y[tr])) < 2:
            record(cache, task, kind, split, "all", "balanced_accuracy", np.nan, len(tr), len(te),
                   "not run: single-class labels")
            continue
        for method in ["saturn_probe", "raw_linear", "gbm"]:
            m = clf_heads()[method]
            m.fit(feats_for(windows, E, tr, method), y[tr])
            pred = m.predict(feats_for(windows, E, te, method))
            record(cache, task, kind, split, method, "balanced_accuracy",
                   round(float(balanced_accuracy_score(y[te], pred)), 4), len(tr), len(te),
                   f"pos_rate_test={y[te].mean():.3f}")


def run_event(cache, windows, E, kind):
    tr_seg, te_seg = split_idx(windows)
    # per-home 90th percentile of elec from train segment
    p90 = {}
    for home in TRAIN_HOMES + [HELD_OUT_HOME]:
        base = [windows[i]["X"][:, 0] for i in tr_seg if windows[i]["home"] == home]
        p90[home] = np.nanpercentile(np.concatenate(base), 90)
    y = np.array([int(w["event_elec"] > p90[w["home"]]) if not np.isnan(w["event_elec"]) else -1
                  for w in windows])
    ok = y >= 0
    tr_homes = [i for i in tr_seg if windows[i]["home"] != HELD_OUT_HOME and ok[i]]
    te_homes = [i for i in te_seg if windows[i]["home"] != HELD_OUT_HOME and ok[i]]
    held = [i for i in range(len(windows)) if windows[i]["home"] == HELD_OUT_HOME and ok[i]]
    all_train_homes = [i for i in range(len(windows)) if windows[i]["home"] != HELD_OUT_HOME and ok[i]]
    for split, tr, te in [("walk_forward", tr_homes, te_homes), ("held_out_home", all_train_homes, held)]:
        if len(set(y[te])) < 2:
            record(cache, "event", kind, split, "all", "auroc", np.nan, len(tr), len(te),
                   "not run: single-class labels")
            continue
        for method in ["saturn_probe", "raw_linear", "gbm"]:
            m = clf_heads()[method]
            m.fit(feats_for(windows, E, tr, method), y[tr])
            score = m.predict_proba(feats_for(windows, E, te, method))[:, 1]
            record(cache, "event", kind, split, method, "auroc",
                   round(float(roc_auc_score(y[te], score)), 4), len(tr), len(te),
                   f"event_rate_test={y[te].mean():.3f}")
        score = np.array([windows[i]["last_elec"] for i in te])
        record(cache, "event", kind, split, "persistence", "auroc",
               round(float(roc_auc_score(y[te], score)), 4), len(tr), len(te),
               "score = last-step elec_kw")


def inject(w, atype):
    X = w["X"].copy()
    hours = np.array([w["start"].hour + i // 4 for i in range(X.shape[0])]) % 24
    night = (hours >= 22) | (hours < 6)
    early = (hours >= 0) & (hours < 6)
    if atype == "baseload_stepup":
        X[early, 0] += 0.4
    elif atype == "stuck_schedule":
        X[:, 5] = X[:, 5].max()
        X[night, 0] *= 1.15
    elif atype == "extended_runtime":
        X[72:, 1] = np.maximum(X[72:, 1], np.quantile(X[:, 1], 0.9))
        X[72:, 0] += 0.2
    return X


def run_anomaly(cache, model, windows, E):
    from saturn import embed
    tr_seg, te_seg = split_idx(windows)
    types = ["baseload_stepup", "stuck_schedule", "extended_runtime"]
    # Build injected copies for every window (day windows only) and embed them.
    inj_path = os.path.join(cache, "emb_day_injected.npz")
    if os.path.exists(inj_path):
        Einj = np.load(inj_path)["emb"]
        print(f"reusing cached injected embeddings: {Einj.shape}")
    else:
        embs = []
        bs = 32
        all_inj = []
        for w in windows:
            for t in types:
                all_inj.append(inject(w, t))
        for i in range(0, len(all_inj), bs):
            batch = np.stack(all_inj[i:i + bs])
            with torch.no_grad():
                z = embed(model, torch.tensor(batch))
            embs.append(z.numpy())
            print(f"  embed injected: {min(i + bs, len(all_inj))}/{len(all_inj)}", flush=True)
        Einj = np.concatenate(embs)
        np.savez(inj_path, emb=Einj)

    def inj_index(i, t):
        return i * len(types) + types.index(t)

    def feats_inj(idxs, t, method):
        if method == "saturn_probe":
            return np.stack([Einj[inj_index(i, t)] for i in idxs])
        fake = []
        for i in idxs:
            w2 = dict(windows[i])
            w2["X"] = inject(windows[i], t)
            fake.append(raw_features(w2))
        return np.stack(fake)

    splits = {
        "walk_forward": ([i for i in tr_seg if windows[i]["home"] != HELD_OUT_HOME],
                         [i for i in te_seg if windows[i]["home"] != HELD_OUT_HOME]),
        "held_out_home": ([i for i in range(len(windows)) if windows[i]["home"] != HELD_OUT_HOME],
                          [i for i in range(len(windows)) if windows[i]["home"] == HELD_OUT_HOME]),
    }
    for split, (tr, te) in splits.items():
        for method in ["saturn_probe", "raw_linear", "gbm"]:
            aps = []
            for t in types:
                Xtr = np.concatenate([feats_for(windows, E, tr, method), feats_inj(tr, t, method)])
                ytr = np.array([0] * len(tr) + [1] * len(tr))
                Xte = np.concatenate([feats_for(windows, E, te, method), feats_inj(te, t, method)])
                yte = np.array([0] * len(te) + [1] * len(te))
                m = clf_heads()[method]
                m.fit(Xtr, ytr)
                score = m.predict_proba(Xte)[:, 1]
                ap = float(average_precision_score(yte, score))
                aps.append(ap)
                record(cache, "anomaly", "day", split, method, "pr_auc", round(ap, 4),
                       len(tr) * 2, len(te) * 2, f"anomaly_type={t}")
            record(cache, "anomaly", "day", split, method, "pr_auc_mean", round(float(np.mean(aps)), 4),
                   len(tr) * 2, len(te) * 2, "mean over 3 injected types")


def cvrmse_nmbe(y, p):
    y = np.asarray(y, float)
    p = np.asarray(p, float)
    rmse = float(np.sqrt(np.mean((p - y) ** 2)))
    return rmse / y.mean() * 100.0, float(np.mean(p - y) / y.mean() * 100.0)


def changepoint_predict(frames, windows, target_key):
    """Per-home ASHRAE 3-parameter inverse change-point on daily aggregates.

    Fit on the home's first-60-percent days: daily mean elec vs daily mean
    outdoor temp, two-segment least squares over a balance-point grid.
    Predict the window's next-day mean elec from the actual next-day mean
    temp (perfect weather foresight, noted in REPORT.md). Next-day only.
    """
    preds = {}
    daily = {}
    for home, df in frames.items():
        d = pd.DataFrame({"elec": df["elec_kw"].resample("D").mean(),
                          "temp": df["temp_out"].resample("D").mean()}).dropna()
        daily[home] = d
    fits = {}
    for home, d in daily.items():
        cut = int(0.6 * len(d))
        tr = d.iloc[:cut]
        best = None
        for tb in np.arange(6, 22.5, 0.5):
            x1 = np.clip(tb - tr["temp"], 0, None)
            A = np.column_stack([np.ones(len(tr)), x1])
            coef, res, *_ = np.linalg.lstsq(A, tr["elec"], rcond=None)
            sse = float(((tr["elec"] - A @ coef) ** 2).sum())
            if best is None or sse < best[0]:
                best = (sse, tb, coef)
        fits[home] = best
    for i, w in enumerate(windows):
        d = daily[w["home"]]
        nxt = w["start"] + pd.Timedelta(days=1)
        row = d[d.index.date == nxt.date()]
        if row.empty:
            continue
        _, tb, coef = fits[w["home"]]
        preds[i] = float(coef[0] + coef[1] * max(tb - float(row["temp"].iloc[0]), 0.0))
    return preds


def run_value(cache, frames, windows, E, kind):
    tr_seg, te_seg = split_idx(windows)
    splits = {
        "walk_forward": ([i for i in tr_seg if windows[i]["home"] != HELD_OUT_HOME],
                         [i for i in te_seg if windows[i]["home"] != HELD_OUT_HOME]),
        "held_out_home": ([i for i in range(len(windows)) if windows[i]["home"] != HELD_OUT_HOME],
                          [i for i in range(len(windows)) if windows[i]["home"] == HELD_OUT_HOME]),
    }
    for target, tkey in [("next4h", "next4"), ("nextday", "nextday")]:
        y = np.array([w[tkey] for w in windows])
        for split, (tr, te) in splits.items():
            for method in ["saturn_probe", "raw_linear", "gbm"]:
                m = reg_heads()[method]
                m.fit(feats_for(windows, E, tr, method), y[tr])
                p = m.predict(feats_for(windows, E, te, method))
                c, nb = cvrmse_nmbe(y[te], p)
                record(cache, "value", kind, split, method, "cv_rmse_pct", round(c, 2),
                       len(tr), len(te), f"horizon={target}")
                record(cache, "value", kind, split, method, "nmbe_pct", round(nb, 2),
                       len(tr), len(te), f"horizon={target}")
            base = np.array([windows[i]["last16"] if target == "next4h" else windows[i]["lastday"]
                             for i in te])
            c, nb = cvrmse_nmbe(y[te], base)
            record(cache, "value", kind, split, "persistence", "cv_rmse_pct", round(c, 2),
                   len(tr), len(te), f"horizon={target}")
            record(cache, "value", kind, split, "persistence", "nmbe_pct", round(nb, 2),
                   len(tr), len(te), f"horizon={target}")
            if target == "nextday" and kind == "day":
                cp = changepoint_predict(frames, windows, tkey)
                te_ok = [i for i in te if i in cp]
                if te_ok:
                    p = np.array([cp[i] for i in te_ok])
                    c, nb = cvrmse_nmbe(y[te_ok], p)
                    record(cache, "value", kind, split, "changepoint", "cv_rmse_pct", round(c, 2),
                           len(tr), len(te_ok), "horizon=nextday; fit per home on its train segment")
                    record(cache, "value", kind, split, "changepoint", "nmbe_pct", round(nb, 2),
                           len(tr), len(te_ok), "horizon=nextday; fit per home on its train segment")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=os.path.expanduser("~/workspace/saturn-step0/phase0-cache"))
    ap.add_argument("--out", default=None, help="metrics.csv output dir (default: cache)")
    args = ap.parse_args()
    outdir = args.out or args.cache
    os.makedirs(outdir, exist_ok=True)
    # record() writes into args.cache path global; redirect by symlink approach:
    frames = load_frames(args.cache)
    print("frames loaded", flush=True)

    from saturn import load_pretrained
    model = load_pretrained("saturn-20m", device="cpu")
    model.eval()

    # Patch record() output dir: metrics land in outdir via RESULTS flush below.
    global RESULTS
    day = build_windows(frames, "day")
    print(f"day windows: {len(day)}", flush=True)
    Eday = embed_all(model, day, args.cache, "day")
    np.savez(os.path.join(args.cache, "labels_day.npz"),
             occupied=np.array([w["occupied"] for w in day]),
             heating=np.array([w["heating"] for w in day]))
    print(f"label balance day: occupied={np.mean([w['occupied'] for w in day]):.3f} "
          f"heating={np.mean([w['heating'] for w in day]):.3f}", flush=True)

    run_classification(args.cache, day, Eday, "day", "regime_occupancy", "occupied")
    run_classification(args.cache, day, Eday, "day", "regime_heating", "heating")
    run_event(args.cache, day, Eday, "day")
    run_anomaly(args.cache, model, day, Eday)
    run_value(args.cache, frames, day, Eday, "day")

    week = build_windows(frames, "week")
    print(f"week windows: {len(week)}", flush=True)
    Eweek = embed_all(model, week, args.cache, "week")
    run_classification(args.cache, week, Eweek, "week", "regime_occupancy", "occupied")
    run_classification(args.cache, week, Eweek, "week", "regime_heating", "heating")
    run_event(args.cache, week, Eweek, "week")
    run_value(args.cache, frames, week, Eweek, "week")

    pd.DataFrame(RESULTS).to_csv(os.path.join(outdir, "metrics.csv"), index=False)
    print("EVAL DONE", flush=True)


if __name__ == "__main__":
    sys.exit(main())
