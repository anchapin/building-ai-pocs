# Proposal 5 — CityJSON-to-simulation round trip for the Roofer output

Status: Proposed. Type: close the open Phase 1 of `address-to-bem-roofer`.
Estimated effort: 25–40 h.
Needs: EnergyPlus 26.2.0 or OpenStudio (not committed; the neural-operator
POC's benchmark expects an `--eplus-dir` install root). No LAZ download.

## Question

Can the val3dity-checked CityJSON outputs from the Main Street Station Roofer
run be converted, with no hand edits, into a runnable EnergyPlus model whose
floor area and volume match the CityJSON geometry?

## Why the repository points here

- `address-to-bem-roofer/REPORT.md` records Phase 0 **PROCEED** on the
  desktop run with two committed outputs:
  `outputs/main_street_station.city.jsonl` (LoD2.2, 309 faces, 536 vertices,
  val3dity INVALID with 2 × `102 CONSECUTIVE_POINTS_SAME`) and
  `outputs/main_street_station_lod12.city.jsonl` (LoD1.2, val3dity VALID).
- The Roofer attributes record `rf_volume_lod22 = 56,212.49 m³` and
  `rf_h_ground = 6.670 m`, `rf_h_roof_max = 39.160 m` (implied 32.49 m above
  terrain, unverified against any published height).
- The Phase 1 conversion (CityJSON → OpenStudio/EnergyPlus) was explicitly
  not started. The val3dity-clean LoD1.2 output is the honest primary input;
  the LoD2.2 output must be rejected or documented as invalid, not hand-repaired.

## Hypotheses

- H1: A scripted, deterministic converter can turn the val3dity-clean LoD1.2
  CityJSON into a closed thermal zone that simulates with zero fatal errors.
- H2: The converted model's floor area and heated volume match values computed
  directly from the CityJSON within 2%.
- H3: The LoD2.2 output cannot be converted cleanly under a no-hand-edit
  policy (it already fails val3dity); its rejection is a recorded result, not
  a failure of the POC.

## Phase 0 (slice 1)

1. Parse both committed CityJSON files with a stdlib-only reader; compute
   footprint area, roof height, and volume directly from the geometry.
   Compare against the Roofer attributes recorded in `REPORT.md`.
2. Write an OpenStudio/EnergyPlus model from the LoD1.2 geometry with a
   documented, fixed set of assumptions (single zone, constructions and
   schedules frozen in the brief; Richmond VA weather file).
3. Run an annual simulation; check the `.err` file for fatal/severe errors,
   floor area/volume agreement, and physically plausible zone temperatures
   (no >60 °C, no <-20 °C).
4. Baseline: a shoebox model built from the footprint and the 32.49 m implied
   height. Report both models' EUI; do not claim calibration.

## Pre-registered gate (fixed before the run)

- **Go (software only)**: scripted conversion runs from a clean checkout;
  EnergyPlus finishes with 0 fatal errors; floor area and volume match the
  CityJSON-derived values within 2%; zone temperatures stay within physical
  bounds.
- **Conditional**: conversion runs with 0 fatal errors but area/volume
  mismatch is 2–10%, or one assumption had to be manual.
- **No-go**: the valid LoD1.2 geometry cannot produce a closed, simulatable
  zone without hand edits, or mismatch >10%.
- **Blocked (environment)**: no EnergyPlus/OpenStudio install available in
  the run VM; recorded (as Phase 0 did for Docker).

## Anti-goals

- No claim of ASHRAE 140 compliance or a validated building model.
- No hand repair of the invalid LoD2.2 Solid.
- No change to `address-to-bem-roofer/` Phase 0 artifacts; the new POC gets
  its own folder (or a clearly scoped Phase 1 section approved in the issue).

## Claims

- [observed] Two CityJSON outputs are committed: `outputs/main_street_station.city.jsonl` (LoD2.2, 28,240 bytes, val3dity INVALID: 2 × `102 CONSECUTIVE_POINTS_SAME`) and `outputs/main_street_station_lod12.city.jsonl` (LoD1.2, 3,886 bytes, val3dity VALID) — source: `address-to-bem-roofer/REPORT.md` (Desktop continuation, Delivered artefacts and val3dity sections).
- [observed] Roofer attributes report `rf_volume_lod22 56,212.49 m³`, `rf_h_ground 6.670 m`, `rf_h_roof_max 39.160 m`, and implied height 32.49 m is unverified — source: `address-to-bem-roofer/REPORT.md` (Run B and Verdict caveat 1).
- [observed] Phase 0 verdict on the desktop run is PROCEED and Phase 1 CityJSON-to-OpenStudio code was not started — source: `address-to-bem-roofer/REPORT.md` (Verdict and closing paragraph of Desktop continuation).
- [inference] Because a val3dity-valid LoD1.2 output already exists in the repo, the remaining risk is the converter and simulator run, not geometry acquisition — from the observations above.
- [unsupported] That the converted LoD1.2 geometry will close as a single thermal zone within the 2% area/volume tolerance — carried as an assumption; NOT a premise for any verdict in this artifact.
