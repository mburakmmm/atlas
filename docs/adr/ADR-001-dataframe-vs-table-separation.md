# ADR-001: `DataFrame` vs `Table` Separation & Conversion Contract

- **Status:** Accepted for Expansion II Design
- **Date:** 2026-11-19
- **Phase:** E2.0
- **Related Probes / Evidence:** `project/public-api-inventory-v1.2.md`, `benchmarks/expansion_ii/results/baseline-v1.2.0.json`
- **Approval Gate (if any):** Respects **A1** (Zero breaking changes to v1.x `Table`/`Cell`/`Expr`).

## Context
Atlas v1.2.0 `Table` (`table.nox`) stores data row-wise in `rows: list[list[Cell]]`, where every scalar is boxed in a heap-allocated `Cell` object. Baseline measurements on Apple M4 (`noxc 2.2.38 --release`) show `numeric_100k` requires **47.5 MB Peak RSS** (`14.86x` logical amplification) and **20.871 ms** median runtime, whereas our unboxed columnar `Int64Column` prototype (`probe_columnar_feasibility.nox`) requires only **9 heap allocations** for 100k rows and sums in **0.021 ms**.
Simultaneously, `Table.rows`, `Table.schema`, `Schema.columns`, and legacy `Expr` are public contracts exercised by 48 passing test suites.

## Decision
1. **Separate Immutable Columnar Model (`DataFrame` / `Series` / `FrameSchema` / `LazyFrame`):** Introduce Expansion II types without altering `Table`, `Cell`, `Schema`, or `Expr`.
2. **Legacy `Expr` Name Preservation:** Keep legacy row filter AST named `Expr` (`expr.nox`) untouched; name the Expansion II vectorized Expression DSL `ColExpr` (with `col(...)`, `lit(...)`, `when(...)`) so zero name or method-overload ambiguity arises in `atlas`.
3. **Deep Snapshot Conversion (`Table <-> DataFrame`):**
   - `table.to_frame() -> DataFrame` (or `dataframe_from_table(t)`) deep-copies values out of `Table.rows` into typed columnar buffers (`list[int]`, `list[float]`, `list[str]`, etc. + validity bitmaps).
   - `df.to_table() -> Table` materializes fresh `Cell` objects per element into a new `Table`.
   - Zero buffer sharing/aliasing is permitted between mutable `Table.rows` and immutable `DataFrame` columns.

## Alternatives Considered
1. **Retrofit `Table` internally to be columnar lazily:** Rejected because `Table.rows: list[list[Cell]]` is a public mutable field (`A1` violation risk and sync hazards).
2. **Replace `Expr` in place:** Rejected because `Table.filter(Expr)` is validated across existing suites (`G3`).

## Consequences
### Positive
- 100% backward compatibility with all 48 v1.x test suites (`G3`).
- Clean separation allows unboxed columnar kernels without boxing/unboxing `Cell` in hot loops.
### Negative / Constraints
- `Table <-> DataFrame` conversions incur $O(R \times C)$ snapshot copy cost, explicitly documented.

## Verification Plan
- Differential parity tests in `E2.1` verifying `Table.to_frame().to_table()` round-trips `Null`, `Int`, `Float`, `Str`, `Bool`, `Decimal`, and `DateTime` without loss or aliasing.
