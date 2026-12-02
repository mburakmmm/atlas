# Nox 2.2.38 Capability & Platform Audit (`E2.0.4`, `§14.1`)

- **Pinned Compiler Baseline & Latest Verified Release:** `noxc 2.2.38` (`noxc upgrade --check` -> `already up to date: v2.2.38`).
- **Host Environment:** Darwin `27.2.0` (`macOS 27.2`, Build `26B123`), `Apple M4`, 10 logical CPUs, 16 GiB RAM (`17179869184` bytes), `arm64`.
- **Atlas Baseline:** `v1.2.0` (`bf5336f5ad2d0c3c43b90f930dec2c5c8a2db1be`), 48/48 tests passing (`noxc test`), `--strict-spawn-shared` 0 errors on `atlas.nox` and `atlas_fast.nox`, valid CycloneDX 1.5 SBOM (`project/baseline-sbom-v1.2.0.json`, 0 external dependencies).

---

## 1. Empirical Probe Matrix (`tests/expansion_ii/probes/`)

| Probe ID | File / Command | LLVM (`noxc run`) | LLVM `--release` | QBE (`--backend qbe`) | Target / Notes |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **P-TYPES** | `p_types.nox` | PASS | — | PASS | Unit enums, **data-variant enums + `match`**, generics `class Box[T]`, `type` alias, `:=`, attr optional narrowing, `raise X from Y` verified. **Constraints:** `main` is reserved; generic `self` must omit `[T]` (`self: LocalBox`); `BinaryReader` doc notes cross-module imported class as generic arg hits codegen limit (`LocalBox` local works). |
| **P-STORAGE** | `p_storage.nox` | PASS | — | PASS | `[0]*n` prealloc, `list[int]`/`list[float]`, `Buffer`/`Span`, `BinaryReader`/`BinaryWriter` i64 LE, `str` code-point vs `byte_len` (`"Ağı"` -> len 3, byte_len 5), `nox.mem.stats()`. **Critical D1.2 finding:** `alias = h.xs` + 64 `.append()` without writeback left `len(h.xs)=2` while `len(alias)=66`. Copy-back `self.field = ref` is mandatory on class list fields. |
| **P-MATH** | `p_math.nox` | PASS | — | PASS | `0.0/0.0 != 0.0/0.0`, `±Inf`, `nox.mathx.sqrt`/`floor`, `nox.decimal.parse("0.10") + parse("0.20") == "0.30"` (`str(d)`), 64-bit `i64` high bits (`2^62 + 1`), `nox.time.from_epoch_ms(0)`. **Constraints:** `Decimal` uses `+` & `str(d)`, no static `Decimal.from_str` or `.to_str()`. |
| **P-CONC** | `p_conc.nox` + negative probes | PASS (`strict` OK) | PARTIAL (neg) | PASS | `spawn`/`await`, `TaskGroup[int]`, `ThreadChannel[int](2)` + `nox.thread.start` pass on LLVM, QBE, and `--strict-spawn-shared`. **Constraints:** `nox.thread.start` strictly takes 2 args `(entry, arg)`; top-level entry uses `await spawn fn()`. `p_conc_strict_neg.nox` proves `--strict-spawn-shared` catches `SpawnSharedMutation` where normal `noxc check` misses it. `p_conc_transfer_neg.nox` proves passing `list[int]` to `nox.thread.start` passes `noxc check` but fails `noxc build --release` codegen (`unsupported construct`) — shared-nothing serialized/cloned packets or `--release` `spawn`/M:N `TaskGroup` remain required. |
| **P-FILES** | `p_files.nox` | PASS | — | PASS | `nox.fs.write_string_atomic`, `with open_read(...)` `read_chunk`/`seek`, `TemporaryDirectory` cleanup verified. **Critical security constraint:** `nox.path.safe_join(root, "nonexistent_dir/file")` raises `PathError` when the immediate parent dir does not exist yet (safe destination parent must exist before resolving). |
| **P-FORMATS** | `p_formats.nox` | PASS | — | PASS | `nox.json.pos_*` zero-alloc tape preserves 64-bit integer `9007199254740993` (> $2^{53}$); `nox.gzip.compress_bytes`/`decompress_bytes` uses `list[int]`; `BinaryReader`/`Writer` supports `u8..u64`/`i8..i64` LE/BE **without** native `f32`/`f64` methods (`nox.wasm.f64_bits` / `f64_from_bits` or `nox.protobuf` patterns needed for raw IEEE-754 bytes). |
| **P-TIMERS** | `p_timers.nox` | PASS (`strict` OK) | — | PASS | `monotonic_ns()`, `Instant.elapsed_ms()`, `nox.tasks.checkpoint()` + `Task.cancel()` raising `CancelledError` verified on LLVM & QBE. |
| **P-NATIVE** | Inspection + `--profile freestanding` | — | — | — | `nox.ffi` provides `Callback[F]`, `EventQueue`, `alloc`/`release`, and `noxc bindgen`. **Contract boundary:** Core `atlas` MUST keep 0 `noxclibs` / C-FFI imports (`G6`/`A2`). However, `noxc check --profile freestanding atlas.nox` currently rejects `atlas.nox` due to transitive `nox.thread` import in `parallel_exec.nox`, and `wasm32-wasi` rejects `archive.nox` importing `nox.zstd`. |
| **P-WASM** | `p_wasm.nox`, `table_test.nox`, `archive_test.nox`, `examples/quickstart.nox` | N/A | WASM OK (partial) | N/A | `p_wasm.nox` compiled & executed cleanly on `--target wasm32-wasi` (`wasmtime`: `WASM_DOT=300`, 107K) and compiled cleanly on `--target wasm32-freestanding` (49K). Core `tests/table_test.nox` compiled & passed on `wasm32-wasi` (`table_test passed`). **Empirical blocker found:** `examples/quickstart.nox` (`import atlas`) & `tests/archive_test.nox` failed `--target wasm32-wasi` because `archive.nox` imports `nox.zstd` which triggers `this target has no embedded C libraries (needed by nox.lz4, nox.xxhash, nox.yyjson, nox.zstd.compress)`. **Action for E2.1+/ADR-007:** Split optional archive/zstd & parallel thread engines cleanly out of core portable `DataFrame`/`Series` imports. |
| **P-MOBILE** | Toolchain / Changelog audit | NOT_RUN | NOT_RUN | NOT_RUN | Local machine did NOT execute iOS Simulator or Android Emulator binaries. Audit of Nox `2.2.38` confirms runtime support for `nox.fs`, `nox.sqlite`, `nox.thread` (without `noxclibs`) under mobile hosts, subject to same `noxclibs` / `nox.zstd` exclusion boundary. Status: **unverified runtime on emulator locally**. |
| **P-SIMD** | `p_simd_loop.nox` (`--emit-asm`, `--release` + `otool -tv`) | Scalar | Scalar-unrolled (`fadd`) | Scalar + bounds-check | QBE `--emit-asm` confirms scalar bounds-checked loops (`cmp/bcs`, `ldr`, `add`, `fadd`). `--release` LLVM shows scalar unrolled IEEE-754 `fadd d0, d0, d{1..4}` rather than packed `fadd.2d` NEON SIMD (strict IEEE-754 associativity + per-iteration bounds checks prevent vectorization; `movi`/`cmeq.16b` seen only in linked libc/Zig string intrinsics). Therefore pure-Nox Expansion II speed must come from cache-contiguous `list[T]`, hoisting/minimizing bounds checks, zero-`Cell` allocation, and M:N parallel chunking — NOT assumed SIMD auto-vectorization. |

