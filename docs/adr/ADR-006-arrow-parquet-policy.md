# ADR-006: Arrow IPC & Apache Parquet Policy (Pure-Nox Core vs Opt-In Native FFI)

- **Status:** Proposed Baseline Policy — **Optional Codec Extensions Gated on A2 / A4**
- **Date:** 2026-11-19
- **Phase:** E2.0 (Implementation planned `E2.9` Arrow IPC, `E2.10` Parquet)
- **Related Probes / Evidence:** `tests/expansion_ii/probes/p_formats.nox`, `nox.binary`, `nox.protobuf`, `nox.wasm`, `atlas_fast.nox`
- **Approval Gate (if any):** **A2** (Native dep forbidden in core) & **A4** (Format subset matrix deviations require approval)

## Context
`ATLAS_EXPANSION_AGENTS.md §11` targets Arrow IPC (`E2.9`) and Apache Parquet (`E2.10`) over a **Minimal Verified Matrix**, while `G6`/`A2` forbid mandatory native C/C++/Rust/Go dependencies in core `atlas`.
Empirical probing of `noxc 2.2.38` (`p_formats.nox`) established:
1. **`nox.binary`:** Supports `BinaryReader`/`BinaryWriter` on `Buffer` for `u8..u64` / `i8..i64` LE/BE, **but lacks `f32`/`f64` read/write methods**. Float bit conversion exists internally (`nox.wasm.f64_bits`/`f64_from_bits` and `nox.protobuf` patterns), requiring a clean pure-Nox IEEE-754 LE codec helper.
2. **Compression Codecs:**
   - **Pure-Nox / Pure-Zig Portable:** `nox.gzip` (`compress_bytes`/`decompress_bytes`, verified in `p_formats.nox`), uncompressed `UNCOMPRESSED`, plus Zstd (`nox.zstd.decompress` — note desktop-vs-WASM check in `ADR-007`).
   - **Desktop `noxclibs` Only:** `nox.zstd.compress`, `nox.lz4` (blocked on WASM/mobile/freestanding). Snappy is **NOT** in Nox stdlib.

## Decision
1. **Pure-Nox Minimal Verified Subset in Core (`E2.9` & `E2.10`, Zero FFI):**
   - **Arrow IPC (`E2.9`):** Pure-Nox Flatbuffers header/schema/RecordBatch framing encoder/decoder over `Buffer`/`FileReader` for the verified MVP types (`Int64`, `Float64`, `Bool`, `Utf8`, `Binary`, `Decimal`, `Date`, `DateTime`, validity bitmap), uncompressed and optionally gzip/pure-framed. Reject unsupported IPC extension/dictionary/sparse tensors explicitly with `UnsupportedFeatureError` rather than silent corruption.
   - **Parquet (`E2.10`):** Pure-Nox Thrift Compact Protocol footer/page-header parser + writer (`PAR1` magic check, RowGroup projection & min/max stats predicate pushdown, `PLAIN` and `RLE_DICTIONARY` encodings, `UNCOMPRESSED` and `GZIP` codecs).
2. **External / Native Codec Gate (`A2` / `A4`):**
   - Snappy, C-backed Parquet ZSTD/LZ4 write paths, or Arrow C Data FFI bridges MUST live strictly in an opt-in extension module (`atlas_fast` or `atlas_parquet_ffi`) and require explicit **A2/A4 user approval** before any implementation begins.

## Alternatives Considered
1. **Bind `libarrow`/`libparquet` C++ via `nox.ffi` in core:** Rejected (`G6` & `A2` violation; breaks pure-Nox portability and static cross-builds).

## Consequences
### Positive
- Zero third-party native dependencies or C++ ABI burden in core Atlas.
### Negative / Constraints
- Pure-Nox Thrift/Flatbuffers codecs must be verified bidirectionally against external PyArrow fixtures (`E2.9`/`E2.10` oracle CI harness).

## Verification Plan
- Byte-for-byte cross-read/cross-write round-trip oracle tests against PyArrow (dev/CI environment) planned in `E2.9` and `E2.10`.
