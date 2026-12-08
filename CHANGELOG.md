# Changelog

All notable changes to the Atlas library are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.0.0] — 2026-12-08

### Performance & Final Release
- **Atlas-Side Columnar Engine Optimization (Rounds 1 & 2, Zero Compiler/Runtime Changes)**:
  - **Vectorized Comparisons, Kleene 3VL & Bitmask Selection ([df_kernels.nox](df_kernels.nox), [df_array.nox](df_array.nox), [df_optimizer.nox](df_optimizer.nox))**:
    - Added 64-bit word-batched `Float64 op scalar` (`_cmp_float_scalar_chunk`), `Int64 op scalar` (`_cmp_int_scalar_chunk`), and aligned dense column-vs-column comparison fast paths (`_cmp_int_col_chunk`, `_cmp_float_col_chunk`).
    - Added 64-bit word-level `&` / `|` / `^` fast paths in `kernel_kleene_and`, `kernel_kleene_or`, and `kernel_kleene_not` when non-null and chunk-aligned, with overflow-safe `mask_tail_bits` tail masking (fixing `1 << 63` edge cases in `_normalize_bool_words` too).
    - Replaced bit-by-bit selection scanning in `mask_to_selection_indices` with 32-bit overflow-safe SWAR `popcount32`/`popcount64` pre-counting + exact `[0] * total_true` pre-allocation + byte-skipping (`0`/`255` fast path).
    - Added direct single-pass-per-chunk `ChunkedArray.try_filter_by_bool_mask` compaction and wired `series_filter_mask` + single-column `_rel_filter` (preserving scalar-broadcast `mask.len() != rt.row_count` fallback), eliminating intermediate index list allocations on dense 1-column filters.
    - Eliminated double `.rechunk(default_chunk_rows())` full-array copying in `ChunkedArray.take` (`int64`/`float64`) by emitting `default_chunk_rows()`-sized output chunks directly in one pass.
  - **Direct-Indexed GroupBy & Null-Free Sum Fast Path ([df_groupby.nox](df_groupby.nox))**:
    - Added overflow-safe range detection (`_can_dense_int_range`, `span <= 262144`) in `_assign_group_ids_int64_single` using direct slot indexing (`dense_gid[v - min_v]`) instead of `dict[int, int]` hashing while preserving first-occurrence ordering, `drop_nulls`, and `max_groups`.
    - Optimized `sum` (`int64` & `Float64`) in `_fast_agg_spec_column` when `null_count() == 0` by hoisting chunk null checks, inlining `abs`, omitting redundant valid counts, and materializing directly via `series_int_width` / `series_floats`.
  - **Intrusive Linked-List & Direct-Indexed Join ([df_relational.nox](df_relational.nox))**:
    - Replaced per-key heap `list[int]` bucket allocations in `_rel_join_single_int_fast` with `r_head` + flat intrusive `r_next: list[int]`, and added direct-indexed dense range (`_can_dense_join_range`, `span <= 262144`) with 2-pass exact `out_l`/`out_r` pre-allocation for non-null `inner` joins.
    - Skipped redundant `< 0` `take_padded` scans in `_materialize_join_output` on non-nullable join sides (`inner`/`left` left columns, `inner`/`right` right columns).
- **Peer Matrix Benchmark (`benchmarks/expansion_ii/run_e2_13_peer_matrix.py`, Darwin `arm64`, `--release`, `POLARS_MAX_THREADS=1`, exact checksum parity)**:
  - `filter_sum` (`200k`): **`0.383 ms`** (from `53.482 ms` baseline, **~139.6×** faster; Pandas `0.497 ms` [`0.77×`], Polars `0.163 ms` [`2.35×`]).
  - `groupby` (`100k`, `1k` groups): **`0.399 ms`** (from `2.800 ms`, **~7.02×** faster; **faster than Polars `0.713 ms` [`0.56×`]** & **Pandas `1.205 ms` [`0.33×`]**).
  - `join` (`25k × 25k` inner): **`0.458 ms`** (from `4.224 ms`, **~9.22×** faster; Pandas `0.672 ms` [`0.68×`], Polars `0.387 ms` [`1.18×`]).
  - `sql_filter_groupby` (`100k`): **`0.587 ms`** (from `28.349 ms`, **~48.3×** faster; **faster than Polars `0.641 ms` [`0.92×`]** & **Pandas `1.461 ms` [`0.40×`]**).
- **Verification**: `noxc test` (`62/62` passing), all 23 core modules `--profile freestanding`, `wasm32-wasi`, `--strict-spawn-shared`, QBE cross-backend runs, and `noxc sbom .` (`"nox:native": "false"`).

## [2.0.0-rc.1] — 2026-12-02

### Added
- **Optimization, Cross-Platform Maturity & `2.0.0-rc.1` Release Readiness (E2.13)**:
  - Added unified RC Peer Matrix benchmark (`benchmarks/expansion_ii/bench_e2_13_rc.nox` & `run_e2_13_peer_matrix.py`) comparing `Atlas Legacy`, `Atlas Columnar`, `Polars 2.2.0` (`POLARS_MAX_THREADS=1`), and `Pandas 3.1.2` with external `/usr/bin/time -l` OS Peak RSS and exact checksum parity (`results/e2_13_peer_matrix.{json,csv,sha256}`). Reported wins (100k GroupBy `2.800 ms` / `9.55 MB` RSS vs Pandas `4.601 ms` / `122.02 MB`) and honest losses (Lazy `filter_sum` `53.482 ms` vs Polars `0.504 ms`, `sql_filter_groupby` `28.349 ms` vs Polars `2.983 ms`, 25k `join` `4.224 ms` vs Polars `1.499 ms`).
  - Added `tests/rc_stress_security_test.nox` (v1.2 `X-COMPAT` roundtrips, SQLi/depth fuzz, Arrow IPC & Parquet truncation/magic fuzz, `CancelToken`/`BudgetExceededError`/`SpillStore` cleanup stress) and [E2.13-security-threat-model.md](docs/expansion-ii/E2.13-security-threat-model.md).
  - Expanded `.github/workflows/ci.yml` with 23-module `--profile freestanding`, `--strict-spawn-shared`, `wasm32-wasi`, 62-suite `noxc test`, 14-suite Expansion II QBE matrix, and Expansion II examples.
  - Added [api-freeze-2.0-rc.md](project/api-freeze-2.0-rc.md) and [E2.13-release-readiness-2.0-rc.md](docs/expansion-ii/E2.13-release-readiness-2.0-rc.md); bumped `nox.json` to `2.0.0-rc.1` upon maintainer authorization.
  - Added clean fail-closed Windows guard (`CsvImportError`/`UnsupportedFeatureError`) for Zstd in `archive.nox`, `df_io_batch.nox`, and `df_parquet_io.nox` to prevent upstream `nox.zstd` (`zstd.zig:21`, `noxc <= v2.2.166`) stack overflow crashes on Windows (macOS & Linux retain full Zstd support).
- **Pandas Ergonomics, Feature Engineering, Householder QR OLS & Safe Adapters (`df_index.nox`, `df_features.nox`, `df_analytics.nox`, `adapters/ecosystem_interop.nox`, `atlas_core.nox`, `atlas.nox` E2.12)**:
  - Added 100% `--profile freestanding` & `wasm32-wasi` portable `df_index.nox` (`Index`, `MultiIndex`, `IndexedFrame` with inclusive `.loc_slice` vs half-open `.iloc_slice`, duplicate/null policies, `reindex`, `align_indexed`), `df_features.nox` (`one_hot_encode_rel`, `series_cut`/`series_qcut`, `rel_lag_features`, `series_clean_strings`, deterministic/group/time `train_test_split_rel`, bounded `group_apply_rel`), and `df_analytics.nox` (`DenseMatrix`, Householder QR `ols_fit`/`ols_fit_rel`/`ols_predict` with collinearity `AggregationError`, and `chart_*_json`).
  - Added separate optional `adapters/ecosystem_interop.nox` (never imported by core facades): XSS-escaped `rel_to_safe_html_table`, `rel_to_markdown_table`, zero-PII `rel_to_telemetry_summary_json`, and honest `ecosystem_adapter_status()`. Added cookbook [E2.12-ergonomics-cookbook.md](docs/expansion-ii/E2.12-ergonomics-cookbook.md).
  - Verified (`tests/ergonomics_analytics_test.nox`, `tests/expansion_ii/verify_ols_oracle.py`, `examples/ergonomics_analytics_workflow.nox`): `ols_fit` matches `NumPy` `lstsq`; all 23 core modules pass `--profile freestanding`; `wasm32-wasi`/`wasmtime`, QBE, `--release`, and `--strict-spawn-shared` pass; `noxc sbom .` reports `"nox:native": "false"`; `61/61` `noxc test` pass.
- **Pure-Nox Declarative SQL Frontend (`df_sql_ast.nox`, `df_sql.nox`, `df_sql_host.nox`, `errors.nox`, `main.nox`, `atlas_core.nox`, `atlas.nox` E2.11)**:
  - Added `SqlError(AtlasError)` and 100% `--profile freestanding` & `wasm32-wasi` portable `df_sql_ast.nox` (`SqlLimits`, `tokenize_sql`, recursive-descent `parse_sql_query` for `atlas_sql_v1` with `line`/`col` error spans) + `df_sql.nox` (`SqlParam`, `SqlRegistry`, `sql_dialect_capabilities`, binder/scope ambiguity & correlated-subquery rejection, `LogicalPlan` lowering onto `optimize_plan` + `execute_plan_with_context`, Kleene 3VL NULL & 0-row ungrouped `COUNT(*)` semantics, `CancelToken`/budget enforcement).
  - Added hosted `df_sql_host.nox` (`SQLContext` and read-only `run_sql_cli` with confined `--root-dir` & explicit `--table name=path`) and `atlas sql` CLI dispatch in `main.nox` (`sql_adapter.nox` retained as DDL/insert text helper).
  - Verified (`tests/sql_ctx_test.nox`, `tests/expansion_ii/verify_sql_oracle.py`, `examples/sql_context_workflow.nox`, `benchmarks/expansion_ii/run_e2_11_sql.py`): 12 analytical SQL queries match **both `SQLite` and `DuckDB 2.0.1`**; all 20 core modules pass `--profile freestanding`; `wasm32-wasi`/`wasmtime`, QBE, `--release`, and `--strict-spawn-shared` pass; `noxc sbom .` reports `"nox:native": "false"`; `60/60` `noxc test` pass; `100k` SQL vs Fluent benchmark shows identical checksums and near-zero frontend overhead (`0.610 ms` vs `0.642 ms` filter+project, `3.696 ms` vs `4.024 ms` groupby+sort).
- **Pure-Nox Apache Parquet + Pushdown (`df_parquet.nox`, `df_parquet_io.nox`, `df_dataset.nox`, `atlas_core.nox`, `atlas.nox` E2.10)**:
  - Added 100% `--profile freestanding` and `wasm32-wasi` portable `df_parquet.nox`: bounded Thrift Compact Protocol reader/writer (`ParquetLimits`), pure-Nox Snappy block codec (`snappy_compress`/`snappy_decompress` with varint & ratio bomb guards), `DataPage` V1 & V2 + `DictionaryPage` (`RLE_DICTIONARY`/`PLAIN_DICTIONARY`) + `PLAIN` decoding, flat nullable DTypes (`Bool`, `Int8/16/32/64`, `UInt8/16/32/64`, `Float64`, `Utf8`, `Binary`, `Date32`, `Timestamp` ms/us/ns UTC/naive, `Decimal128`), NaN-safe statistics emission, projection pushdown, conservative NaN-safe RowGroup pruning, and explicit `UnsupportedFeatureError` for `Float32`/`Float16`/`INT96`/nested `max_rep_level>0`/`DELTA_*`/`BROTLI`/`LZ4`/`PARE`.
  - Added hosted `df_parquet_io.nox` (`hosted_parquet_ext_codec` for `GZIP` & `ZSTD` via `nox.gzip`/`nox.zstd`, atomic `.atlas-tmp` + `rename`, `overwrite=False`, `read_parquet`/`write_parquet`/`sink_parquet`/`scan_parquet`) and integrated `format="parquet"` into `df_dataset.nox` (`DatasetBatchReader`, `dataset_pushdown_capabilities`).
  - Verified (`tests/parquet_test.nox`, `tests/expansion_ii/verify_parquet_oracle.py`, `examples/parquet_workflow.nox`, `benchmarks/expansion_ii/run_e2_10_parquet.py`): bidirectional wire roundtrip passed with **two independent producers (`PyArrow 26.0.1` & `DuckDB 2.0.1`)** across Uncompressed, Snappy, GZIP, ZSTD, and DataPage V2; all 18 core modules pass `--profile freestanding`; `wasm32-wasi`/`wasmtime`, QBE, `--release`, and `--strict-spawn-shared` pass; `noxc sbom .` reports `"nox:native": "false"`; `59/59` `noxc test` pass; `100k` 10-RG projection + pruning achieves **`7.469 ms` (`73.77 MB/s`, `6.56×` speedup)** vs full scan `49.015 ms`.
