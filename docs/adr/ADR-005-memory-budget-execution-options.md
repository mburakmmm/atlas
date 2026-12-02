# ADR-005: Default Memory Budget & `ExecutionOptions` Defaults

- **Status:** Accepted for Expansion II Design
- **Date:** 2026-11-19
- **Phase:** E2.0
- **Related Probes / Evidence:** `tests/expansion_ii/probes/p_storage.nox`, `tests/expansion_ii/probes/p_files.nox`, `benchmarks/expansion_ii/results/baseline-v1.2.0.json`
- **Approval Gate (if any):** Respects **§15** resource caps and **§17** RSS targets.

## Context
Baseline v1.2.0 peak OS RSS (`baseline-v1.2.0.json`) for 100k rows (`3.2 MB` logical) is **47.5 MB (`14.86x`)** single-threaded and **96.1 MB (`30.04x`)** parallel. Nox `2.2.38` provides `nox.mem.stats()` for exact ARC heap tracking, `nox.tempfile.TemporaryDirectory`/`mkdtemp`, and `nox.path.safe_join` — with one empirical caveat from `p_files.nox`: `nox.path.safe_join(root, "sub/file")` raises `PathError` if the parent directory `"sub"` does not yet exist.

## Decision
1. **Explicit `ExecutionOptions` Struct (Zero Hidden Global Config):**
   - `batch_rows: int = 65536` (morsel/batch target size for `LazyFrame.collect_streaming` and batch scans)
   - `max_memory_bytes: int = 536870912` (512 MiB soft execution budget; explicit configurable override; `<= 0` rejected or explicitly documented unlimited mode)
   - `spill_enabled: bool = False` (opt-in in `E2.6` or enabled automatically when `max_memory_bytes` is configured with valid `spill_dir`)
   - `spill_dir: str = ""` (resolved via caller-provided safe directory or `nox.tempfile.mkdtemp(prefix="atlas_spill_")`, verifying parent exists BEFORE `nox.path.safe_join`)
   - `max_file_bytes: int = 1073741824` (1 GiB safety guard for untrusted full-in-memory adapters)
   - `max_columns: int = 10000`, `max_expr_depth: int = 128`, `max_rows: int = 0` (optional hard row guard)
   - `num_threads: int = 0` (`0 = auto bounded`, respecting `NOX_POOL_WORKERS` or sequential on QBE)
   - `maintain_order: bool = True`
2. **Accounting Strategy:** Track tracked columnar batch buffer estimates (`sum(batch_logical_bytes) + overhead_factor`) combined with `nox.mem.stats()` probes in debug/verification gates to enforce hard spill boundaries in `E2.6`.
3. **Guaranteed Spill Cleanup:** `SpillManager` registers created spill partition files under an owned `TemporaryDirectory` or deterministic path list cleaned via `try...finally` on completion, error, or `CancelledError`.

## Alternatives Considered
1. **Unlimited RAM by default with silent OS OOM:** Rejected per `§15` DoS/security limits.

## Consequences
### Positive
- Deterministic, audit-friendly batch sizes (`65,536` rows fits L1/L2 cache cleanly for 64-bit primitive columns: ~512 KiB/column).
### Negative / Constraints
- Spill tests (`E2.6`) must validate strict FD/temp-file cleanup across normal exit, error, and cancellation paths.

## Verification Plan
- `E2.5`/`E2.6` tests verifying `MemoryLimitError` when `spill_enabled=False` and clean out-of-core sort/groupby completion when `spill_enabled=True` under tight `max_memory_bytes` caps.
