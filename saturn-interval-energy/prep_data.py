"""REFIT data preparation for the Saturn Phase 0 spike (building-ai-pocs #68).

Builds one 15-minute frame per selected home from the two public REFIT
deposits verified in Step 0:

- Strathclyde cleaned electricity (aggregate mains, ~8 s polling), resampled
  to 15-minute mean kW.
- Loughborough figshare time series: campus weather (15 min), per-home gas
  volume, motion sensors (occupancy proxy), radiator surface temperatures
  (heating signal).

CRITICAL house mapping (proven in the Step 0 electricity addendum):
figshare Household N = electricity House N for N = 1..13, and electricity
House N + 1 for N = 14..20. The mapping is applied explicitly below.

Solar choice (documented in REPORT.md): figshare Households 1, 3, 6, 7, 20
have PV arrays. They are EXCLUDED from every task in this evaluation so net
and gross load are never silently mixed.

Output: one CSV per home in the cache dir, columns:
time (UTC, 15-min grid), elec_kw, gas_m3_per_step, temp_out, rh_out,
solar_kw_m2, motion_frac, rad_temp_c
"""
import argparse
import json
import os
import sys
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
import pandas as pd

NS = {"r": "http://www.refitsmarthomes.org"}

# figshare households used: PV homes 1, 3, 6, 7, 20 excluded.
TRAIN_HOMES = [2, 4, 8, 9, 11, 13]
HELD_OUT_HOME = 10
PV_HOMES = [1, 3, 6, 7, 20]

WEATHER_TYPES = {
    "Air temperature": "temp_out",
    "Relative humidity": "rh_out",
    "Average horizontal solar irradiance": "solar_kw_m2",
    "Wind speed": "wind_ms",
}


def elec_house(figshare_n):
    """Proven mapping from the Step 0 addendum."""
    return figshare_n if figshare_n <= 13 else figshare_n + 1


def parse_survey(survey_path):
    """Return (weather_ids, per-home variable ids by kind)."""
    tree = ET.parse(survey_path)
    root = tree.getroot()
    weather = {}
    for clim in root.iter("{http://www.refitsmarthomes.org}Climate"):
        for var in clim.iter("{http://www.refitsmarthomes.org}TimeSeriesVariable"):
            vt = var.get("variableType")
            if vt in WEATHER_TYPES:
                weather[WEATHER_TYPES[vt]] = int(var.get("id").replace("TimeSeriesVariable", ""))
    homes = {}
    # Variables live under Building elements; BuildingNN holds HouseholdN
    # (verified: each Building contains exactly one Household child, same N).
    for b in root.iter("{http://www.refitsmarthomes.org}Building"):
        hh_ids = [c.get("id") for c in b.iter("{http://www.refitsmarthomes.org}Household")]
        if not hh_ids:
            continue
        n = int(hh_ids[0].replace("Household", ""))
        kinds = {"gas": [], "motion": [], "rad": [], "setpoint": [], "actual": []}
        for var in b.iter("{http://www.refitsmarthomes.org}TimeSeriesVariable"):
            vt = var.get("variableType")
            vid = int(var.get("id").replace("TimeSeriesVariable", ""))
            if vt == "Gas volume":
                kinds["gas"].append(vid)
            elif vt == "Motion":
                kinds["motion"].append(vid)
            elif vt == "Surface temperature":
                kinds["rad"].append(vid)
            elif vt == "Nominal temperature":
                kinds["setpoint"].append(vid)
            elif vt == "Actual temperature":
                kinds["actual"].append(vid)
        homes[n] = kinds
    return weather, homes


def extract_figshare(zip_path, wanted_ids, out_csv):
    """Stream the 1.28 GB figshare CSV once, keeping only wanted variable ids."""
    wanted = {f"TimeSeriesVariable{i}" for i in wanted_ids}
    rows = 0
    with zipfile.ZipFile(zip_path) as z:
        name = z.namelist()[0]
        with z.open(name) as f, open(out_csv, "w") as out:
            out.write("var,time,value\n")
            header = f.readline()
            for line in f:
                try:
                    vid = line.split(b",", 1)[0].decode()
                except Exception:
                    continue
                if vid in wanted:
                    out.write(line.decode())
                    rows += 1
    return rows