- **Pure-Nox Apache Arrow IPC Interop (`df_arrow_ipc.nox`, `df_arrow_io.nox`, `atlas_core.nox`, `atlas.nox` E2.9)**:
  - Added 100% `--profile freestanding` and `wasm32-wasi` portable `df_arrow_ipc.nox`: validated FlatBuffers MetadataVersion V5 reader/builder (`ArrowIpcLimits` bounds enforcement), bit-exact `f64_to_ieee_bits`/`f64_from_ieee_bits` (`-0.0`, `NaN`, `±Inf`, subnormals) and `decimal128_to_le16`/`decimal128_from_le16`, Arrow IPC Stream & File framing (`encode_arrow_ipc_*`, `decode_arrow_ipc_*`, `rel_to/from_arrow_ipc_*`), all 18 flat DTypes + `Categorical` `DictionaryBatch` + `ArrowNestedBatch` (`ListColumn`, `StructColumn` including sliced non-zero offsets), and explicit `UnsupportedFeatureError` rejection for `Float16/32`, `LargeUtf8/Binary/List`, `Time`/`Interval`/`Union`/`Map`/`FixedSize`, non-UTC timezones, extension metadata, `isDelta=true`, and `BodyCompression`. (`E2.9.4` C Data FFI remains explicitly gated on A2/A4/A5/A11.)
  - Added hosted `df_arrow_io.nox` (`ArrowWriteOptions`, `write_ipc_file`, `read_ipc_file`, `write_ipc_stream_file`, `read_ipc_stream_file`, `write_ipc_nested_file`, `read_ipc_nested_file` with `canonicalize_confined_path`, `.atlas-tmp` + `rename`, `overwrite=False`).
  - Verified (`tests/arrow_ipc_test.nox`, `tests/expansion_ii/verify_arrow_pyarrow_oracle.py`, `examples/arrow_ipc_workflow.nox`, `benchmarks/expansion_ii/run_e2_9_arrow.py`): bidirectional `PyArrow 26.0.1` wire roundtrip passed; all 17 core modules pass `--profile freestanding`; `wasm32-wasi`/`wasmtime`, QBE, `--release`, and `--strict-spawn-shared` pass; `noxc sbom .` reports `"nox:native": "false"`; `58/58` `noxc test` pass; `100k` 4-column benchmark reaches `106.14 MB/s` (`24.507 ms`) File decode and `106.69 MB/s` (`24.378 ms`) Stream decode.
- **Dataset, Streaming Columnar I/O & Database Bridge (`df_io_batch.nox`, `df_dataset.nox`, `df_db.nox`, `atlas.nox` E2.8)**:
  - Added hosted `df_io_batch.nox` (`nox.fs.open_read`/`open_write` streaming without full-file reads): byte-level RFC-4180 `ColumnarCsvReader` (multi-line UTF-8 quotes across arbitrary chunk splits, BOM/CRLF, custom delimiter, leading-zero ID preservation as `Utf8`, exact `> 2^53` `Int64`, projection pushdown framing all columns, post-parse `filter_expr` pushdown, strict vs permissive `bad_rows`/`type_errors`), streaming `ColumnarNdjsonReader` (`> 2^53` `Int64` & `Decimal`, strict object validation), `read_compressed_bounded` (`.gz`/`.zst` byte + ratio bomb protection), and atomic multi-part `CsvBatchWriter` / `NdjsonBatchWriter` (`.atlas-tmp` + `rename`, `overwrite=False`, `safe_spreadsheet`, `nan_policy`).
  - Added hosted `df_dataset.nox`: `discover_dataset_files` (sorted `nox.glob.glob`, `nox.path.safe_join` traversal guard, `max_files`, Hive `key=value` parsing), `DatasetBatchReader` (partition pruning before opening files, typed Hive columns, `filter_expr` pushdown, single-FD sequential scan), and explicit `dataset_pushdown_capabilities`.
  - Added hosted `df_db.nox`: `nox.db.DbConnection` + lazy `std.DynLib` `nox.sqlite` (zero compile-time native lib dependency), `quote_db_identifier`, `db_placeholder`, `redact_db_url`, `read_db_query` / `write_db_table` (parameterized binding, no silent DDL, `BEGIN`/`COMMIT` + full `ROLLBACK` on mid-batch errors), and `read_sqlite_query` / `write_sqlite_table`.
  - Verified (`tests/io_dataset_db_test.nox`, `examples/io_dataset_db_workflow.nox`, `benchmarks/expansion_ii/run_e2_8_io.py`): passes LLVM, QBE, `--release`, `--strict-spawn-shared`; all 16 core modules keep `--profile freestanding` and `atlas_core` keeps `wasm32-wasi`; `noxc sbom .` reports `"nox:native": "false"`; `57/57` `noxc test` pass; `csv_batch` `50k` uses `43.42 MB` RSS (`0.67×` vs legacy `64.83 MB`), `csv_proj2` `200k` reaches `25.41 MB/s` (`6.0×` speedup vs full 4-col scan), `csv_sink` `200k` reaches `36.87 MB/s`.
- **Temporal, Window & Statistics Toolkit (`df_temporal.nox`, `df_timezone.nox`, `df_window_ext.nox`, `df_stats.nox`, `df_types.nox`, `atlas_core.nox`, `atlas.nox` E2.7)**:
  - Added `DTypeId.Duration` (`id_code=18`, `dtype_duration(time_unit)`) with canonical `"DR:<unit>:<amt>"` hash keys (`df_hash.nox`) and `ATLASSP1` v1 wire serialization (`df_spill.nox`).
  - Added 100% `--profile freestanding` & `wasm32-wasi` portable `df_temporal.nox`: proleptic Gregorian calendar (`days_from_civil`/`civil_from_days` with negative pre-1970 epochs & century leap rules), ISO parse/format, explicit separation of `FixedDuration` vs `CalendarInterval` (month-end clamping) and `FixedOffset`, Series temporal arithmetic/parts/truncation, `rel_group_by_dynamic`, `rel_resample` (including exact `Decimal` sums), `series_interpolate` (`linear`/`time`), and partitioned `rel_join_asof_ex`.
  - Added hosted `df_timezone.nox` (`atlas.nox` only, wrapping `nox.timezone`): `tz_is_supported`, `tz_resolve_local_ms` (strict offset != zone ID guard; explicit DST spring-forward `raise`/`shift_forward`/`shift_backward`/`null` and fall-back `raise`/`earliest`/`latest`/`null` policies), `series_tz_localize`, `series_tz_convert`, and `series_tz_format_iso`.
  - Added freestanding `df_window_ext.nox` (leaving legacy `WindowContext` intact): $O(n)$ monotonic deque `min`/`max`/`count` in `series_rolling` + `max_quadratic_ops` guard, `series_rolling_time` (`both`/`left`/`right`/`neither`), `series_shift`/`series_diff`/`series_pct_change`, `series_ewm_mean` (`adjust`/`ignore_nulls`), `series_ffill`/`series_bfill`, and partition-isolated `rel_partition_fill` & `rel_partition_rolling`.
  - Added freestanding `df_stats.nox`: Neumaier-centered two-pass `series_weighted_mean`/`series_weighted_variance` (`frequency`/`reliability`, `1e12` offset stable), 5-mode `series_quantile_exact`/`series_iqr_exact`, `series_skewness`/`series_kurtosis`, deterministic `series_mode`, `series_percentile_rank`, `series_histogram`, `rel_describe_stats`, pairwise `series_cov`/`series_corr` (`pearson`/`spearman`/`kendall` $\tau_b$ ties), `rel_corr_matrix` (`max_cols`/`max_kendall_n`), and opt-in seeded mergeable `HllSketch` (overflow-safe `_wrap_mul64` SplitMix64) & `KllQuantileSketch`.
  - Verified (`tests/temporal_window_stats_test.nox`, `examples/temporal_window_stats_workflow.nox`, `benchmarks/expansion_ii/run_e2_7_toolkit.py`): passes across LLVM, QBE, `--release`, `--strict-spawn-shared`, `wasm32-wasi`/`wasmtime`, and `--profile freestanding` across all 16 core modules (`56/56` `noxc test`); `100k` `roll_min_w1024` **`14.750 ms`** (`7.78 MB` RSS, `17.8×` vs bounded exact `roll_mean_w64`), `ewm_mean` **`5.405 ms`**, `resample_10s` **`11.559 ms`**, `asof_ex` `50k×25k` **`43.150 ms`**.
- **Out-of-Core Spill Engine, Partitioned Operators & Provenance Recovery (`df_spill.nox`, `df_out_of_core.nox`, `df_exec.nox`, `df_optimizer.nox`, `atlas.nox` E2.6)**:
  - Added hosted `df_spill.nox` (exported via `atlas.nox` only; core `atlas_core.nox` remains 100% `--profile freestanding` and `wasm32-wasi` clean): `SpillConfig`, `SpillMetrics`, `SpillStore`, `SpillRunWriter`, `SpillRunReader`, `encode_batch_frame`/`decode_batch_frame` (`ATLASSP1` v1 binary format with pre-allocation bounds, SHA-256 payload verification, and optional fail-closed `xchacha20-poly1305` / `chacha20-poly1305` / `aes-256-gcm` AEAD), fault-injection modes (`disk_full`, `permission`, `partial_write`, `corrupt_checksum`), validated `sweep_orphan_spill_dirs` (`atlas.spill.owner.v1`), and `DatasetSnapshot` / `create_dataset_snapshot` (`exclude_dir` guard + mtime/size/SHA-256 `verify_unchanged`).
  - Added hosted `df_out_of_core.nox`: `external_sort_rel`, `external_top_k_rel` (bounded runs, `eff_fan_in <= max_open_fds - 1` K-way merge, stable `__atlas_ooc_ord`), `external_group_by_rel` (`exact_policy="exact"`, bounded recursive salted-hash repartitioning, streaming sort-fold `_sort_fold_segments_skew` for hot-key skew), `external_join_rel` (`inner`/`left`/`right`/`full`/`semi`/`anti`, deterministic order restoration, fanout guard via `BatchSink("memory_collect")` vs streaming `BatchSink`), and `execute_plan_out_of_core` reporting `spill_bytes` / `spill_files` on `ExecutionProfile` (`df_optimizer.nox`) and `QueryMetrics` (`df_exec.nox`).
  - Verified (`tests/out_of_core_spill_test.nox`, `examples/out_of_core_spill_workflow.nox`, `benchmarks/expansion_ii/run_e2_6_spill.py` on `--release`): all 8 test suites pass across LLVM, QBE, `--release`, and `--strict-spawn-shared`; at `3.0×` input/budget ratio, Sort (`132,208 B` tracked, `2.95 MB` spill), GroupBy (`172,635 B` tracked), 95% hot-key skew (`189,840 B` tracked), and Hash Join (`91,315 B` tracked) maintain exact checksum parity with `0` leaked spill dirs.
