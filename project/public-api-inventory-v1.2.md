# Atlas v1.2.0 Public API Inventory, Legacy Semantics & Collision Audit (`E2.0.3`)

- **Baseline Tag / SHA:** `v1.2.0` (`bf5336f5ad2d0c3c43b90f930dec2c5c8a2db1be`)
- **Compiler Baseline:** `noxc 2.2.38`

## 1. Module Visibility & Export Boundaries
- **Open Facade (`atlas.nox`):** No `__all__` (due to `noxc 2.2.38` rule: module `__all__` rejects re-exports and constants/type aliases). Exposes `Table`, `Schema`, `ColumnDef`, `Expr`, `Cell`, `CellKind`, `ExprOp`, `TYPE_*`, `OP_*`, `TableRow`, variadic helpers (`select_cols`, `drop_cols`, `concat_all`), `col_*` stat shortcuts, `filter_outliers`, `GroupBy`, `WindowContext`, `join_*`, `reshape`, `concat_*`, `csv`/`json`/`delimited`/`io`/`temporal`/`archive`/`sql_adapter`/`parallel_exec`.
- **Open Turbo Adapter (`atlas_fast.nox`):** Opt-in desktop `noxclibs` adapter (`yyjson`, `xxhash`, `pcre2`, `lz4`, `zstd`, `brotli`); zero `noxclibs` imports in core `atlas.nox`.
- **Encapsulated Core Modules (18 modules with explicit `__all__: list[str]`):**
  `errors`, `schema`, `sort`, `stats`, `csv_adapter`, `json_adapter`, `delimited`, `io`, `temporal`, `archive`, `parallel_exec`, `join`, `window`, `reshape`, `concat`, `sql_adapter`, `key_encoding`, `table`.
- **Open Internal/Sub-facade Modules (rely on explicit imports / expose constants & enums):**
  `values` (`TYPE_*`, `CellKind`, `Cell`, checked arithmetic, parsers), `expr` (`OP_*`, `ExprOp`, `Expr`, `col_*` predicates), `groupby` (`AggregateDef`, `GroupedTable`, `agg_*`, `group_by`), `streaming` (`StreamingCsvReader`, `StreamingGroupedTable`), `validation` (`ColumnRule`, `TableValidator`, `rule_*`).

## 2. Mutable Public Fields (Freeze Warning for `ADR-003`)
- `Table.schema: Schema` and **`Table.rows: list[list[Cell]]`** are publicly readable/mutable on `table.Table`.
- `Schema.columns: list[ColumnDef]` and `Schema.col_index_map: dict[str, int]` are direct fields on `schema.Schema`.
- `GroupedTable` / `StreamingCsvReader` hold mutable internal accumulators.
- **Contract Decision Preview:** Expansion II `DataFrame`/`Series` MUST NOT share mutable row/column buffers with `Table.rows`. `Table.to_frame()` and `DataFrame.to_table()` must perform deep snapshot conversions.

## 3. Legacy Semantics Freeze Table & Test Mapping

| Domain | Exact v1.2.0 Semantics | Verifying Test Suite(s) |
| :--- | :--- | :--- |
| Missing vs NaN vs 0/`""`/False | `Cell(TYPE_NULL)` is distinct from `0`, `False`, `""`, and float `NaN`; `Cell.is_missing()` only true for `TYPE_NULL` | `tests/values_test.nox`, `tests/missing_test.nox` |
| Checked `Int64` Arithmetic | `checked_add/sub/mul/div_int64` raise `AggregationError` / `TypeConversionError` on overflow or div-by-zero | `tests/values_test.nox`, `tests/stats_test.nox` |
| Statistics (`variance`/`std`/`quantile`/`sum`) | `is_sample=True` (`n-1` Bessel correction) default; Neumaier compensated float sum; Welford variance; R/NumPy Type-7 linear interpolation quantile | `tests/stats_test.nox`, `tests/quantiles_test.nox`, `tests/reference_comparison_test.nox` |
| Decimal & Canonical Key Eq | `TYPE_DECIMAL` via `nox.decimal.Decimal`; `key_encoding` normalizes `Decimal("10.00") == Int(10) == Float(10.0)` with `D:<trimmed>`/`I:`/`S:` prefixes | `tests/decimal_test.nox`, `tests/join_test.nox` |
| DateTime & Timezone | `TYPE_DATETIME` stores UTC epoch ms; strict ISO-8601 + Hinnant calendar; `"UTC"` universal; IANA tz gated on `nox.timezone.is_supported()` | `tests/datetime_timezone_test.nox` |
| Sort & Stability | Merge-sort preserves relative input order on ties; `nulls_first=False` default; numeric order for numeric cells; `NaN` deterministic handling | `tests/sort_test.nox`, `tests/edge_cases_test.nox` |
| Joins & Keys | `NULL != NULL` in join keys (`_key_has_null`); supports inner, left, full outer, cross, single/multi-key | `tests/join_test.nox`, `tests/join_full_cross_test.nox` |
| GroupBy | Deterministic first-occurrence group order; `count_rows` vs `count_non_missing`; optional `parallel=True` packet split | `tests/groupby_test.nox`, `tests/parallel_test.nox` |
| Window (`WindowContext`) | Deterministic row order within partitions; `match/case` null policy (`exclude`/`include`); `row_number`, `rank`, `dense_rank`, `lag`, `lead`, `cumulative_sum`, `moving_average` | `tests/window_test.nox`, `tests/nox_2_2_features_test.nox` |
| CSV / JSON / Safe Paths | `safe_spreadsheet=True` guards formula prefixes; JSON numbers parse to `pos_int` (64-bit) or `pos_number` (float); `*_safe` enforces `resolve_safe_path` | `tests/csv_test.nox`, `tests/json_test.nox`, `tests/security_limits_test.nox` |
| Strict Spawn Concurrency | `--strict-spawn-shared` passes across `atlas.nox`, `atlas_fast.nox`, `tests/parallel_test.nox`; LLVM parallel workers use isolated deep clones | `tests/parallel_test.nox` |

