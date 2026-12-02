# ADR-003: Ownership, Immutability & Alias Isolation (`D1.2` Safe Design)

- **Status:** Accepted for Expansion II Design
- **Date:** 2026-11-19
- **Phase:** E2.0
- **Related Probes / Evidence:** `tests/expansion_ii/probes/p_storage.nox`, `tests/expansion_ii/probes/p_conc_strict_neg.nox`
- **Approval Gate (if any):** None

## Context
Two empirical findings in `noxc 2.2.38` govern Expansion II memory ownership:
1. **`D1.2` Class Field List Reallocation Trap (`p_storage.nox`):** Extracting `xs = obj.field` and calling `xs.append(...)` without writing back `obj.field = xs` caused `len(obj.xs)` to remain `2` while `len(alias)` grew to `66` (stale list header pointer on reallocation).
2. **`--strict-spawn-shared` Concurrency Lint (`p_conc_strict_neg.nox`):** Mutating a list/class after spawning a task sharing it triggers `SpawnSharedMutation` compile error. Meanwhile `Table.rows` in v1.2.0 is publicly exposed and mutable.

## Decision
1. **Public Immutability on `DataFrame` & `Series`:** All `DataFrame`/`Series` public operations (`select`, `with_columns`, `filter`, `sort`, `slice`, `head`, `tail`, `rename`, `cast`) return new immutable descriptors. Internal backing arrays (`_data`, `_bitmap`) are private by convention and never mutated after `Builder.finish()`.
2. **Builder Separation (`ColumnBuilder` -> frozen `Series`):** Mutable construction happens strictly inside builder instances (`Int64ColumnBuilder`, etc.), which encapsulate `self.field = tmp` copy-back on every internal resize and shrink-slice (`data[0:len]`) on `.finish()`.
3. **Zero Structural Aliasing Across Mutable `Table`:** `DataFrame` never holds references to `Table.rows` or caller-owned mutable `list[T]` buffers without cloning on ingestion (`Series.from_list(...)` copies slice `[0:n]`), guaranteeing caller mutations after `Series(...)` creation cannot corrupt immutable columns or trigger `--strict-spawn-shared` data races.
4. **Structural Column Sharing Across `DataFrame` Projections:** Since finalized `Series` backing buffers are immutable after `.finish()`, `DataFrame.select(...)`, `drop(...)`, `rename(...)`, and `with_column(...)` safely reuse unchanged `Series` references without cloning unaffected columns!

## Alternatives Considered
1. **Zero-copy wrapping of caller `list[T]`:** Rejected because caller `.append()` or mutation would violate column immutability and `--strict-spawn-shared`.
2. **Deep-copying every column on `DataFrame.select` / `with_column`:** Rejected because $O(N \times C)$ copies destroy schema projection latency.

## Consequences
### Positive
- Eliminates `D1.2` stale-field bugs in user code and turns schema projections (`select`, `rename`, `with_columns`) into $O(C)$ metadata updates.
- Naturally satisfies `--strict-spawn-shared` thread safety for immutable `Series`.

## Verification Plan
- Alias isolation tests (mutating source `list[T]` after `Series(...)` construction must leave `Series` unchanged) in `E2.1`.