- **Batch Streaming Pipeline, Shared-Nothing Parallel Scheduler & Memory Budget (`df_exec.nox`, `df_parallel.nox`, `df_array.nox`, `df_lazy.nox`, `errors.nox` E2.5)**:
  - Added E2.5 error hierarchy (`ExecutionError`, `CancelledQueryError`, `BudgetExceededError(ResourceLimitError)`, `FormatError`), backwards-compatible `ExecutionProfile` runtime telemetry (`engine_used`, `backend_reported`, `actual_workers`, `peak_tracked_bytes`, `isolation_clone_ns`, `isolation_clone_bytes`, `batches_processed`, `status`), and `LazyFrame.collect_with_options` / `collect_streaming` / `sink_streaming`.
  - Added pull-based freestanding/WASM-portable batch pipeline (`CancelToken`, `ExecutionOptions`, `execution_options_unbounded`, `QueryContext`, `QueryMetrics`, `RecordBatch`, `BatchPullResult`, `BoundedBatchQueue`, `BatchSource`, `BatchSink`, `check_plan_streaming_eligibility`, `execute_plan_streaming`, `execute_plan_with_context`) enforcing row + byte batch ceilings, checked memory budgets, cooperative deadline/cancel handling (`allow_partial_on_cancel`), nested `child_context` `max_threads=1` clamping, and explicit `engine="streaming_required"` rejection vs `engine="auto"` fallback traces (`tests/exec_streaming_test.nox` across LLVM, QBE, and `wasm32-wasi`/`wasmtime`).
  - Added shared-nothing `TaskGroup[T]` parallel execution (`df_parallel.nox`) with zero-alias `ColChunk.deep_clone_slice` (`df_array.nox`), deterministic left-to-right `PartialAggState.merge()`, sibling cancellation/draining on worker failure (zero detached tasks), explicit QBE serial fallback (`backend_reported="qbe_serial_fallback"`), `--strict-spawn-shared` cleanliness, and full Eager/Lazy/Serial/`2w`/`4w` exact parity (`tests/parallel_scheduler_test.nox` across LLVM, `--release`, and QBE; `54/54` total test suites).
  - Calibration (`benchmarks/expansion_ii/bench_e2_5_exec.nox` on Apple M4 `--release`): `500k` streaming `sink_streaming` used **`106,608 B`** (`0.0062x`) internal tracked RAM vs **`17.06 MB`** in-memory; `500k` `4w` parallel Filter+Project reached **`19.733 ms`** (**`3.17x`** speedup vs `1w` `62.576 ms`) with `0.743 ms` (`3.77%`) isolation clone cost.
- **`LazyFrame` Logical Plan DAG & Rule Optimizer (`df_plan.nox`, `df_optimizer.nox`, `df_lazy.nox`, `errors.nox` E2.4)**:
  - Added `PlanError(AtlasError)` and immutable 17-node logical DAG (`Scan`, `DataFrameSource`, `Projection`, `WithColumns`, `Filter`, `Aggregate`, `Join`, `Sort`, `Limit`, `Slice`, `Distinct`, `Union`, `Window`, `Explode`, `Sink`, `Materialize`, `UdfBarrier`) with deterministic monotonic IDs, bounded `collect_schema()` metadata planning (zero full scan), text/JSON `explain`, and versioned callback-free serialization (`"atlas.plan.v1"`).
  - Added 6-pass bounded fixpoint `optimize_plan` with rewrite-cycle detection, safe constant folding, 3VL Kleene boolean simplification, projection/predicate/limit pushdown, pure source dedup caching, join build-side selection, `Sort + Limit` Top-K fusion, forbidden rewrite guards (outer-join null side, limit-before-sort/join/group, exception visibility, `UdfBarrier`), and `ExecutionProfile` telemetry (`tests/lazy_opt_test.nox` with `1,050` seeded differential plans; `200k` 10-column pushdown cuts decoded columns `10 -> 3` by `70%`).
- **Relational Engine, Reshape, Nested Columns & Columnar Window (`df_hash.nox`, `df_groupby.nox`, `df_relational.nox`, `df_frame.nox` E2.3)**:
  - Added lossless collision-safe key hashing & exact post-hash equality comparison (`canonical_scalar_key`, `canonical_composite_key`, `keys_equal_rows`), distinguishing `2^53` vs `2^53+1`, normalizing `-0.0`/`+0.0`, and isolating IEEE `NaN` vs `Null`.
  - Added `RelTable`, `GroupAggSpec`, mergeable `PartialAggState` (Neumaier compensated summation & Chan parallel Welford variance merge), `FrameGroupBy` (`group_by().agg()/agg_specs()/count()`), null-key preservation (`drop_nulls` opt-in), `max_groups`/`max_unique_state` budgets, and zero-string-alloc single-key `Int64`/`Utf8` chunked fast paths.
  - Added `DataFrame.join` (`inner`, `left`, `right`, `full`, `cross`, `semi`, `anti` + single-key `Int64` fast path), cardinality preflight (`one_to_one`/`one_to_many`/`many_to_one`/`many_to_many`), pre-materialization `max_output_rows` overflow checks, `join_sorted_merge`, and temporal/integer `join_asof` (`backward`/`forward`/`nearest` + `tolerance` + `by` partitions).
  - Added `unique` (`first`/`last`/`none`), `is_duplicated`, `top_k`, `concat_frames` (`vertical`/`diagonal`/`horizontal`), `unpivot`, `pivot` (duplicate-key `AggregationError`), `crosstab`, `transpose`, `value_counts`, `rank_col`, seeded/weighted `sample_rows`, `ListColumn` (`explode_list`), `StructColumn` (`unnest_struct`), and non-destructive `FrameWindowContext` (`df.window(...)`).
  - Benchmarks (`benchmarks/expansion_ii/bench_e2_3_relational.nox`, Darwin arm64 M4 `--release`): `100k` GroupBy **`3.215 ms`** (**`5.77x` speedup**, `0.355x` RSS), `25k x 2.5k` Join **`0.767 ms`** (**`7.85x` speedup**, `0.535x` RSS), `1M` skew GroupBy **`28.019 ms`** (`50.05 MB` Peak RSS), verified by `tests/relational_engine_test.nox` (51/51 total test suites) across LLVM, QBE, and `wasm32-wasi`.
- **Vectorized Kernels & Typed `ColExpr` Expression DSL (`df_kernels.nox`, `df_expr.nox`, `df_frame.nox` E2.2)**:
  - Added `KernelMeta` semantic registry, checked `Int64` `+`/`-`/`*`/`//`/`%` (`INT64_MIN // -1`, div-by-zero checks, fast-math OFF), scalar reference oracles (`scalar_oracle_*`), Kleene 3-valued boolean logic (`col_and`, `col_or`, `col_not`, `Null` vs `NaN` distinction), Neumaier/Welford reductions, cumulative/diff ops, locale-independent UTF-8 + Turkish `I/İ/ı/i` string helpers, bounded regex, temporal `dt_year..second`, `when/then/otherwise`, `coalesce`, `cast`/`try_cast` diagnostics, trusted host `UdfSpec` barriers, AST node/depth caps, and `expr_from_legacy` adapter.
  - Added chunk-level fast paths + monotonic `ChunkedArray.take()` cursor, yielding **`1.788 ms`** median (**`16.71x` speedup**) and `56.66 MB` Peak RSS (`0.765x`) vs legacy `Table` (`29.881 ms`, `74.07 MB`) on 200k-row eager filter+project+sum (`benchmarks/expansion_ii/bench_e2_2_eager.nox`), verified by `tests/kernels_expr_test.nox` (50/50 total test suites) across LLVM, QBE, and `wasm32-wasi`.
- **Columnar Core Storage (`df_types.nox`, `df_array.nox`, `df_series.nox`, `df_frame.nox`, `atlas_core.nox`, `atlas.nox`)**:
  - Added immutable logical `DType` / `DTypeId` descriptors (`Null`, `Bool` bit-packed, `Int8`/`16`/`32`/`64`, `UInt8`/`16`/`32`/`64`, `Float64`, `Utf8`, `Binary`, `Date`, `DateTime`, `Decimal`, `Categorical`), with explicit `UnsupportedFeatureError` for `Float32` (no silent `Float64` widening).
  - Added bit-packed `NullBitmap` with tail-bit normalization, checked integer/slice arithmetic (`checked_mul_nonneg`, `checked_add_nonneg`, `checked_slice_bounds`), `MemoryTracker`, and RFC-3629 strict/replacement UTF-8 validation.
  - Added `ColChunk`, `ChunkedArray`, single-owner sealed column builders (`Int/UInt64/Float/Bool/Utf8/Binary/Decimal/Categorical`), `FrameSchema`, `Series`, `DataFrame`, and `DTypeError` (`errors.nox`).
  - Added zero-aliasing deep-snapshot conversion methods `Table.to_frame()` and `DataFrame.to_table()`, plus `atlas_core.nox` portable entrypoint verified on `wasm32-wasi` (`wasmtime`) and QBE/LLVM.
- **Verification & Benchmarks (`tests/columnar_storage_test.nox`, `examples/columnar_basics.nox`, `benchmarks/expansion_ii/bench_e2_1_1m.nox`)**:
  - 1,000,000-row numeric sum on Apple M4 (`noxc 2.2.38 --release`): `5.198 ms` median (`13.84x` faster than legacy `Table` `71.917 ms`), OS Peak RSS `53.33 MB` (`0.124x` of legacy `Table` `428.67 MB`).
- **Governance, Probes & ADRs (`E2.0`)**:
  - Recorded capability audit ([project/capability-audit.md](project/capability-audit.md)), baseline benchmarks, public API inventory, and ADRs `ADR-001`–`ADR-008`.

## [1.2.0] - 2026-11-19

### Added & Improved
- **Explicit Module Visibility (`__all__`, Nox `v2.2.5`)**:
  - Added `__all__: list[str]` across 18 core modules (`errors`, `schema`, `sort`, `stats`, `csv_adapter`, `json_adapter`, `delimited`, `io`, `temporal`, `archive`, `parallel_exec`, `join`, `window`, `reshape`, `concat`, `sql_adapter`, `key_encoding`, `table`) to encapsulate internal `_...` helpers at compile time while keeping constant/facade modules open.
- **Nox 2.2 Ergonomics (`atlas.nox`, `window.nox`)**:
  - Added `type TableRow = list[Cell]` module-level alias and non-breaking variadic convenience functions `select_cols(t, *cols)`, `drop_cols(t, *cols)`, and `concat_all(*tables)` in `atlas.nox`.
  - Updated `WindowContext` null-policy validation to use scalar `match / case` and verified pointer-Optional attribute-path narrowing (`v2.2.37`) and raw regex literals (`r"..."`).
- **CI, SBOM & Cross-Backend Matrix (`.github/workflows/ci.yml`, `.github/workflows/release.yml`, `tests/nox_2_2_features_test.nox`)**:
  - Added `tests/nox_2_2_features_test.nox` (total **48** test suites) and added `--strict-spawn-shared`, `noxc sbom .`, `benchmark_json.nox`, and QBE `nox_2_2_features_test` verification to CI and Release Gate.

## [1.1.0] - 2026-11-19

### Added & Improved
- **Zero-Allocation `nox.json.pos_*` Tape JSON Parser (`json_adapter.nox`)**:
  - Upgraded `table_from_json` (and `table_from_json_rows`) to traverse parsed JSON documents using `pos_root`, `pos_at`, `pos_kind`, `pos_len`, `pos_find`, `pos_key`, `pos_int`, `pos_number`, `pos_bool`, `pos_str`, and `pos_dump` with $O(1)$ schema key tracking — parsing 20,000 objects in **9 ms** (explicit schema) without per-cell `JsonValue` allocations.
- **Hot-Loop Concatenation & Pre-Allocation Optimizations (`table.nox`, `parallel_exec.nox`, `benchmarks/benchmark_json.nox`)**:
  - Rewrote `Table.to_grid_string` and `Table.print_preview` using `nox.strings.repeat`, `[0] * n` / `["---"] * n`, and `nox.strings.join`.
  - Added `[0] * n` single-allocation pre-allocation in `parallel_exec.sort_partition_indices` and added `benchmarks/benchmark_json.nox` (including 6-round 20,000-row GC churn verification).

## [1.0.1] - 2026-11-19

### Added & Improved
- **`--strict-spawn-shared` Concurrency Lint Compliance (`parallel_exec.nox`)**:
  - Isolated per-worker slice inputs inside `_sort_part_slice_worker` so `noxc check --strict-spawn-shared` passes across `atlas.nox`, `atlas_fast.nox`, and `tests/parallel_test.nox` with zero errors.