## 4. Document vs Reality Mismatch Audit
1. [`docs/data-model.md`](../docs/data-model.md) (Nov 1): Lists only `TYPE_NULL..TYPE_BOOL` (0..4); omits `TYPE_DECIMAL (5)`, `TYPE_DATETIME (6)`, `CellKind` enum, and `TableRow` type alias present in `v1.2.0`.
2. [`docs/roadmap.md`](../docs/roadmap.md) (Nov 15): Headline still reads `Version 1.0.0 (Current Production Release)` instead of `v1.2.0`.
3. [`docs/architecture.md`](../docs/architecture.md) (Nov 1): Omits `atlas_fast.nox`, `temporal.nox`, `archive.nox`, `parallel_exec.nox`, `key_encoding.nox`, `concat.nox`, `reshape.nox`, `window.nox`, `validation.nox`, `streaming.nox`.
4. [`docs/json.md`](../docs/json.md) (Nov 1): Still describes old object-materializing flow and lacks documentation of `v1.1.0` `nox.json.pos_*` zero-alloc tape parsing, `table_to_json_rows` / `table_from_json_rows`, and `atlas_fast` `yyjson`/JSON5.
5. [`docs/joins.md`](../docs/joins.md), [`docs/filtering.md`](../docs/filtering.md), [`docs/grouping.md`](../docs/grouping.md), [`docs/security.md`](../docs/security.md) (Nov 1): Predate `join_full`/`join_cross`, `OP_CONTAINS`/`OP_BETWEEN`/`OP_IS_NULL` additions, parallel filter/agg/window, and `.gz`/`.zip`/`.tar.gz`/`.zst` path-safety rules.
6. [`docs/compatibility.md`](../docs/compatibility.md) (Nov 19): Lists Ubuntu, macOS, Windows in CI; **note:** only `noxc test` on macOS arm64 is verified on this local workstation, Windows CI explicitly skips `--backend qbe` (`if: runner.os != 'Windows'`), and `linux-aarch64`, `wasm32-wasi`, iOS, Android have no active CI jobs.
7. [`docs/migration-guide.md`](../docs/migration-guide.md) (Nov 1): Stops at `0.1.0`.

> Policy: Per G3 and `ATLAS_EXPANSION_AGENTS.md` §14.3, existing v1.2.0 behavior is authoritative and frozen; legacy docs remain labeled `v1.x` / updated safely in `X-DOC` rather than altering code semantics to match stale Nov-1 docs.

## 5. Name Collision Check (`grep -En` across `*.nox`)
- `Expr`: **EXISTS** in `expr.nox` & `atlas.nox` (legacy filter AST). Expansion II vectorized expression AST **MUST NOT** collide with `Expr` — use `ColExpr` (or `Expression`) + `col(...)` / `lit(...)`.
- `Series`, `DataFrame`, `Expression`, `LazyFrame`, `SQLContext`, `col(`, `scan_csv(`, `scan_json(`, `scan_ndjson(`, `scan_ipc(`, `scan_parquet(`: **0 collisions** (`grep -En` returned empty across all root `*.nox` files).
