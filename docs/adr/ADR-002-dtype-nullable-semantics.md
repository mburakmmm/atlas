# ADR-002: Dtype & Nullability Semantics (`Null != NaN`, Physical vs Logical Types)

- **Status:** Accepted for Expansion II Design
- **Date:** 2026-11-19
- **Phase:** E2.0
- **Related Probes / Evidence:** `tests/expansion_ii/probes/p_math.nox`, `tests/expansion_ii/probes/p_storage.nox`, `tests/expansion_ii/probe_columnar_feasibility.nox`
- **Approval Gate (if any):** None

## Context
Atlas v1.x enforces a strict semantic distinction between `Missing` (`TYPE_NULL`), numeric zero, `False`, `""`, and IEEE-754 `NaN` (`docs/missing-values.md`, `tests/missing_test.nox`). `P-MATH` verified IEEE-754 `NaN != NaN` and strict base-10 `nox.decimal.Decimal` in `noxc 2.2.38`, while `probe_columnar_feasibility.nox` verified packed `list[int]` 64-bit word validity bitmaps (`null_count` fast-path skipping bitmap checks when zero nulls).

## Decision
1. **Explicit Validity Bitmap (`NullBitmap`):** Every nullable `Series` stores an explicit validity bit per row (`1 = valid`, `0 = null`) using 64-bit word chunks (`list[int]`), alongside `null_count: int`. Zero-null columns skip per-element validity masks (`O(1)` branch once outside inner loop).
2. **`Null != NaN` Invariant:**
   - Validity bit = `0` exclusively represents `Null` across all dtypes (`Int64`, `Float64`, `Bool`, `Utf8`, `Decimal`, `DateTime`, etc.).
   - Float `NaN`, `+Inf`, `-Inf` have validity bit = `1` and follow explicit `nan_policy` options (`fill_nan`, `drop_nan`, `is_nan`, and Kleene vs explicit NaN propagation in stats).
3. **Physical vs Logical Type Separation:**
   - Phase `E2.1` physical primitives use native Nox `list[int]` (i64), `list[float]` (f64), packed bits/bytes (`list[bool]` or bit-packed words / `Buffer`), contiguous UTF-8 buffer + `offsets: list[int]` (`list[str]` benchmarked vs packed UTF-8 arena in `E2.1`), `list[Decimal]`, and i64 UTC epoch ms/us/ns for `DateTime`/`Duration`/`Date` (days i64).
   - Fixed sub-widths (`Int8..32`, `UInt8..64`, `Float32`) enforce checked range bounds at logical type boundaries until packed typed `Buffer` decoders are justified in `E2.1`/`E2.9`.
4. **Three-Valued Kleene Null Logic:** `ColExpr` boolean operators (`AND`, `OR`, `NOT`) follow Kleene 3-valued logic (`Null & False == False`, `Null | True == True`, comparisons with `Null -> Null`, except explicit `is_null()`/`is_not_null()`/`eq_missing()`).
5. **Decimal Representation Parity:** Maintain lossless `nox.decimal.Decimal` logical representation and canonical equality rules established in `key_encoding.nox`.

## Alternatives Considered
1. **Sentinel values (`INT64_MIN` or float `NaN` as null):** Rejected because it corrupts domain values (`NaN != Null` contract violation).

## Consequences
### Positive
- Zero per-cell null sentinel ambiguity; `null_count == 0` enables fast dense loops.
### Negative / Constraints
- Nullable boolean/comparison ops must mask output validity bitmaps cleanly.

## Verification Plan
- Exhaustive Kleene truth table unit + property tests and `NaN` vs `Null` differentiation suite in `E2.1`/`E2.2`.