- **Structured Exception Chaining (`raise X from Y` / `Exception.cause`, Nox `v2.2.22`)**:
  - Preserved lower-level `.cause` across wrapped exceptions in `json_adapter.nox`, `io.nox`, `streaming.nox`, `archive.nox`, `temporal.nox`, `atlas_fast.nox`, and `values.nox`.
- **Schema Validation & Regression Hardening (`validation.nox`, `tests/validation_test.nox`, `tests/parallel_test.nox`, `tests/tsv_test.nox`)**:
  - Added explicit `"decimal"` and `"datetime"` labels to `validation.rule_type`, verified `D1.2` copy-back list mutations across all core modules, and added concurrent worker overflow exception propagation and CRLF delimited boundary tests.

## [1.0.0] - 2026-11-15

### Added & Improved
- **Stable Production v1.0.0 Release (`nox.json`, `atlas.nox`, `atlas_fast.nox`, `main.nox`)**:
  - Finalized `nox.json` (`"version": "1.0.0"`, `"source": "nox"`) and audited all public exports across `atlas.nox` and `atlas_fast.nox`.
  - Added `ResourceLimitError` and `UnsupportedFeatureError` to `errors.nox` and re-exported them in `atlas.nox`, completing the `AGENTS.md` §13 error hierarchy.
  - Updated cross-platform CI (`.github/workflows/ci.yml`) and Release Gate (`.github/workflows/release.yml`) workflows to type-check `atlas.nox`, `atlas_fast.nox`, and `main.nox`, run all **47** test suites, verify the expanded QBE & LLVM cross-backend test matrix, and execute both window and parallel benchmarks.
  - Updated `README.md`, `docs/api.md`, `docs/capabilities.md`, `docs/roadmap.md`, and `docs/compatibility.md` for `v1.0.0`.

## [0.11.0] - 2026-11-15

### Added & Improved
- **Opt-In Desktop Turbo Module (`atlas_fast.nox` — `noxclibs`)**:
  - Created standalone `atlas_fast.nox` keeping core `atlas.nox` 100% free of `noxclibs.a` for freestanding/minimal targets:
    - **`nox.yyjson`**: `table_from_json_fast`, `table_from_json_relaxed` (comments + trailing commas), `table_from_json5` (unquoted keys + single quotes), `read_json_file_fast`, `read_json_file_fast_safe` with exact 64-bit integer, `TYPE_DECIMAL`, and `TYPE_DATETIME` preservation.
    - **`nox.xxhash`**: `cell_xxh3_64`, `row_xxh3_64`, `row_xxh3_128_hex`, and collision-safe `dedup_table_fast` / `dedup_all_fast` with type-prefixed canonical keys and Decimal normalization.
    - **`nox.pcre2`**: `compile_pcre2`, `filter_pcre2`, `filter_pcre2_compiled`, and `replace_pcre2` with JIT compilation support and `PCRE2_IGNORECASE` / `PCRE2_MULTILINE` / `PCRE2_DOTALL` / `PCRE2_EXTENDED` flags.
    - **High-Speed Compression (`nox.lz4`, `nox.zstd.compress`, `nox.brotli`)**: `write_csv_lz4`, `read_csv_lz4`, `write_json_lz4`, `read_json_lz4`, `write_csv_zst_fast`, `read_csv_zst_fast` (interoperable with portable `atlas.read_csv_zst`), `write_json_zst_fast`, `read_json_zst_fast`, `decompress_brotli_text`, `read_csv_br`, `read_json_br`.
- **Typed `enum` / `match` Modernization & $O(1)$ Schema Lookup (`values.nox`, `expr.nox`, `schema.nox`)**:
  - Added `enum CellKind` (`Null`, `Int`, `Float`, `Str`, `Bool`, `Decimal`, `DateTime`) and `enum ExprOp` (`Eq` .. `EqCi`) with exhaustive `match / case` converters and `Cell.cell_kind()`, `Cell.type_name()`, `Expr.expr_op()`, `Expr.op_name()` while preserving 100% backward compatibility with `TYPE_*` and `OP_*` integer constants.
  - Upgraded `Schema` with `col_index_map: dict[str, int]` for $O(1)$ `index_of` / `has_column` and `nox.collections.Set[str]` in `drop_columns`.
- **`@dataclass` + `@derive("json", "order", "copy")` Row Interop (`json_adapter.nox`, `examples/dataclass_workflow.nox`)**:
  - Added `table_to_json_rows(t)` and `table_from_json_rows(json_objects, explicit_schema)` for seamless round-trip conversion between `@dataclass @derive("json", "order", "copy")` records and `Table` rows, plus `prop_json_rows_roundtrip` in `tests/property_test.nox`.
- **Test Suite Scale**:
  - Total test suites: **47** (added `tests/fast_adapter_test.nox` and `tests/dataclass_interop_test.nox`), passing 100% across LLVM and QBE.

## [0.10.0] - 2026-11-15

### Added & Improved
- **Exact Base-10 Decimal Column Type (`TYPE_DECIMAL = 5`, `values.nox`, `stats.nox`, `table.nox`, `groupby.nox`, `window.nox`, `reshape.nox`, `streaming.nox`, `json_adapter.nox`, `sql_adapter.nox`)**:
  - Integrated `nox.decimal.Decimal` as first-class `TYPE_DECIMAL` cells (`cell_decimal`, `cell_decimal_str`, `Cell.as_decimal`) for exact financial and accounting math without binary floating-point rounding drift (`0.10 + 0.20 == 0.30`).
  - Added `stat_sum_decimal`, `stat_mean_decimal`, `Table.sum_decimal`, `Table.mean_decimal`, `StreamingCsvReader.sum_decimal`, and Decimal support across `GroupBy` (`agg_sum`, `agg_mean`), `StreamingGroupedTable`, `WindowContext` (`with_cumulative_sum`, `with_moving_average`), `pivot_table`, `melt`, and SQL DDL (`NUMERIC` / `DECIMAL(38, 10)`).
  - Canonical hash-key normalization (`key_encoding.nox`) ensures `10.00` (Decimal), `10` (Int), and `10.0` (Float) share identical group/join keys while preserving full precision for non-dyadic and >53-bit decimals (`D:<normalized>`).
- **DateTime & Timezone Support (`TYPE_DATETIME = 6`, `TYPE_DATE = 6`, `values.nox`, `temporal.nox`, `expr.nox`)**:
  - Added UTC epoch-millisecond `TYPE_DATETIME` / `TYPE_DATE` cells (`cell_datetime`, `cell_datetime_ms`, `cell_date`, `cell_datetime_str`, `parse_datetime_ms`) with strict ISO-8601 date/timestamp/offset parsing and Hinnant calendar round-trip validation.
  - Added `temporal.nox` (`timezone_is_supported`, `datetime_utc_offset`, `datetime_to_local`, `datetime_from_local`, `datetime_format_iso`, `table_parse_datetime`, `table_format_datetime_iso`) with universal `"UTC"` support and `nox.timezone.is_supported()` gating for IANA timezone databases.
- **Portable Compressed & Archive Dataset Adapters (`archive.nox`)**:
  - Added `.csv.gz`, `.json.gz`, `.delim.gz` read/write (`compress_gzip_text`, `decompress_gzip_text`, `read_csv_gz`, `write_csv_gz`, `read_json_gz`, `write_json_gz`, plus `*_safe` path-confined variants).
  - Added portable `.csv.zst` and `.json.zst` decompression via pure-Zig `nox.zstd.decompress`.
  - Added multi-table `.zip` (`pack_zip_tables`, `write_zip_tables`, `unpack_zip_tables`, `read_zip_tables`) and `.tar.gz` (`pack_tar_tables`, `write_tar_gz_tables`, `unpack_tar_tables`, `read_tar_gz_tables`) bundle adapters using binary-safe `compress_gzip_bytes`/`decompress_gzip_bytes` and strict archive entry path-traversal guards.
- **Shared-Nothing Deterministic Parallel Execution (`parallel_exec.nox`, `io.nox`, `table.nox`, `groupby.nox`, `window.nox`)**:
  - Added opt-in `parallel: bool = False` execution to `Table.filter`, `GroupedTable.aggregate` / `agg`, and `WindowContext`, plus `read_csv_files_parallel` and `read_csv_files_concat_parallel`.
  - Constructed disjoint, per-worker deep-cloned packets (`_FilterSlicePacket`, `_AggSlicePacket`, `_SortPartSlicePacket`, `_ReadCsvPacket`) and re-entrant CSV parsing to eliminate cross-thread ARC reference-count races and `nox.csv` global state collisions across both LLVM and QBE backends.
- **Test Suite Scale**:
  - Total test suites: **45** (`decimal_test`, `datetime_timezone_test`, `archive_test`, `parallel_test`, plus expanded `property_test`), passing 100% across LLVM and QBE.

## [0.9.7] - 2026-11-15

### Added & Improved
- **JSON Int64 Precision & Native Tape Key Lookup (`json_adapter.nox`)**:
  - Migrated integer detection and parsing to `nox.json.as_int` and `nox.json.number_text`, preserving exact 64-bit signed integers above $2^{53}$ (e.g. `9007199254740993`) and rejecting out-of-range integers explicitly with `JsonImportError` rather than truncating silently via `float`.
  - Replaced linear object key scanning with `nox.json.get_or_null` native tape lookup and fixed symmetric `TYPE_INT` / `TYPE_FLOAT` numeric promotion during schema discovery regardless of row order.
- **Path-Confined I/O & Atomic Writes (`io.nox`, `streaming.nox`, `atlas.nox`)**:
  - Added optional `atomic: bool = False` (`nox.fs.write_string_atomic`) to file write helpers.
  - Added `nox.path.safe_join`-backed confinement helpers (`resolve_safe_path`, `read_*_file_safe`, `write_*_file_safe` with `atomic=True` default, and `open_csv_stream_safe`) rejecting `..` and root-escaping paths.
- **Slice-Based Delimited Parsing & Multi-Char Delimiter Safety (`delimited.nox`)**:
  - Replaced character-by-character string concatenation in `parse_delimited` with slice-based segment accumulation + `nox.strings.join`.
  - Rewrote `dump_delimited` using `nox.strings.contains`, `nox.strings.replace`, and `nox.strings.join`, and fixed a multi-character delimiter boundary bug caught by `nox.property` where fields containing partial delimiter prefixes (e.g. `"|"` under delimiter `"||"`) were left unquoted.
- **Portable Regex, Suffix, and Case-Insensitive Filters & Validation (`expr.nox`, `validation.nox`, `atlas.nox`)**:
  - Added `col_ends_with`, `col_regex_match` (`nox.regex`), `col_eq_ignore_case`, and `rule_regex`.
  - Upgraded `is_valid_email_str` to zero-allocation `nox.strings.byte_at` scanning and reduced `TableValidator.filter_valid` / `filter_invalid` from quadratic scanning to $O(N)$ dict membership checks.
- **Seeded Property-Based Test Suite (`tests/property_test.nox` & `tests/nox_2_1_features_test.nox`)**:
  - Added shrinking property tests (`nox.property`) for delimited round-trip, JSON int64 precision round-trip, stable sort ordering, GroupBy conservation, and WindowContext/melt invariants.
  - Updated `docs/capabilities.md` audit baseline from `noxc 2.0.86` to `noxc 2.1.186`.
- **Test Suite Scale**:
  - Total test suites: **41**, verified across QBE and LLVM backends.

## [0.9.6] - 2026-11-02

### Added & Improved
- **Neumaier Summation IEEE-754 Special Value Protection (`stats.nox`, `values.nox`, `atlas.nox`)**:
  - Fixed a critical edge-case where Infinity inputs (`+Inf`, `-Inf`) combined with finite numbers collapsed to `NaN` in Neumaier's compensated summation loop due to `(sum_f - t) + x` evaluating to $\infty - \infty = \text{NaN}$.
  - Special floating-point values are now tracked and handled strictly under IEEE-754 semantics:
    - `[+Inf, 1.0]` $\to$ `+Inf` (both for sum and mean).
    - `[-Inf, 1.0]` $\to$ `-Inf` (both for sum and mean).
    - `[+Inf, -Inf]` $\to$ `NaN` (indeterminate form).
    - `[NaN, ...]` $\to$ `NaN` (non-signaling NaN propagation).
  - Implemented exact Infinity predicate suite in `values.nox` (`is_inf`, `is_pos_inf`, `is_neg_inf`) and re-exported through the top-level `atlas` facade.
