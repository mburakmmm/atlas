# Atlas `2.0.0-rc.1` Public API Freeze Snapshot

- **Package Manifest (`nox.json`):** `2.0.0-rc.1` (authorized by maintainer **A7** sign-off)
- **Recommended SemVer Target:** `2.0.0-rc.1` → `2.0.0` upon maintainer A7 sign-off
- **Compiler Baseline:** `noxc 2.2.156` (Pure Nox, `"nox:native": "false"` in `noxc sbom .`)

## 1. Facade Boundaries

| Facade | Role | Freestanding & `wasm32-wasi` | Core Modules |
| :--- | :--- | :---: | :--- |
| `atlas_core.nox` | Pure-Nox columnar, lazy/optimizer, streaming, temporal, stats, Arrow IPC, Parquet, SQL AST/binder, Index/Features/Analytics | **YES (0 errors)** | 23 `--profile freestanding` modules |
| `atlas.nox` | Full package facade: backwards-compatible v1.2 `Table`/`Schema`/`Cell`/`Expr`/`WindowContext` + `atlas_core` + hosted I/O, parallel `TaskGroup`, out-of-core spill, IANA timezone, DB/SQLite, `SQLContext` | Hosted (`--strict-spawn-shared` clean) | All 23 core + hosted modules |
| `atlas_fast.nox` | Optional high-throughput fast adapters (hosted) | Hosted (`--strict-spawn-shared` clean) | Separate optional adapter |
| `adapters/ecosystem_interop.nox` | Safe HTML/Markdown/Telemetry summary & status probe (`NOT_PINNED_IN_NOX_JSON`, `GATED_ON_A11`) | Hosted (`--strict-spawn-shared` clean) | Never imported by `atlas_core.nox` or `atlas.nox` |

## 2. Backwards Compatibility (`X-COMPAT`)

- Legacy v1.2 `Table`, `Schema`, `ColumnDef`, `Cell`, `Expr`, `read_csv`, `to_csv`, `table_from_json`, `table_to_json`, and `WindowContext`/`row_number` are preserved without aliasing `Table.rows` to columnar buffers.
- Verified in `tests/rc_stress_security_test.nox` and all 48 legacy v1.2 test suites.

## 3. Gated / Explicitly Deferred Surfaces (Post-2.0 or Gated)

- **E2.9.4 Arrow C Data / C Stream FFI:** `GATED_ON_A2_A4_A5_A11`
- **SIMD Kernels:** `GATED_ON_A5`
- **XLSX Import/Export:** `GATED_ON_A11`
- **External Nox Packages (`Nyx`, `Noxen`, `Feather`, `Nova`, `Prism`, `Ember`, `Chronos`, `Pulse`, `Obsidian`, `Quartz`, `Glyph`, `Aether`, `Aura`):** `NOT_PINNED_IN_NOX_JSON`
- **Maintainer Sign-Off (`A7` / `A8`):** Required before bumping `nox.json`, creating git tag, pushing, or publishing.
