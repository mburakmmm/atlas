# Atlas Expansion II — Architecture Decision Records (ADRs)

All decisions below are grounded in empirical probes (`project/capability-audit.md`) and baseline measurements (`benchmarks/expansion_ii/results/baseline-v1.2.0.json`) on `noxc 2.2.38`.

| ID | Title | Status | Gate | File |
| :--- | :--- | :--- | :---: | :--- |
| ADR-001 | `DataFrame` vs `Table` separation & snapshot conversion contract | Accepted | **A1** (compliant) | [ADR-001](ADR-001-dataframe-vs-table-separation.md) |
| ADR-002 | Dtype / nullable semantics (`Null != NaN`, physical vs logical) | Accepted | — | [ADR-002](ADR-002-dtype-nullable-semantics.md) |
| ADR-003 | Ownership, immutability & alias model (`Table.rows` isolation) | Accepted | — | [ADR-003](ADR-003-ownership-immutability-aliasing.md) |
| ADR-004 | Parallel scheduler interface & shared-nothing packet model | Accepted | — | [ADR-004](ADR-004-scheduler-and-packet-model.md) |
| ADR-005 | Default memory budget & `ExecutionOptions` defaults | Accepted | — | [ADR-005](ADR-005-memory-budget-execution-options.md) |
| ADR-006 | Arrow IPC / Parquet policy (Pure-Nox core vs opt-in FFI) | Proposed Baseline | **A2 / A4** | [ADR-006](ADR-006-arrow-parquet-policy.md) |
| ADR-007 | Module / package layout & naming collision prevention | Accepted | — | [ADR-007](ADR-007-module-layout-and-visibility.md) |
| ADR-008 | Release train, SemVer policy & milestone gates (`1.x` -> `2.0`) | Accepted | **A7 / A10** | [ADR-008](ADR-008-release-train-and-calibration.md) |