- **Signed 64-bit Integer Floor Division Contract (`values.nox`, `atlas.nox`, `docs/`)**:
  - Verified and formally documented that `checked_div_int64` implements strict floor division ($\lfloor a / b \rfloor$, rounding toward negative infinity) identically across both LLVM and QBE compiler backends:
    - `-7 // 2 = -4`, `7 // -2 = -4`, `-7 // -2 = 3`, `7 // 2 = 3`.
  - Added targeted assertions in `tests/values_test.nox` and `tests/backend_matrix_test.nox`.
- **Automated Cross-Backend Execution Matrix in CI (`.github/workflows/ci.yml`, `.github/workflows/release.yml`)**:
  - Integrated automated testing across compiler backends in GitHub Actions CI and Release Gate:
    - Validates both `--backend llvm` and `--backend qbe` on `backend_matrix_test.nox` and `reference_comparison_test.nox`.
- **Multi-Scale Cardinality & Heavily Skewed Zipfian GroupBy Suite (`tests/high_cardinality_test.nox`)**:
  - Expanded `tests/high_cardinality_test.nox` into a multi-distribution stress suite on 100,000 synthetic rows:
    1. High cardinality: 50,000 distinct groups (2 rows/group) executing in ~36 ms.
    2. Low cardinality: 10 groups (10,000 rows/group).
    3. Heavily skewed Zipfian distribution: 1 dominant group with 80,000 rows and 1,000 tail groups (20 rows each) executing in ~25 ms with 100% aggregation accuracy and zero hash collision degradation.
- **Test Suite Scale**:
  - Total test suites: **39**, all passing 100% across LLVM and QBE backends.

## [0.9.5] - 2026-11-01

### Added & Improved
- **Comprehensive 64-bit Checked Arithmetic Suite (`values.nox`, `atlas.nox`)**:
  - Added `checked_sub_int64(a: int, b: int, context_msg: str = "") -> int` with `INT64_MAX` and `INT64_MIN` boundary checks, raising `ShapeError` on numeric underflow/overflow.
  - Added `checked_mul_int64(a: int, b: int, context_msg: str = "") -> int` with signed bounds validation and overflow detection, raising `ShapeError`.
  - Added `checked_div_int64(a: int, b: int, context_msg: str = "") -> int` with division-by-zero protection and two's complement boundary overflow protection (`INT64_MIN // -1`), raising `ShapeError`.
  - Re-exported `checked_sub_int64`, `checked_mul_int64`, and `checked_div_int64` from top-level `atlas` facade alongside `checked_add_int64`.
- **Neumaier Compensated Summation Algorithm (`stats.nox`)**:
  - Replaced naive float accumulation in `stat_sum` and `stat_mean` with Neumaier compensated summation.
  - Automatically captures low-order floating-point rounding errors ($s + c$), preventing catastrophic cancellation when summing numbers of vastly different magnitudes (e.g. $[10^{16}, 1.0, -10^{16}]$ resolves accurately to $1.0$ rather than collapsing to $0.0$).
- **Cross-Backend Compatibility Matrix Test Suite (`tests/backend_matrix_test.nox`)**:
  - Comprehensive 6-part test suite validating execution determinism across Nox compiler backends and target architectures:
    1. 64-bit integer limits and checked arithmetic boundary overflows.
    2. IEEE 754 floating-point operations, NaN non-reflexivity, and Infinity behavior.
    3. Type-distinct composite hash keys across strings, integers, floats, booleans, and nulls.
    4. Stable sorting tie preservation across duplicate primary keys.
    5. Multi-byte UTF-8 string encoding across Turkish characters (ç, ğ, ı, ö, ş, ü), CJK scripts, and emojis.
    6. Complete `AtlasError` exception hierarchy validation (`SchemaError`, `ColumnNotFoundError`, `ShapeError`, `AggregationError`, `SortError`, `CsvImportError`, `JsonImportError`, `SqlError`).
- **Ground-Truth Reference Comparison Test Suite (`tests/reference_comparison_test.nox`)**:
  - Validates Atlas outputs directly against precomputed ground-truth values from Pandas 2.x, Polars 1.x, and SQL standard:
    1. Multi-key GroupBy with count, sum, mean, sample variance ($n-1$), sample stddev ($n-1$), min, max, and integer sum.
    2. Window functions (`row_number`, `rank`, `dense_rank`, `lag`, `lead`, `cumulative_sum`, `moving_average`) with rank tie handling ($1, 2, 2, 4, 5$).
    3. Reshaping via `pivot_table(agg_func="sum")`.
    4. Wide-to-long format transformation via `melt`.
    5. Two-table full outer join via `join_full`.
- **High Cardinality Hash GroupBy Stress Test (`tests/high_cardinality_test.nox`)**:
  - Validated hash partitioning and `dict[str, SingleAggState]` aggregation performance with 50,000 distinct groups on 100,000 synthetic rows, executing and verifying in ~37 ms.
- **Benchmark Partition Cardinality Scaling (`benchmarks/benchmark_window.nox`)**:
  - Added multi-cardinality benchmark evaluating $K=10$, $K=100$, and $K=1,000$ partitions on 50,000 rows, confirming consistent 2.6x to 3.1x speedup of `WindowContext` pipeline over standalone calls across varying cardinality densities.
- **Cross-Platform Windows Portability & File-Locking Fixes (`streaming.nox`, `tests/`)**:
  - Replaced Unix-specific `/tmp/` paths in `tests/io_test.nox` and `tests/tsv_test.nox` with portable relative paths (`temp_*.csv`, `temp_*.json`, `temp_*.tsv`), fixing test failures on Windows where `C:\tmp` does not exist.
  - Enforced proactive file handle closure (`self.close()`) before raising `CsvImportError` in `streaming.StreamingCsvReader`, preventing Windows OS sharing violations (`ERROR_SHARING_VIOLATION`) during file cleanup.
- **Cross-Platform Continuous Integration Matrix (`.github/workflows/ci.yml`)**:
  - Automated CI matrix running across `ubuntu-latest`, `macos-latest`, and `windows-latest`.
  - Automatically installs native Nox toolchains on Linux/macOS and Windows PowerShell.
  - Verifies typecheck (`noxc check`) across all 21 core modules, executes all 39 test suites, window benchmarks, and 7 representative example applications.
- **Automated Cross-Platform Release Gate (`.github/workflows/release.yml`)**:
  - Attached automated gate requiring 100% test passage across Ubuntu, macOS, and Windows before releasing tags.
  - Automatically validates tag vs `nox.json` version alignment, extracts changelog notes, and publishes GitHub releases.
- **GitHub Community Standards & Documentation**:
  - Added GitHub issue templates (`bug_report.yml`, `feature_request.yml`), PR template, and Contributor Covenant v2.1 `CODE_OF_CONDUCT.md`.
  - Revamped `README.md` with SVG status badges, architecture diagrams, benchmark tables, cross-platform matrix, and documentation index.
- **Test Suite Scale**:
  - Total test suites expanded to **39**, all passing with 100% pass rate.

## [0.9.4] - 2026-11-01

### Added & Improved
- **Unified 64-bit Integer Checked Arithmetic (`values.nox`, `atlas.nox`)**:
  - Implemented `checked_add_int64(a: int, b: int, context_msg: str = "") -> int` along with `INT64_MAX` ($9223372036854775807$) and `INT64_MIN` ($-9223372036854775807 - 1$) boundary constants.
  - Re-exported from top-level `atlas` facade.
  - Unified all integer summation across Atlas under the same overflow contract, raising actionable `ShapeError` on boundary overflow instead of silent hardware bit-wraparound:
    1. `groupby.agg_sum` on `TYPE_INT` columns computes exact integer sums, raises `ShapeError` on overflow, and preserves `TYPE_INT` cell type.
    2. `streaming.StreamingCsvReader.sum` on `TYPE_INT` columns enforces 64-bit checked arithmetic across chunk boundaries.
    3. `streaming.SingleAggState` (Streaming GroupBy sum) preserves `TYPE_INT` and validates integer overflow.
    4. `table.Table.sum_val` uses `stat_sum_int` with `checked_add_int64` for integer columns.
    5. `stats.stat_sum_int` provides public checked integer vector summation.
    6. `reshape.pivot_table(sum)` and `window.cumulative_sum` unified to use `checked_add_int64`.
- **WindowContext Option A Independent Pipeline Contract & Clear Error Reporting (`window.nox`)**:
  - Adopted explicit Option A pipeline contract: all window functions in a `WindowContext` pipeline evaluate independently against base table columns to maintain optimal throughput and zero redundant allocations.
  - Referencing a pending pipeline column before `.to_table()` now raises an actionable `SchemaError` ("cannot reference pending pipeline column '...': WindowContext pipeline operates independently on base table columns; call .to_table() first to chain dependent window calculations") rather than a generic `ColumnNotFoundError`.
- **Statistically Rigorous Multi-Iteration Benchmark with 100% Differential Verification (`benchmarks/benchmark_window.nox`)**:
  - Synchronized Scenario B (control group) and Scenario C (pipeline) with strictly identical ordering parameters (`partition_by=["dept"]`, `order_by=["val"]`, `ascending=True`).
  - Implemented 10 timed iterations per scenario with median, minimum, and maximum latency reporting.
  - Empirically demonstrated **~2.89x median speedup** (352 ms control group median vs 122 ms pipeline median on 100,000 synthetic rows).
  - Added end-of-benchmark verification comparing all 100,000 rows and 7 columns cell-by-cell between Scenario B and Scenario C, proving 100% mathematical and value equivalence.
- **Comprehensive Edge Case & Large Dataset Differential Test Suites**:
  - Added Section 18 to `tests/window_edge_cases_test.nox` verifying `SchemaError` on pending column references.
  - Added Section 19 to `tests/window_edge_cases_test.nox` executing a large diverse differential test (1,000 rows with mixed types, null values, and multiple partitions across all 7 window functions) proving 100% cell equality.
  - Added INT64 overflow tests in `tests/stats_test.nox` (direct boundaries and `Table.sum_val`), `tests/groupby_test.nox` (`groupby.agg_sum`), and `tests/streaming_edge_cases_test.nox` (`StreamingCsvReader.sum` and `StreamingGroupedTable.aggregate`).

## [0.9.3] - 2026-11-01

### Added & Improved
- **WindowContext Order Key Validation & Multi-Column Ties (`window.nox`)**:
  - Implemented strict validation in `with_rank` and `with_dense_rank` ensuring `order_col` matches the context's ordering key (`self.order_cols[0]`). Raises `SortError` when `order_col` diverges from the context's order specification or when ranking without an `order_by` clause.
  - Added multi-column tie evaluation in `with_rank` and `with_dense_rank`: ties are only declared when ALL order columns match across consecutive rows in a partition, preserving exact SQL semantics.
- **Lazy Column Buffering in WindowContext (`window.nox`)**:
  - Eliminated intermediate full-table copying during window method chaining. Computed window columns are buffered lazily in `pending_columns` and materialized in a **single pass** when `.to_table()` is called ($O(N)$ allocation instead of $K \times O(N \times C)$).
  - Validates output column uniqueness against base schema and pipeline buffers upfront (`SchemaError`).
- **Cumulative Sum Parameter Precedence & Documentation (`window.nox`, `docs/api.md`, `docs/capabilities.md`)**:
  - Explicitly documented the precedence rule: `null_policy` is the primary modern API. When `null_policy != "skip"`, it takes full precedence; when `null_policy == "skip"` and `skip_null == False`, `skip_null` acts as a backward-compatible alias for `null_policy="null_row"`.
- **64-bit Signed Integer Overflow Protection in Pivot Table (`reshape.nox`)**:
  - Added proactive 64-bit signed integer overflow and underflow checks in `pivot_table(agg_func="sum")` for integer columns, raising `ShapeError` on numeric boundary overflow.
