# ADR-007: Module Layout, Export Visibility & Cross-Target Separation

- **Status:** Accepted for Expansion II Design
- **Date:** 2026-11-19
- **Phase:** E2.0
- **Related Probes / Evidence:** `tests/expansion_ii/probes/p_types.nox`, `tests/expansion_ii/probes/p_atlas_wasm.nox`, `tests/archive_test.nox` WASM probe, `project/public-api-inventory-v1.2.md`
- **Approval Gate (if any):** Respects **G4**, **G6**, and **A1**.

## Context
Three compiler constraints in `noxc 2.2.38` directly dictate Expansion II package/module structure:
1. **Flat Relative Package Layout:** Atlas v1.2.0 keeps modules flat in the package root (`values.nox`, `schema.nox`, ..., `atlas.nox`) with explicit `__all__: list[str]` across 18 core modules. Notice in `p_atlas_wasm.nox` that nested files (e.g. `tests/...`) cannot use unqualified sibling imports to repo root unless compiled via package/root context, and `noxc 2.2.38` `__all__` rejects re-exports and constants/type aliases.
2. **WASM & Freestanding Linker Scope (`E2.0.4` Discovery!):**
   - `tests/table_test.nox` (imports `values`, `schema`, `table`, `stats`) **compiled & passed** on `--target wasm32-wasi`!
   - Conversely, `examples/quickstart.nox` (`import atlas`) and `tests/archive_test.nox` **failed** `--target wasm32-wasi` because `archive.nox` imports `nox.zstd` (`this target has no embedded C libraries (needed by ... nox.zstd.compress)`), and `noxc check --profile freestanding atlas.nox` failed because `atlas.nox` imports `parallel_exec.nox` (`nox.thread`).
3. **Symbol Collision Audit (`grep -En`):**
   - `Expr` already exists in `expr.nox` (v1.x row predicates).
   - `DataFrame`, `Series`, `FrameSchema`, `ColExpr`, `col`, `lit`, `LazyFrame`, `SQLContext`, `scan_*` have **zero collisions**.

## Decision
1. **Keep Flat Package Layout + Explicit Prefixed Modules (`df_*.nox` / clean new names):**
   Place Expansion II modules in the package root with `__all__: list[str]` on every implementation module:
   - `df_types.nox` (`DataType`, `NullBitmap`, physical buffers)
   - `df_series.nox` (`Series`, `SeriesBuilder_*`, `FrameSchema`)
   - `df_frame.nox` (`DataFrame`, `Table <-> DataFrame` deep snapshot converters)
   - `df_expr.nox` (`ColExpr`, `col`, `lit`, `when`, vectorized kernel evaluation)
   - `df_ops.nox` (`GroupBy`, joins, pivot/unpivot/melt, window kernels)
   - `df_lazy.nox` (`LogicalPlan`, `LazyFrame`, optimizer passes)
   - `df_exec.nox` (`ExecutionOptions`, batch/morsel scheduler, `SpillManager`)
   - `df_io.nox`, `df_ipc.nox`, `df_parquet.nox`, `df_sql.nox`, `df_index.nox`
2. **Freestanding/WASM Portable Columnar Core Entry:**
   - Do **NOT** import `archive` (`nox.zstd`), `atlas_fast` (`noxclibs`), or mandatory runtime `nox.thread` into core `df_types`, `df_series`, `df_frame`, `df_expr`, `df_ops`, `df_lazy`!
   - Keep `atlas.nox` 100% additive (exporting `DataFrame`, `Series`, `ColExpr`, `col`, `lit`, `LazyFrame`, etc. alongside frozen v1.x `Table` & `Expr`), AND expose a pure-portable `atlas_core.nox` (no `nox.thread` / `nox.fs` / `nox.zstd` / `noxclibs`) so `wasm32-wasi`, `wasm32-freestanding`, and `--profile freestanding` consumers can import core columnar `DataFrame`/`Series`/`LazyFrame` seamlessly!
3. **No Legacy Name Collision:** Vectorized expressions use `ColExpr` (with `col("name")`, `lit(v)`); legacy `Expr` remains frozen in `expr.nox` & `atlas.nox`.

## Alternatives Considered
1. **Nested subdirectories without verification:** Risky with `noxc 2.2.38` import resolution rules observed in `p_atlas_wasm.nox`.
2. **Importing all I/O & threads into `df_frame.nox`:** Rejected because it would repeat the `quickstart.nox` WASM blocker discovered in `E2.0.4`.

## Consequences
### Positive
- Clean separation unlocks `wasm32-wasi` & `--profile freestanding` for pure columnar workloads while keeping full `import atlas` convenience on hosted targets.
### Negative / Constraints
- Top-level `atlas/` directory has ~32 `.nox` files at full maturity; strict `__all__` and `df_*` naming discipline prevents symbol soup.

## Verification Plan
- `E2.1` CI gate compiles `df_series` + `df_frame` under `--backend llvm`, `--backend qbe`, `--target wasm32-wasi`, AND `--profile freestanding`!