def resample_electricity(elec_csv, start, end):
    """Aggregate mains W at ~8 s to 15-min mean kW on a UTC grid."""
    sums = {}
    counts = {}
    for chunk in pd.read_csv(elec_csv, usecols=["Unix", "Aggregate"], chunksize=1_000_000):
        bucket = (chunk["Unix"].to_numpy() // 900) * 900
        agg = chunk["Aggregate"].to_numpy(dtype=float)
        ok = ~np.isnan(agg)
        np.add.at  # noqa - keep linters quiet about the pattern below
        s = pd.Series(agg[ok]).groupby(bucket[ok]).sum()
        c = pd.Series(np.ones(ok.sum())).groupby(bucket[ok]).size()
        for k, v in s.items():
            sums[k] = sums.get(k, 0.0) + v
        for k, v in c.items():
            counts[k] = counts.get(k, 0) + v
    idx = sorted(sums)
    ts = pd.to_datetime(idx, unit="s", utc=True)
    kw = np.array([sums[k] / counts[k] / 1000.0 for k in idx])
    s = pd.Series(kw, index=ts)
    return s[(s.index >= start) & (s.index <= end)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--step0", default=os.path.expanduser("~/workspace/saturn-step0"))
    ap.add_argument("--cache", default=os.path.expanduser("~/workspace/saturn-step0/phase0-cache"))
    ap.add_argument("--start", default="2014-11-01")
    ap.add_argument("--end", default="2015-04-01")
    args = ap.parse_args()
    os.makedirs(args.cache, exist_ok=True)
    start = pd.Timestamp(args.start, tz="UTC")
    end = pd.Timestamp(args.end, tz="UTC")
    grid = pd.date_range(start, end, freq="15min")

    weather_ids, homes = parse_survey(os.path.join(args.step0, "refit_survey.xml"))
    selected = TRAIN_HOMES + [HELD_OUT_HOME]
    wanted = set(weather_ids.values())
    for n in selected:
        for ids in homes[n].values():
            wanted.update(ids)
    print(f"weather ids: {weather_ids}")
    for n in selected:
        print(f"home {n}: " + ", ".join(f"{k}={len(v)}" for k, v in homes[n].items()))

    extract_csv = os.path.join(args.cache, "figshare_extract.csv")
    if not os.path.exists(extract_csv):
        n_rows = extract_figshare(os.path.join(args.step0, "refit_ts.zip"), wanted, extract_csv)
        print(f"extracted {n_rows} figshare rows")
    else:
        print("reusing cached figshare extract")

    fx = pd.read_csv(extract_csv, parse_dates=["time"])
    fx["var"] = fx["var"].str.replace("TimeSeriesVariable", "").astype(int)
    fx = fx[(fx["time"] >= start) & (fx["time"] <= end)]
    print(f"extract rows in window: {len(fx)}")

    def series_for(ids, agg):
        sub = fx[fx["var"].isin(ids)]
        if sub.empty:
            return pd.Series(index=grid, dtype=float)
        piv = sub.groupby("time")["value"].agg(agg)
        return piv.reindex(grid)

    weather = {col: series_for([vid], "mean") for col, vid in weather_ids.items()}

    manifest = {}
    for n in selected:
        kinds = homes[n]
        frame = pd.DataFrame(index=grid)
        epath = os.path.join(args.step0, "refit-electricity", "strathclyde",
                             f"CLEAN_House{elec_house(n)}.csv")
        frame["elec_kw"] = resample_electricity(epath, start, end).reindex(grid)
        # Gas volume readings are consumption per 30-minute interval (not
        # cumulative; verified from the value distribution). Each reading
        # covers [t, t+30min), so half is assigned to each 15-minute bin.
        gas_raw = series_for(kinds["gas"], "last")
        frame["gas_m3_per_step"] = gas_raw.reindex(grid).ffill(limit=1) / 2.0
        frame["temp_out"] = weather["temp_out"]
        frame["rh_out"] = weather["rh_out"]
        frame["solar_kw_m2"] = weather["solar_kw_m2"]
        # Occupancy proxy. The RWE motion sensors do not report a 0/1
        # state: each reading is a motion-event report carrying a device
        # code (-10004 in Jul-Aug 2014, -10003 from Sep 2014 on; in the
        # Nov 2014 to Apr 2015 evaluation window only -10003 occurs).
        # Evidence: the readings cluster in active hours (about 83 percent
        # between 08:00 and 20:00, about 1 percent between 00:00 and
        # 05:00) at irregular intervals, which is event traffic, not a
        # state poll. motion_frac is the fraction of the home's motion
        # sensors with at least one event report in the 15-minute bin;
        # bins with no report are true zeros. See REPORT.md.
        motion = fx[fx["var"].isin(kinds["motion"])]
        if not motion.empty:
            mb = motion.assign(bin=motion["time"].dt.floor("15min"))
            cnt = mb.groupby(["bin", "var"]).size().unstack(fill_value=0)
            cnt = cnt.reindex(columns=kinds["motion"], fill_value=0)
            frame["motion_frac"] = (cnt > 0).mean(axis=1).reindex(grid).fillna(0.0)
        else:
            frame["motion_frac"] = 0.0
        # Radiator iButton timestamps carry a 1-second offset in later
        # logger batches, so aggregate by floored 15-minute bin, not by
        # exact timestamp match.
        rad = fx[fx["var"].isin(kinds["rad"])]
        if not rad.empty:
            binned = rad.assign(bin=rad["time"].dt.floor("15min")).groupby("bin")["value"].mean()
            frame["rad_temp_c"] = binned.reindex(grid)
        else:
            frame["rad_temp_c"] = np.nan
        out = os.path.join(args.cache, f"home_{n}.csv")
        frame.to_csv(out, index_label="time")
        manifest[n] = {
            "elec_house": elec_house(n),
            "rows": int(len(frame)),
            "elec_coverage": float(frame["elec_kw"].notna().mean()),
            "gas_coverage": float(frame["gas_m3_per_step"].notna().mean()),
            "motion_coverage": float(frame["motion_frac"].notna().mean()),
            "rad_coverage": float(frame["rad_temp_c"].notna().mean()),
        }
        print(f"home {n}: {manifest[n]}")
    with open(os.path.join(args.cache, "prep_manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    print("PREP DONE")


if __name__ == "__main__":
    sys.exit(main())