- **Scientifically Rigorous Control Group Benchmark (`benchmarks/benchmark_window.nox`)**:
  - Added Scenario B control group measuring 4 independent standalone window calls (re-partitioning & re-sorting 4x with repeated allocations) alongside Scenario A (single window) and Scenario C (WindowContext pipeline).
  - Empirically verified **3.17x speedup** on 100,000 synthetic rows (304 ms standalone vs 96 ms pipeline).
- **Comprehensive Window Validation & Differential Tests (`tests/window_edge_cases_test.nox`, `tests/reshape_test.nox`)**:
  - Added tests for `with_rank` / `with_dense_rank` order mismatch raising `SortError`.
  - Added tests for multi-column tie ranking in rank and dense_rank.
  - Added cell-by-cell differential equality test verifying that pipeline output is 100% bitwise and value identical to independent standalone window calls.
  - Added pipeline duplicate output column collision tests (`SchemaError`).
  - Added `pivot_table(sum)` int64 overflow test (`ShapeError`).

## [0.9.2] - 2026-11-01

### Added & Improved
- **Fluent WindowContext Pipeline (`window.nox`, `table.nox`, `atlas.nox`)**:
  - `WindowContext` can now be instantiated once via `table.window(partition_by=..., order_by=..., ascending=...)` or `atlas.WindowContext(t, ...)`.
  - Added fluent chainable methods: `.with_row_number()`, `.with_rank()`, `.with_dense_rank()`, `.with_lag()`, `.with_lead()`, `.with_cumulative_sum()`, `.with_moving_average()`, and `.to_table()`.
  - Partitioning and $O(N \log N)$ stable merge-sorting are executed strictly **once** across multiple chained window operations, reducing multi-window execution time by >2.5x on large tables (verified at 215 ms for 4 window columns over 100,000 rows).
  - All standalone functional window APIs (`row_number`, `rank`, etc.) delegate directly to `WindowContext`.
- **Pivot Column Distinct Type Collision Prevention (`reshape.nox`)**:
  - In both `pivot` and `pivot_table`, added validation to detect collisions where distinct cell values have identical string representations (e.g. integer `1` and string `"1"`). Raises `SchemaError` when different cells produce colliding column names.
- **Enhanced Cumulative Sum Null Policy (`window.nox`)**:
  - Added `null_policy: str = "skip"` supporting:
    - `"skip"`: running total continues uninterrupted across nulls (default).
    - `"null_row"`: yields null only on null rows, subsequent values resume accumulation.
    - `"propagate"`: once a null is encountered, all subsequent rows in that partition remain null.
  - Fully backward compatible with `skip_null: bool`.
- **64-bit Signed Integer Overflow Protection in Window Cumulative Sum (`window.nox`)**:
  - Implemented proactive bounds checks against 64-bit signed integer limits (`INT64_MAX = 9223372036854775807`, `INT64_MIN = -9223372036854775807 - 1`).
  - Raises actionable `ShapeError` on overflow/underflow rather than allowing silent CPU wraparound.
- **Window Edge Cases & Differential Ordering Tests (`tests/window_edge_cases_test.nox`)**:
  - Expanded test suite with:
    - `null_policy="propagate"` verification.
    - INT64 positive overflow and negative underflow exceptions.
    - All-null window and oversized window handling in `moving_average`.
    - `WindowContext` multi-function fluent pipeline execution.
    - Explicit verification of NULL vs NaN vs finite float relative ordering in Window context (ascending: finite < NaN < NULL).
- **100,000 Row Window Benchmark (`benchmarks/benchmark_window.nox`)**:
  - Added 100,000 row benchmark demonstrating single window vs chained `WindowContext` pipeline performance (134 ms single vs 215 ms 4-column chained pipeline).

## [0.9.1] - 2026-11-01

### Added & Improved
- **Consolidated WindowContext Engine (`window.nox`)**:
  - Introduced unified `WindowContext` architecture that centralizes order column resolution, hash-based row partitioning, and partition-level stable merge-sorting.
  - Reduced redundant sort and partition traversal code across `row_number`, `rank`, `dense_rank`, `lag`, `lead`, `cumulative_sum`, and `moving_average` by ~70%, isolating each window function to pure mathematical evaluation.
- **Explicit Missing/Null Semantics in Window Functions**:
  - `cumulative_sum`: Added explicit `skip_null: bool = True` parameter:
    - When `skip_null=True` (default): Missing (null) values do not affect the running total; the current accumulated sum is retained.
    - When `skip_null=False`: Missing values trigger null propagation, producing `cell_null()` on null rows while preserving accurate accumulation for subsequent rows.
  - `moving_average`: Clarified `min_periods` semantics as the number of *valid, non-missing numeric observations* within the sliding window. Added strict validation raising `ShapeError` when `min_periods > window_size` or `min_periods < 1`.
- **Full Outer Join Key Preservation Verification (`join.nox`)**:
  - Verified and strictly asserted full key preservation in `join_full_keys` when joining across asymmetric key column names (e.g. `employee_id` vs `staff_id`). Unmatched right rows correctly retain their original right key value (`staff_id=42`) while left columns are padded with `cell_null()`.
- **Pivot Column Name Collision Safeguards (`reshape.nox`)**:
  - Added strict validation in `pivot` and `pivot_table` against column collisions:
    - Raises `SchemaError("pivot column value '...' collides with index column name '...'")` if a pivot category matches `index_col`.
    - Raises `SchemaError("pivot column value cannot be empty string")` if a pivot category is `""`.
- **Comprehensive Window Edge-Case Test Suite (`tests/window_edge_cases_test.nox`)**:
  - Added 9 exhaustive edge-case test scenarios:
    1. Empty table window evaluation across all functions.
    2. Single-row partitions.
    3. `lag` and `lead` with `offset > partition_size`.
    4. Descending order (`ascending=False`).
    5. Pure-tie partitions (all identical values).
    6. Null and NaN sorting order.
    7. `cumulative_sum` `skip_null=True` vs `skip_null=False` (null propagation).
    8. `moving_average` `min_periods > window_size` validation.
    9. 64-bit integer sum preservation near `INT64_MAX`.
  - Total test suites: 36 (100% passing).

## [0.9.0] - 2026-11-01

### Added
- **Window Functions Module (`window.nox`)**:
  - Implemented standard SQL and Pandas-style analytical window functions with non-destructive row ordering and full partitioning/ordering support:
    - `row_number(t, output_col="row_nr", partition_by=None, order_by=None, ascending=True)`: Assigns sequential 1-based integers to rows within each partition.
    - `rank(t, order_col, output_col="rank", partition_by=None, ascending=True)`: Computes rank with gaps on ties (e.g., 1, 2, 2, 4).
    - `dense_rank(t, order_col, output_col="dense_rank", partition_by=None, ascending=True)`: Computes consecutive rank without gaps on ties (e.g., 1, 2, 2, 3).
    - `lag(t, target_col, output_col="lag", offset=1, partition_by=None, order_by=None, ascending=True, default_val=None)`: Fetches previous row value by offset within partition.
    - `lead(t, target_col, output_col="lead", offset=1, partition_by=None, order_by=None, ascending=True, default_val=None)`: Fetches subsequent row value by offset within partition.
    - `cumulative_sum(t, target_col, output_col="cumsum", partition_by=None, order_by=None, ascending=True)`: Running cumulative summation for integer and floating-point columns.
    - `moving_average(t, target_col, window_size, output_col="moving_avg", partition_by=None, order_by=None, ascending=True, min_periods=1)`: Sliding window moving average with configurable window size and minimum period thresholds.
  - Fluent `Table` instance methods: `.with_row_number()`, `.with_rank()`, `.with_dense_rank()`, `.with_lag()`, `.with_lead()`, `.with_cumulative_sum()`, `.with_moving_average()`.
- **Table Reshaping Module (`reshape.nox`)**:
  - `melt(t, id_vars, value_vars=None, var_name="variable", value_name="value")`: Wide-to-long format transformation with automatic value column resolution and numeric type promotion (int + float -> float, mixed -> string).
  - `pivot(t, index_col, columns_col, values_col)`: Long-to-wide format transformation. Enforces uniqueness of index-column pairs, raising `ShapeError` on duplicate entries.
  - `pivot_table(t, index_col, columns_col, values_col, agg_func="mean")`: Long-to-wide format with aggregations on duplicate entries:
    - Supported aggregate functions: `"mean"`, `"sum"`, `"count"`, `"min"`, `"max"`, `"first"`, `"last"`.
  - Fluent `Table` instance methods: `table.melt()`, `table.pivot()`, `table.pivot_table()`.
- **Advanced Relational Joins (`join.nox`)**:
  - `join_full_keys(left, right, left_on, right_on, suffix_left="_left", suffix_right="_right")` & `join_full(left, right, on, suffix_left="_left", suffix_right="_right")`:
    - Full Outer Join retaining unmatched left rows (with null right columns) and unmatched right rows (with null left columns, preserving right join key).
    - Automatically marks all joined columns as nullable to ensure schema soundness.
  - `join_cross(left, right, suffix_left="_left", suffix_right="_right")`:
    - Cartesian product join ($M \times N$ rows) with automatic duplicate column renaming via customizable suffixes.
  - Fluent `Table` instance methods: `table.join_full()`, `table.join_cross()`, `table.join_inner()`, `table.join_left()`.
- **New Unit & Property Test Suites**:
  - `tests/window_test.nox`: Tests global/partitioned row numbers, rank/dense_rank ties, lag/lead boundaries, cumulative sums, and sliding moving averages.
  - `tests/reshape_test.nox`: Tests wide-to-long melt, long-to-wide pivot, duplicate detection, and pivot_table aggregations.
  - `tests/advanced_join_test.nox`: Tests full outer joins with unmatched rows on both sides, cross joins, and empty table edge cases.
  - Total test suites: 35 (all 35 passing).

## [0.8.0] - 2026-11-01

### Added
- **Streaming Transform Pipeline (`StreamingCsvReader`)**:
  - Added fluent, chainable stream transformations:
    - `.filter(predicate: Expr)`: Evaluates declarative AST expressions chunk-by-chunk on the stream. Non-matching rows are dropped immediately, never accumulating in memory. Automatically traverses multiple intermediate chunks when filtering sparse records.
    - `.select(col_names: list[str])`: Drops unselected columns at the chunk boundary, drastically reducing working set width. Supports column reordering and validates schema.
    - `.to_table() -> Table`: Drains the transformed stream into an in-memory typed `Table` in a single call while safely releasing file resources via `try...finally`.
    - Direct stream aggregations: `.count()`, `.sum(col)`, `.mean(col)`, `.variance(col, is_sample)`, `.std(col, is_sample)`.
- **Online Hash GroupBy Engine (`StreamingGroupedTable`)**:
  - Implemented an online state-aggregation engine for streaming GroupBy that processes unbounded datasets in bounded $O(G \times K + B + R \times S)$ memory (where $G$ is unique groups, $K$ is key columns, $B$ is chunk buffer, $R$ is rows per chunk, and $S$ is average row size).
  - Maintains `SingleAggState` per unique group rather than storing raw row lists in memory, enabling multi-million row aggregations on constrained hardware.
  - Full support for composite grouping keys, collision bucket tracking with exact cell equality verification, and simultaneous multi-metric aggregations:
    - `agg_count()`: exact row count per group.
    - `agg_count_non_missing(col)`: non-missing observation count per group.
    - `agg_sum(col)`: running sum.
    - `agg_mean(col)`: online running mean.
    - `agg_variance(col, is_sample)` / `agg_std(col, is_sample)`: Welford running variance and sample standard deviation.
    - `agg_min(col)` / `agg_max(col)`: running extrema.
  - Ergonomic convenience methods: `.agg(agg_def)` for single aggregate and `.count(output_col)` for frequency tables.
  - Module-level functional API: `stream_group_by(path, keys, aggs, options)`.
- **Default Output Columns for Aggregate Definitions (`groupby.nox`)**:
  - Updated all `agg_*` functions (`agg_sum`, `agg_mean`, `agg_std`, `agg_variance`, `agg_min`, `agg_max`, `agg_count_non_missing`) with optional `output_col: str = ""` defaulting to `"op_colname"` (e.g. `agg_sum("amount")` automatically outputs `"sum_amount"`).
  - Added `.agg(agg_def)` to in-memory `GroupedTable` for unified API symmetry across in-memory and streaming modes.