---

## 2. CI & Platform Execution Coverage Reality

Inspecting `.github/workflows/ci.yml` and `.github/workflows/release.yml` (verified at `v1.2.0`):
- **Locally Verified in E2.0 (this workstation):**
  - `darwin arm64` (Apple M4, macOS 27.2):
    - `noxc check`, `noxc check --strict-spawn-shared` (`atlas.nox`, `atlas_fast.nox`, `main.nox`): **PASS (0 errors)**
    - `noxc test`: **48/48 PASS (0 failed, 0 skipped)**
    - `noxc test --backend qbe` (all 10 CI matrix suites: `backend_matrix_test`, `reference_comparison_test`, `decimal_test`, `datetime_timezone_test`, `archive_test`, `parallel_test`, `property_test`, `dataclass_interop_test`, `fast_adapter_test`, `nox_2_2_features_test`) + 3 examples + `benchmarks/benchmark_json.nox`: **PASS (exit code 0)**
    - `wasm32-wasi` (`wasmtime 50.0.1`): minimal kernel + `probe_columnar_feasibility.nox` + `tests/table_test.nox` **PASS**; full `atlas.nox` facade **BLOCKED** by transitive `nox.zstd`/`nox.thread`.
- **CI Defined (not executed locally here):**
  - `ubuntu-latest` (x86_64): LLVM + QBE 10-suite matrix + `noxc test` (48 suites) + benchmarks + examples.
  - `macos-latest`: LLVM + QBE 10-suite matrix + `noxc test` (48 suites).
  - `windows-latest`: LLVM `noxc test` (48 suites) only; QBE cross-backend step has `if: runner.os != 'Windows'`.
- **Not Verified Anywhere (CI or Local):**
  - `linux-aarch64`
  - `wasm32-wasi` / `wasm32-freestanding` full suite
  - `iOS simulator` / `Android emulator`
  - `riscv64`

## 3. Supply-Chain & License Audit
- `nox.json`: `"requires": []` (zero external package dependencies).
- `noxc sbom .` -> CycloneDX 1.5 JSON archived at `project/baseline-sbom-v1.2.0.json` (`components: []`, `dependsOn: []`, `nox:native: false`).
- `Atlas` License: MIT (`LICENSE`). `Nox` Toolchain/Stdlib License: MIT (`/Users/melihburakmemis/.nox-lang/LICENSE`). Zero third-party GPL/copyleft linkage in core.
