# ADR-008: Release Train, SemVer Policy & Baseline Calibration (`§17`)

- **Status:** Accepted for Expansion II Governance
- **Date:** 2026-11-19
- **Phase:** E2.0
- **Related Probes / Evidence:** `ATLAS_EXPANSION_AGENTS.md §17, §18, §19`, `benchmarks/expansion_ii/results/baseline-v1.2.0.json`
- **Approval Gate (if any):** **A7** (external tag/push/publish) & **A10** (modifying §17 thresholds)

## Context
Atlas stands at `v1.2.0` (`bf5336f5ad2d0c3c43b90f930dec2c5c8a2db1be`, published to GitHub & `noxc`). `ATLAS_EXPANSION_AGENTS.md §18` sketches additive `1.x` milestones (`E2.1`..`E2.12`) followed by `2.0-rc` (`E2.13`). Baseline hardware calibration (`Apple M4`, 16 GiB RAM, `macOS 27.2`, `noxc 2.2.38 --release`) is now recorded in `benchmarks/expansion_ii/results/baseline-v1.2.0.json`.

## Decision
1. **Additive `1.x` Release Train, Single `2.0` Graduation Gate:**
   - Keep `v1.x` strictly additive (`E2.1`..`E2.12`): existing v1.x `Table`, `Cell`, `Expr`, and all 48 test suites stay unbroken (`G1`, `G3`).
   - Do **not** cut `2.0.0-rc` or `2.0.0` until `E2.13` cross-platform/perf/docs/security gates close.
   - Zero git pushes, tags, GitHub releases, or `noxc publish` actions occur without explicit **A7** user approval.
2. **Baseline Calibration Snapshot (Fixed Hardware Reference — `Apple M4`, `noxc 2.2.38 --release`):**
   - `numeric_100k` (`Table` boxed): `18.719 ms` median, `47.55 MB` (`47,546,368 B`) Peak RSS (`14.86x` logical `3.2 MB`).
   - `probe_columnar_feasibility` (100k `Int64Column` sum): `0.021 ms` (`~891x` kernel speedup vs full `Table` numeric pipeline reference, `9` allocs).
   - `groupby_50k` (`Table`): `14.589 ms` median, `24.79 MB` (`24,788,992 B`) Peak RSS (`15.49x`).
   - `window_50k` (`Table`): `61.199 ms` median, `46.14 MB` (`46,137,344 B`) Peak RSS (`28.84x`).
   - `csv_25k` (`read_csv`+`to_csv`): `11.679 ms` median, `20.40 MB` (`20,398,080 B`) Peak RSS (`32.64x`).
   - `json_20k` (`pos_*` tape parse+dump): `14.451 ms` median, `34.13 MB` (`34,127,872 B`) Peak RSS (`28.44x`).
   - `parallel_100k` (`Table` filter+groupby packet clone): `104.061 ms` median, `98.09 MB` (`98,091,008 B`) Peak RSS (`30.65x`).
   - `cold_table_build_100k`: `56.169 ms` wall, `45.97 MB` (`45,973,504 B`) Peak RSS (`14.37x`).
   - External Python peers (`pandas`, `polars`, `pyarrow`, `numpy`): **`unavailable`** on this host (`benchmark_json` records `"unavailable"`, never `0`).
3. **Contract §17 Threshold Freeze (`A10`):**
   The empirical `v1.2.0` RSS (`14.86x`–`32.77x`) and runtime figures validate why Expansion II targets (`<= 2.5x` RSS amplification, `>= 5x` GroupBy/Join, `>= 10x` numeric, `>= 2.5x` 4-thread parallel scaling) are mathematically achievable with unboxed columnar arrays. Section §17 thresholds remain **frozen verbatim**; any future adjustment requires explicit **A10** user approval.

## Alternatives Considered
1. **Immediate `2.0` branch refactor breaking `Table`:** Rejected (`A1`, `G3`).

## Consequences
### Positive
- Every Expansion II phase has frozen quantitative baseline checksums (`tests/expansion_ii/fixtures/baseline_checksums.json`) and signed RSS/runtime CSV/JSON baselines (`benchmarks/expansion_ii/results/MANIFEST.sha256`).
### Negative / Constraints
- Peer comparisons against Polars/Pandas remain `"unavailable"` unless a pinned CI/dev runner installs them as oracle tools.

## Verification Plan
- Re-run `benchmarks/expansion_ii/run_baseline.py` alongside columnar phase suites from `E2.1` onward on identical hardware for apples-to-apples delta reporting.