- **Dedicated Streaming Pipeline Test Suite (`tests/streaming_pipeline_test.nox`)**:
  - Added 6 thorough pipeline test cases covering basic filters, chained filters, projection, direct stream stats, single-key and composite-key online GroupBy with sample/population variance, sparse multi-chunk filters, and full fluent chains. Total test suites: 32 (100% passing).

## [0.7.4] - 2026-11-01

### Fixed & Improved
- **Empty Delimiter Validation (`StreamingCsvReader.__init__`)**:
  - Added explicit validation in `StreamingCsvReader.__init__` rejecting empty delimiters: raises `CsvImportError("delimiter cannot be empty")` when `len(self.options.delimiter) == 0`.
  - Guarantees 100% validation parity between offline `parse_delimited` and streaming reader initialization.
- **Empty File Explicit Schema Preservation (`StreamingCsvReader.next_chunk`)**:
  - Fixed schema retention when reading an empty (0-byte or 0-data-row) file with an explicit schema.
  - Rather than returning an empty table with 0 columns, `next_chunk()` returns `Table(self.schema, [])`, preserving caller-specified column names, data types, and nullabilities.
- **Consolidated Byte Accounting (`consume_bytes` Helper)**:
  - Centralized all stream byte counting and `max_record_bytes` overflow checks into `StreamingCsvReader.consume_bytes(amount: int)`.
  - Eliminated duplicate inline logic across `feed_chunk` and `finish_parser`, eliminating risk of uncounted byte branches during parser state machine transitions.
- **Randomized LCG Property-Based Differential Fuzzing (`tests/streaming_differential_test.nox`)**:
  - Implemented a pure Nox Lehmer Linear Congruential Generator (`LcgRng`) with prime modulus $2^{31}-1$.
  - Added `test_randomized_lcg_differential()` that generates randomized CSV datasets across diverse seeds (`seed=42`, `seed=1337`, `seed=2026`, `seed=9999`), testing varied column types, multi-char delimiters (`::`, `---`), quotes, escapes, and newlines across 10 chunk sizes ($B \in [1, 1024]$ bytes).
  - Proved that offline and streaming parsers yield 100% identical schemas and cell values under randomized fuzzing.
- **Edge Case Test Suite Updates (`tests/streaming_edge_cases_test.nox`)**:
  - Added tests for `delimiter=""` rejection in constructor parameter validation.
  - Added `test_empty_file_explicit_schema_preservation()` verifying empty file explicit schema retention. All 31 test suites passing.

## [0.7.3] - 2026-11-01

### Fixed & Improved
- **Exact Multi-Character Delimiter Byte Accounting (`streaming.nox`)**:
  - Fixed byte counting in `feed_chunk` when multi-character delimiters (`||`, `::`, `||||`) are matched, ensuring all trailing bytes of the delimiter (`delim_bytes - ch_bytes`) are counted toward `cur_record_bytes`.
  - Added strict overflow verification across all multi-character branches (including escaped quotes and unconsumed buffer flushes), preventing unbounded records from evading `max_record_bytes` on wide-delimiter files.
- **Realistic Memory Upper Bound Documentation**:
  - Replaced overly generalized $O(\text{chunk\_rows})$ memory claim with precise formulation: $O(B + R \times S + L)$ where $B$ is read buffer size (`chunk_bytes`), $R$ is rows per chunk (`chunk_rows`), $S$ is average row size, and $L \le \text{max\_record\_bytes}$ is the single-record ceiling.
  - Documented Atlas's early-pause parser mechanism in `docs/capabilities.md` and `docs/api.md`.
- **Exhaustive EOF & State Machine Sınır Tests (`tests/streaming_edge_cases_test.nox`)**:
  - Added 6 specialized EOF boundary tests: single delimiter character at EOF (preserved as field text), trailing full delimiter at EOF (produces trailing empty cell), file ending immediately after closing quote, file ending with unclosed quote (raises `CsvImportError`), file ending with `\r` (single row end, zero phantom rows), and file ending with `\r\n`.
  - Added multi-character delimiter byte limit test verifying 4-byte delimiter `||||` overflow behavior.
- **Property-Based Differential Testing & Full Schema Equality (`tests/streaming_differential_test.nox`)**:
  - Upgraded `verify_tables_identical` to assert 100% schema equality: column count, column names, column data types (`data_type`), column nullable flags (`nullable`), and column order, in addition to cell equality.
  - Added `test_property_based_synthetic_generator` validating $\text{ParseOffline}(x) == \text{ParseStreaming}(x, B)$ across 50 procedurally generated records and 10 chunk sizes ($B \in [1, 1024]$ bytes).
- **Documented Streaming Schema Inference Policy**:
  - Clarified first-chunk schema inference behavior vs explicit schema declarations in `docs/capabilities.md` and `docs/api.md`.

## [0.7.2] - 2026-11-01

### Added
- **Multi-Character Delimiter Split Safety (`streaming.nox`)**:
  - Implemented lookahead prefix-matching and `unconsumed_buffer` carry-over for multi-character delimiters (`||`, `::`, `---`).
  - Delimiters split across chunk boundaries (even down to single-byte reads `chunk_bytes = 1`) are preserved without corrupting field values or falsely merging columns.
- **True UTF-8 Multi-Byte Measurement for `max_record_bytes`**:
  - Replaced code point counting (`len(s)`) with `nox.strings.byte_len(ch)` to accurately measure exact memory consumption for multi-byte UTF-8 text (e.g. Turkish characters `ğ, ü, ş, ö, ç, ı` and multi-byte emojis).
  - Guarantees strict adherence to byte limits without silent buffer bloat on non-ASCII data.
- **Bounded Row Buffering for Large `chunk_bytes`**:
  - Modified `StreamingCsvReader.feed_chunk` to immediately pause processing as soon as `target_rows` are accumulated, storing remaining bytes in `unconsumed_buffer`.
  - Memory consumption is strictly bounded by $O(\text{chunk\_rows})$ even when enormous read chunk sizes (e.g. 100 MB) are specified.
- **Consistent Empty Statistics Contract (`streaming.nox`)**:
  - Updated `stream_mean` and `stream_variance` to raise `AggregationError` when no non-missing observations exist (or $N < 2$ for sample variance), achieving 100% contract parity with `stats.nox` and `Table.mean()`.
- **Differential & Property-Based Test Suite (`tests/streaming_differential_test.nox`)**:
  - Added differential testing comparing `read_delimited_options()` (in-memory offline) against `StreamingCsvReader()` across 10 varied chunk sizes (`1, 2, 3, 5, 7, 11, 23, 64, 256, 1024` bytes).
  - Verified 100% identical row, column, and cell equality across multi-line quoted fields, multi-char delimiters, and multi-byte UTF-8 content. Total test suites: 31 (100% passing).

## [0.7.1] - 2026-11-01

### Added
- **Persistent Streaming CSV Parser State Machine (`streaming.nox`)**:
  - Implemented an incremental RFC 4180 state machine (`in_quotes`, `after_quote`, `field_start`, `pending_cr`, `pending_quote`, `cur_field`, `cur_row`, `pending_rows`) that persists across chunk reads.
  - Eliminated quadratic $O(L^2/B)$ buffer rescans on incomplete records; each character is processed exactly once in guaranteed $O(N)$ linear time.
  - Full consistency between streaming and offline CSV quoting semantics: quotes mid-field in unquoted fields are properly detected and validated in strict mode.
- **Maximum Record Size Bound (`max_record_bytes`)**:
  - Added configurable `max_record_bytes: int = 10485760` (10 MB default) to `CsvOptions`, `csv_options()`, and `StreamingCsvReader`.
  - Enforces strict upper bound on memory consumption during streaming; raises actionable `CsvImportError` if an unclosed quote or malformed record exceeds the limit.
  - Explicit non-positive parameter validation: raises `AtlasError` if `max_record_bytes <= 0`.
- **Buffer & Reader Management**:
  - Avoids redundant reads from the underlying filesystem reader when `pending_rows` already contains enough records to satisfy `target_rows`.
  - Parameter validation: raises `AtlasError` if `chunk_rows <= 0` or `chunk_bytes <= 0`.
  - Immediate EOF probe: cleanly closes reader without requiring ghost empty chunk iterations.
- **Guaranteed Resource Cleanup (`try...finally`)**:
  - Wrapped iteration loops in `stream_count`, `stream_sum`, `stream_mean`, `stream_variance`, and `stream_std` with `try...finally`, guaranteeing that `reader.close()` is executed and file handles are released even if exceptions occur during chunk processing.
- **Numerically Stable Online Variance & Standard Deviation (`streaming.nox`)**:
  - Upgraded `stream_mean` with Welford / Chan chunked online aggregation to prevent catastrophic floating-point cancellation.
  - Added `stream_variance(path, col_name, options, is_sample=True)` for single-pass online variance calculation on unbounded files.
  - Added `stream_std(path, col_name, options, is_sample=True)` using pure `nox.mathx.sqrt`.
- **Edge-Case Test Suite (`tests/streaming_edge_cases_test.nox`)**:
  - Added 10 comprehensive edge-case scenarios: quote splits across byte chunks, escaped quote `""` splits across chunks, CRLF splits across chunks, header-only CSVs, 1-data-row CSVs, empty CSVs (0 bytes), `max_record_bytes` overflow, parameter validation, online variance/std accuracy, and explicit schema streaming. Total test suites: 30 (100% passing).

## [0.7.0] - 2026-11-01

### Added
- **Low-Memory Streaming CSV Reader (`streaming.nox`)**:
  - Implemented `StreamingCsvReader` leveraging `nox.fs.open_read(path)` and chunked buffer parsing (`f.read_chunk(n)`).
  - Processes multi-gigabyte CSV files in bounded chunks (`chunk_rows: int = 1000`) without loading the full file into memory.
  - Line-by-line streaming parser correctly preserves quoted fields and multi-line values across byte chunk boundaries.
  - Seamless schema determination: automatically infers schema from the first chunk or accepts an explicit schema.
- **Streaming Aggregations (`streaming.nox`)**:
  - Added `stream_count(path, options)` for $O(1)$ memory row counting.
  - Added `stream_sum(path, col_name, options)` for running numerical summation across unbounded files.
  - Added `stream_mean(path, col_name, options)` for online running mean computation across chunks.
- **Portable IEEE-754 Functions (`values.nox`)**:
  - Added portable constructor and detection helpers: `float_nan()`, `float_inf()`, `float_neg_inf()`, `cell_nan()`, `cell_inf()`, `cell_neg_inf()`, `is_nan()`, `is_inf()`.
  - Replaced literal zero-division across tests and codebase to prevent compiler warnings and guarantee cross-backend portability (LLVM, QBE, WASM).

### Fixed & Improved
- **Universal Cross-Type NaN Sorting (`values.nox`)**:
  - Updated `Cell.compare()` to evaluate `self_nan` and `other_nan` immediately following null checks, guaranteeing that `NaN` sorts last across all types (String, Boolean, Integer, Float, and custom Cell kinds).
- **Collision-Resistant Custom Cell Encoding (`key_encoding.nox`)**:
  - Replaced hardcoded `"X"` hash key for custom cell kinds with payload-aware encoding (`"U" + kind + ":" + i + ":" + len(s) + ":" + s`), maintaining $O(1)$ dictionary lookup performance.
- **SQL Adapter Contract Testing**:
  - Renamed and organized `tests/sql_adapter_contract_test.nox` verifying SQL generation and Feather DB bridges.
- **Test Suite Expansion**:
  - Added `tests/streaming_test.nox`. Total test suites: 29 (100% passing).

## [0.6.2] - 2026-11-01

### Fixed & Improved
- **Exact Mathematical Boundaries for Mixed Integer / Float Arithmetic (`values.nox`)**:
  - Replaced arbitrary float threshold with exact IEEE-754 signed 64-bit integer powers of 2: $2^{63}$ (`9223372036854775808.0`) and $-2^{63}$ (`-9223372036854775808.0`).
  - Guaranteed exact equality for all representable 64-bit float integers, including near INT64_MAX multiples of 1024 ($9223372036854774784$) and INT64_MIN ($-9223372036854775808$).
  - Correctly differentiated INT64_MAX ($9223372036854775807$) from rounded $2^{63}.0$ float ($i < f$).
