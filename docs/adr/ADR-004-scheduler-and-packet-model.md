# ADR-004: Parallel Scheduler Interface & Shared-Nothing Packet Model

- **Status:** Accepted for Expansion II Design
- **Date:** 2026-11-19
- **Phase:** E2.0
- **Related Probes / Evidence:** `tests/expansion_ii/probes/p_conc.nox`, `tests/expansion_ii/probes/p_conc_transfer_neg.nox`, `benchmarks/expansion_ii/results/baseline-v1.2.0.json`, `.nox-lang/lib/nox/stdlib/nox/thread.nox`
- **Approval Gate (if any):** None

## Context
Empirical probing of `noxc 2.2.38` concurrency + baseline benchmarks revealed four hard constraints:
1. **`nox.thread.start(entry, arg)` limits (`p_conc.nox`, `p_conc_transfer_neg.nox`):** Accepts strictly 2 arguments `(entry, arg)`; passing `list[int]` directly to `nox.thread.start` passes `noxc check` yet fails `noxc build --release` codegen (`unsupported construct`) in `2.2.38`! Conversely, primitives (`int`), `str`, and `ThreadChannel[T]` work identically on **LLVM**, **QBE**, and **`--strict-spawn-shared`**.
2. **Fiber Concurrency (`spawn`/`await`/`TaskGroup[T]`):** Works cleanly across LLVM and QBE (note: LLVM `--release` schedules fibers onto shared M:N work-stealing OS worker pool; QBE lacks atomics so it executes single-threaded cooperative M:1 with deterministic semantics).
3. **`--strict-spawn-shared` (`p_conc_strict_neg.nox`):** Rejects shared-mutable list/class writes after `spawn` unless disambiguated or awaited.
4. **Measured Packet Clone Cost (`baseline-v1.2.0.json`):** Running v1.2 `parallel_100k` (`Table.filter(parallel=True)` + `group_by.aggregate(parallel=True)`) on 100k row-boxed `Table` produced **103.85 ms** median and **96.1 MB Peak RSS (`30.04x` logical size)** vs **20.871 ms** & **47.5 MB RSS** on sequential `numeric_100k` — proving that cloning boxed `Cell` rows across threads destroys small-to-medium parallel speedups!

## Decision
1. **Dual-Layer Morsel Scheduler Interface (`ParallelScheduler`):**
   - Use **worker-thread / fiber-pool chunked execution** (`TaskGroup[T]` / `spawn` over disjoint immutable row-range `[start, end)` partitions on LLVM `--release`, or explicit `ThreadChannel`-orchestrated worker partitions when isolation across OS threads is needed without `list` transfer).
   - **QBE Backend Contract (`G5`):** Detect or respect QBE's deterministic cooperative runtime — default to **explicit serial fallback** (zero spawned OS-thread overhead) when QBE / single-thread mode is configured, preserving bit-identical deterministic output order.
2. **Size Threshold & `parallel=auto` Guard:** Because thread/packet setup adds overhead, default `ExecutionOptions` enables parallel morsels only when `rows >= min_parallel_rows` (calibrated in `E2.5`, >= 50k–100k rows depending on kernel cost) rather than blindly cloning packets for small inputs.
3. **Contiguous Primitive Slice Transfers Over Boxed `Cell` Clones:** When partitioning columnar batches across `--strict-spawn-shared` boundaries, workers operate on disjoint index slices / cloned primitive column segments rather than boxed `list[list[Cell]]`, directly targeting the `96.1 MB` packet-cloning RSS bottleneck measured in baseline.

## Alternatives Considered
1. **Unconditional `nox.thread.start` with `list[T]` arguments:** Rejected because empirical probe `p_conc_transfer_neg.nox` failed codegen in `noxc 2.2.38 --release`.
2. **Implicit global thread pool:** Rejected (`AGENTS` / `ATLAS_EXPANSION_AGENTS` no hidden global mutable state; caller overrides via `ExecutionOptions`).

## Consequences
### Positive
- Passes `--strict-spawn-shared` cleanly; works deterministically on both LLVM and QBE (`G4`, `G5`).
### Negative / Constraints
- Parallelism speedup targets in `§17` (`>= 2.5x` on 4+ threads) require large unboxed columnar batch sizes (`E2.5`) to amortize fiber/channel synchronization.

## Verification Plan
- `E2.5` multi-thread scaling benchmark comparing sequential vs 4-worker parallel on 1M-row unboxed batches, plus LLVM vs QBE deterministic checksum parity tests.