- **Pure Integer Ordering Logic for Fractional Floats (`values.nox`)**:
  - Eliminated `float(i)` conversion in `_int_float_compare` for fractional float comparisons; comparisons now operate via truncated 64-bit integer bounds (`i <= f_trunc`), ensuring large integers (e.g. $2^{53}+1$) maintain exact ordering against floats.
- **IEEE-754 NaN & Infinity Contracts (`values.nox`)**:
  - Defined explicit NaN semantics: `not (f == f)` detection, NaN-NaN table equality in `Cell.equals()`, and deterministic sorting (`NaN sorts last`) in `Cell.compare()`.
  - Defined explicit +Infinity and -Infinity behavior: $+Inf > i$ and $-Inf < i$ for all finite 64-bit integers.
- **Shared Canonical Hash Encoding Module (`key_encoding.nox`)**:
  - Created `key_encoding.nox` providing `cell_hash_key` and `composite_hash_key`.
  - Replaced duplicate hashing code in `join.nox` and `groupby.nox`, ensuring 100% hash consistency across all operations.
- **Options-Pattern CSV Configuration (`delimited.nox`)**:
  - Introduced `CsvOptions` class and `csv_options(...)` factory with fields `delimiter`, `has_header`, `blank_is_missing`, `strict`, `safe_spreadsheet`.
  - Added `read_delimited_options(text, options)` and `to_delimited_options(table, options)` while maintaining full backward compatibility.
- **Custom / Unknown Cell Kind Equality (`values.nox`)**:
  - Fixed `Cell.equals()` for non-standard Cell kinds to evaluate field identity instead of returning False.
- **Test Suite Expansion**:
  - Added `tests/hash_consistency_test.nox`, `tests/sql_integration_test.nox`, and `tests/csv_options_test.nox`. Total test suites: 28 (100% passing).

## [0.6.1] - 2026-11-01

### Fixed & Improved
- **Hash GroupBy Collision Bucket Management (`groupby.nox`)**:
  - Transitioned `group_map` from single index mapping to collision bucket indexing (`dict[str, list[int]]`).
  - Groups sharing the same hash signature are preserved in candidate lists and differentiated via exact `equals()` checks; new groups update the bucket, guaranteeing identical rows never split across multiple groups.
- **Mixed 64-bit Integer / Float Numeric Precision (`values.nox`)**:
  - Implemented exact mixed numeric equality and ordering checks in `Cell.equals()` and `Cell.compare()`.
  - Non-whole floats and numbers above $2^{53}$ are compared without false equality or IEEE-754 precision degradation.
- **Length-Prefixed Hash Key Serialization (`join.nox`, `groupby.nox`)**:
  - Length-prefixed encoding (`"S" + len + ":" + s` and `[len]part`) prevents cross-column hash signature collisions when string values contain separator tokens.
- **SQL Dialect Validation & Primary Key Verification (`sql_adapter.nox`)**:
  - `quote_identifier`, `type_to_sql_type`, `table_to_create_table_sql`, and `table_to_insert_sql` validate dialects and raise `SchemaError` on unsupported inputs.
  - `table_to_create_table_sql` validates `primary_key_col` existence in table schema and raises `ColumnNotFoundError` on missing columns.
- **Strict RFC 4180 CSV Mode (`delimited.nox`, `io.nox`)**:
  - Added `strict: bool = False` mode to `parse_delimited`, `read_delimited`, `read_tsv`, and `read_delimited_file`.
  - In strict mode, unescaped quotes in unquoted fields or trailing characters after closing quotes raise `CsvImportError`.
- **CI Test Reliability**:
  - Decoupled wall-clock assertions (`assert duration < X`) from unit tests (`tests/hash_join_test.nox`, `tests/hash_groupby_test.nox`) into dedicated benchmark suites to prevent flaky CI failures under variable server loads.
- **Test Suite Expansion**:
  - Added `tests/groupby_collision_test.nox`, `tests/strict_csv_test.nox`, and `tests/sql_validation_test.nox`. Total test suites: 25 (100% passing).

## [0.6.0] - 2026-11-01

### Added
- **O(N + M) Hash Join Engine (`join.nox`)**:
  - Replaced nested-loop join with high-performance Hash Join index build and probe phases.
  - Type-aware normalized hash key generator preserving integer-float numeric equivalence and null key isolation.
- **O(N) Hash GroupBy Engine (`groupby.nox`)**:
  - Replaced $O(G)$ linear group scans with $O(1)$ dictionary hash table lookup.
  - Successfully groups 10,000 unique groups in 3 ms.
- **SQL Identifier Quoting & PostgreSQL Dialect (`sql_adapter.nox`)**:
  - Added `quote_identifier(name, dialect)` preventing SQL Identifier Injection across table and column names.
  - Added PostgreSQL `$1, $2, ...` positional placeholder generation to `table_to_insert_sql`.
- **64-bit Integer Precision & Data Integrity (`values.nox`)**:
  - Fixed `as_float()` to compute `float(self.i)` dynamically instead of duplicating float storage.
  - Direct 64-bit integer equality and comparisons in `equals()` and `compare()` preventing IEEE-754 double precision loss above $2^{53}$.
- **Strict Validation & Explicit Type Rules (`validation.nox`)**:
  - `rule_range`, `rule_min`, `rule_max` now strictly validate numeric types and flag non-numeric strings as `ValidationError`.
  - Added `rule_type(col_name, expected_type)` for explicit column data type enforcement.
- **CSV / Delimited Engine Hardening (`delimited.nox`)**:
  - Constrained quoted field entry strictly to field boundaries (`len(cur_field) == 0`).
  - Added substring multi-character delimiter detection in `dump_delimited` ensuring round-trip data safety for custom delimiters like `||`.
- **Benchmarks & Tests**:
  - Added `benchmarks/benchmark_hash.nox` (high cardinality and hash join verification).
  - Added `tests/hash_join_test.nox`, `tests/hash_groupby_test.nox`, `tests/values_precision_test.nox` bringing total test suites to 22.

## [0.5.0] - 2026-11-01

### Added
- **API Consolidation & Large-Scale Validation**:
  - Full API reference consolidated and verified in `docs/api.md` covering all 16 modules.
  - Large-scale 100,000 record benchmark suite (`benchmarks/benchmark_large.nox`): 100k rows ingested in 11 ms, filtered in 7 ms, mean computed in 4 ms, and 5-category groupby in 18 ms.
  - Enhanced CLI interactive demo in `main.nox` with pretty grid formatting and comprehensive summary steps.
  - 19 automated test suites passing with 100% success rate under `noxc test`.
  - Zero mandatory C/C++ or foreign framework runtime dependencies.

## [0.4.0] - 2026-11-01

### Added
- **Relational SQL & Feather Database Adapter (`sql_adapter.nox`)**:
  - `table_to_create_table_sql(table, table_name, dialect, primary_key_col)` generating clean DDL for SQLite and PostgreSQL.
  - `table_to_insert_sql(table, table_name)` generating injection-safe parameterized INSERT queries with `?` markers.
  - `table_from_records(col_names, col_types, rows)` building tables directly from database result rowsets.
  - `cell_from_db_value(kind, i, f, s, b, is_null)` providing Feather and generic DB value conversion.
- **Noxen-Compatible Tabular Validation Engine (`validation.nox`)**:
  - `TableValidator` configurable with column-specific rules.
  - Rules: `rule_non_empty`, `rule_range`, `rule_min`, `rule_max`, `rule_length`, `rule_allowed_values`, and `rule_email`.
  - Detailed `ValidationReport` with row/column error indexing and formatted summaries.
  - Automatic row partitioning: `validator.filter_valid(table)` and `validator.filter_invalid(table)`.
- **Tests**: `tests/sql_adapter_test.nox` and `tests/validation_test.nox` bringing test suite to 19 suites passing.
- **Documentation & Examples**: `docs/integrations.md` and `examples/sql_and_validation.nox`.

## [0.3.0] - 2026-11-01

### Added
- **Custom Delimiters Engine**: Generalized RFC 4180 parsing and serializing state machine supporting arbitrary delimiters (`,`, `;`, `\t`, `|`, etc.) in `delimited.nox`.
- **TSV Support**: Native tab-separated values reading and writing via `read_tsv`, `to_tsv`, `read_tsv_file`, and `write_tsv_file`.
- **Custom Delimited File Operations**: `read_delimited`, `to_delimited`, `read_delimited_file`, and `write_delimited_file`.
- **Quantiles & Percentiles**: `stat_quantile` and `table.quantile(col_name, q)` with continuous linear interpolation (NumPy / R Type-7 compatible).
- **Interquartile Range (IQR)**: `stat_iqr` and `table.iqr(col_name)`.
- **Outlier Detection & Filtering**: `table.filter_outliers_iqr(col_name, multiplier=1.5, keep_missing=True)` using Tukey's fences.
- **Pretty Grid Formatter**: Terminal ASCII grid formatter `table.to_grid_string()` and `table.print_grid()` with column auto-width calculation and cell truncation.
- **Tests**: `tests/tsv_test.nox`, `tests/quantile_test.nox`, and `tests/grid_test.nox` bringing the test suite to 17 suites passing.
- **Documentation & Examples**: `docs/delimiters.md`, `docs/quantiles.md`, and `examples/delimited_and_quantiles.nox`.

## [0.2.0] - 2026-11-01

### Added
- **Relational Joins**: `join_inner` and `join_inner_keys` for inner equi-joins with column collision disambiguation (`_left`, `_right`).
- **Left Outer Joins**: `join_left` and `join_left_keys` preserving all left rows and padding unmatched right fields with `Cell(TYPE_NULL)`.
- **Null Key Isolation**: Missing keys do not join against other missing keys.
- **Vertical Concatenation (`concat_rows`)**: Multi-table row union with automatic column alignment across varying schemas and null-padding.
- **Horizontal Concatenation (`concat_cols`)**: Multi-table column concatenation with strict row count invariant checks and automatic collision resolution.
- **Tests**: `tests/join_test.nox` and `tests/concat_test.nox` bringing the test suite to 14 suites passing.
- **Documentation & Examples**: `docs/joins.md`, `docs/concatenation.md`, and `examples/table_joins.nox`.

## [0.1.0] - 2026-11-01

### Added
- **Core Data Structures**: `Table`, `Schema`, `ColumnDef`, and `Cell` tagged record.
- **CSV Support**: RFC 4180 compliant CSV parser and serializer via `nox.csv` with automatic type inference (`TYPE_INT`, `TYPE_FLOAT`, `TYPE_BOOL`, `TYPE_STR`).
- **Table Operations**: `select`, `drop`, `rename`, `head`, `tail`, `slice`, and `clone`.
- **Filtering**: Type-safe AST-based predicate expressions (`col_eq`, `col_gt`, `col_lt`, `col_contains`, `col_starts_with`, `col_in`, `expr_and`, `expr_or`, `expr_not`).
- **Sorting**: Multi-column stable merge sort ($O(N \log N)$) with per-column ascending/descending flags and null positioning.
- **Statistics**: Numerically stable estimators implementing Welford's algorithm for sample/population variance and standard deviation, arithmetic mean, and odd/even median.
- **Grouping**: Multi-key `group_by` supporting count, sum, mean, median, stddev, min, and max aggregations.
- **Missing Data Handling**: Explicit `Cell(TYPE_NULL)`, `count_missing`, `fill_missing`, and `drop_missing` (with "any" and "all" policies).
- **JSON Support**: Bidirectional conversion between tables and JSON arrays of objects via `nox.json` and `JsonWriter`. Direct `csv_to_json` and `json_to_csv` helpers.
- **Filesystem I/O**: `read_csv_file`, `write_csv_file`, `read_json_file`, and `write_json_file` with overwrite safety.
- **Security**: Formula injection mitigation mode (`safe_spreadsheet=True`) and overwrite prevention.
- **Test Suite**: 12 comprehensive test suites passing under `noxc test`.
- **Documentation**: Full architecture, capabilities, data model, performance, and security documentation.
