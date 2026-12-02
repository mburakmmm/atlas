# ATLAS EXPANSION II — TODO (Uygulama Yol Haritası)

> **Kaynak sözleşme:** [ATLAS_EXPANSION_AGENTS.md](ATLAS_EXPANSION_AGENTS.md) (bağlayıcı). Bu dosya onun uygulanabilir görev dökümüdür; çelişkide AGENTS belgesi geçerlidir.
> **Başlangıç referansı:** Atlas `v1.2.0` (`bf5336f`, tag `v1.2.0`), `noxc 2.2.38`, 48 test paketi yeşil.
> **Kapsam:** Pure-Nox columnar `DataFrame`/`Series`, typed Expression DSL, `LazyFrame` + optimizer, batch/paralel/out-of-core yürütme, CSV/NDJSON/Arrow IPC/Parquet, SQL alt kümesi, Pandas-tarzı ergonomi.
> **Kapsam dışı (zorunlu hedef değil):** Python API uyumu, tüm NumPy/SciPy, distributed cluster, ML eğitimi, GPU, plotting GUI, `object` dtype, pandas legacy imzaları.

## Durum anahtarı

`[ ]` TODO · `[~]` IN_PROGRESS · `[!]` BLOCKED · `[x]` DONE (yalnızca **gerçekten çalıştırılmış** test kanıtıyla)

Görev ID biçimi: `E2.<faz>.<no>`. Çapraz izler: `X-SEC`, `X-DOC`, `X-CI`, `X-PERF`, `X-COMPAT`.

---

## 0. Özet tablo

| Faz | Odak | Önerilen sürüm | Önkoşul | Durum |
| :--- | :--- | :--- | :--- | :---: |
| **E2.0** | Audit, baseline, compat freeze, ADR, feasibility | — (kod yok) | — | `[x]` |
| **E2.1** | Columnar storage, `Series`, `FrameSchema` | v1.3 | E2.0 | `[x]` |
| **E2.2** | Vektörel kernel + typed Expression DSL | v1.4 | E2.1 | `[x]` |
| **E2.3** | Relational motor + ileri reshape | v1.5 | E2.2 | `[ ]` |
| **E2.4** | `LazyFrame` plan + optimizer | v1.6 | E2.3 | `[ ]` |
| **E2.5** | Batch yürütme, paralel scheduler, bellek bütçesi | v1.7 | E2.4 | `[ ]` |
| **E2.6** | Out-of-core / spill | v1.8 | E2.5 | `[ ]` |
| **E2.7** | Temporal, window, istatistik toolkit | v1.9 | E2.3 (+E2.5 paralel için) | `[ ]` |
| **E2.8** | Dataset, paralel I/O, DB adaptörleri | v1.10 | E2.5 | `[ ]` |
| **E2.9** | Arrow IPC interop | v1.11 | E2.1, E2.8 | `[ ]` |
| **E2.10** | Parquet + pushdown | v1.12 | E2.9 (dtype eşleme), E2.4 | `[ ]` |
| **E2.11** | SQL frontend (`SQLContext`) | v1.13 | E2.4 | `[ ]` |
| **E2.12** | Index/MultiIndex, Pandas ergonomisi, ekosistem adaptörleri | v1.14 | E2.3, E2.7 | `[ ]` |
| **E2.13** | Optimizasyon, çapraz platform, 2.0 RC | v2.0-rc | Tümü | `[ ]` |
| **E2.14** | Post-2.0 büyüme | — | Ayrı onay | `[ ]` |

Sürümler bağlayıcı değildir; gerçek SemVer mevcut en yüksek sürüme göre seçilir. `1.x` additive, `2.0` yalnız kapılar tamamlanınca. **Hiçbir tag/push/publish otomatik değildir (bkz. §3).**

---

## 1. Faz kapısı kuralları (tüm fazlara uygulanır)

- [ ] **G1** Faz kapanmadan önce **önceki tüm fazların testleri** yeşil.
- [ ] **G2** Faz çıktısı eksiksiz: implementasyon + unit/negative/property testleri + API dokümanı + çalışan örnek + etkilenen platform matrisi + (gerekirse) perf raporu + CHANGELOG.
- [ ] **G3** Mevcut 48 suite **zayıflatılmadan** geçer; eski doküman garantileri testi geçirmek için değiştirilmez.
- [ ] **G4** `noxc check` + `noxc check --strict-spawn-shared` (`atlas.nox`, `atlas_fast.nox`, yeni modüller) hatasız.
- [ ] **G5** LLVM + QBE paritesi (desteklenen yerde) ve `qbe`te paralel yoksa **açık serial fallback**.
- [ ] **G6** Core, `noxclibs`/native bağımlılık olmadan derlenir ve çalışır (`atlas.nox` native import etmez).
- [ ] **G7** Yapılmamış iş `DONE` işaretlenmez; test koşulmadıysa durum dosyasına "not run" yazılır. Skip/silinmiş test/sahte benchmark yasak.
- [ ] **G8** Her görev sonunda AGENTS §20 rapor formatı doldurulur.

---

## 2. Bağımlılık grafiği (özet)

```text
E2.0 ──► E2.1 ──► E2.2 ──► E2.3 ──► E2.4 ──► E2.5 ──► E2.6
                              │        │        │
                              │        │        ├──► E2.8 ──► E2.9 ──► E2.10
                              │        └──► E2.11
                              ├──► E2.7 (E2.5 ile paralel çalışma gerekirse)
                              └──► E2.12 (E2.7'den sonra)
Hepsi ──► E2.13 ──► E2.14 (ayrı onay)
```

Bağımsız probe/adaptör işleri paralel yürütülebilir; **downstream public garanti ilgili kapıdan önce verilmez**.

---

## 3. Kullanıcı onayı gerektiren kararlar (otomatik onaylı SAYILMAZ)

Aşağıdakilerden biri gündeme geldiğinde **dur ve sor**:

- [ ] **A1** Public **breaking change** (v1.x `Table`/`Cell`/`Expr` semantiği, alanlar, hata türleri).
- [ ] **A2** Core'a **native dependency** ekleme (Arrow/Parquet FFI, Snappy vb.).
- [ ] **A3** Yeni **lisans yükümlülüğü**.
- [ ] **A4** Farklı **storage/format standardı** seçimi (Arrow/Parquet alt küme matrisi dışı).
- [ ] **A5** **Unsafe optimizasyon** (raw pointer, `ptr_of`, SIMD, unaligned cast).
- [ ] **A6** **Telemetry/network** varsayılanı.
- [ ] **A7** **Dış yayın / tag / release / ana dala push / `noxc publish`**.
- [ ] **A8** Kök `AGENTS.md`'nin bu belgeyle değiştirilmesi.
- [ ] **A9** nox-lang compiler değişikliği veya başka repo değişikliği (yalnız issue/patch **önerilir**).
- [ ] **A10** Performans eşiklerinin (§17) değiştirilmesi.
- [ ] **A11** XLSX/ODS, uzak object store, optional FFI adapter eklenmesi.

---

## FAZ E2.0 — Audit, baseline, compatibility freeze

**Amaç:** Mevcut Atlas'ı doğru ölçmek; yeni API'nin teknik zeminini compiler ile kanıtlamak. **Bu faz kapanmadan storage implementasyonu başlamaz.** (AGENTS §20 "ilk görev")

### E2.0.1 Sürüm kaydı ve arşiv
- [x] HEAD SHA, `v1.2.0` tag, `noxc version`, mimari/OS, working-tree durumu kaydet.
- [x] Eski `AGENTS.md`'yi `docs/agents/atlas-expansion-i.md` altında **değiştirmeden** sakla (kök dosya değişimi A8 onayına tabi; Git geçmişinden doğrula).
- [x] Mevcut release notları/CHANGELOG arşivle.
- [x] `ATLAS_EXPANSION_AGENTS.md` ve bu TODO'yu `docs/agents/` altında versiyonla.

### E2.0.2 Durum ve takip dosyaları
- [x] `project/expansion-ii-status.md`: faz, görev ID, durum (`TODO/IN_PROGRESS/BLOCKED/DONE`), test kanıtı, benchmark, commit, kalan risk, takip görevi.
- [x] `project/capability-audit.md` (probe sonuçları).
- [x] `project/api-coverage.csv` — kolonlar: `domain,feature,reference,atlas_api,status,scope,semantics_diff,test_id,benchmark_id,phase,notes`; durumlar `existing_verified|planned|partial|verified|unsupported`.
- [x] `docs/adr/` dizini + ADR şablonu.
- [x] Domain bazlı kapsam ölçümü: DataFrame/Series, dtype, index/alignment, missing, expressions, joins, groupby, windows, temporal, reshape, I/O, lazy/optimizer, streaming, SQL, statistics, interoperability, parallel, platform.

### E2.0.3 Public API envanteri
- [x] `__all__`, facade export'ları, constructor'lar ve **mutable alanlar** (`Table.rows`) envanteri (`project/public-api-inventory-v1.2.md`).
- [x] Legacy semantik tablosu (null/NaN/overflow/sort/hash/join/window) + ilgili test eşlemesi.
- [x] Doküman–gerçeklik tutarsızlık listesi (eski docs Decimal/DateTime/JSON'dan geride olabilir; **stabil davranış sessizce değişmez**).
- [x] `api-coverage.csv`'yi **mevcut** özelliklerle `existing_verified` olarak doldur (var olanı yeniden planlama).
- [x] Yeni isim çakışması kontrolü: `Expression` vs `Expr` (`ColExpr` seçildi), `col`, `Series`, `scan_*`, `DataFrame` mevcut facade ile çakışma taraması (`0` çakışma).

### E2.0.4 Compiler / platform probe süiti (AGENTS §14.1)
Her probe: minimal `.nox` repro + `noxc version` + backend + hedef + komut + beklenen/gerçek. Pinli baseline `noxc 2.2.38` (`noxc upgrade --check`: `already up to date: v2.2.38`).

- [x] **P-TYPES** enum veri varyantları, match, generics, protocols, `__all__`, type alias, `:=`, optional narrowing, exception chaining (`p_types.nox`).
- [x] **P-STORAGE** typed primitive `list[int]/list[float]`, byte-packed fixed-width liste, `Buffer`/`nox.binary`/`nox.mem` API, **list alias/growth/clone** (D1.2 ampirik kanıt), `str` byte offset (`p_storage.nox`).
- [x] **P-MATH** NaN/Inf, Decimal (`nox.decimal.parse` + `+` + `str`), 64-bit int sınırları, epoch (`p_math.nox`).
- [x] **P-CONC** `spawn`/`await`, `TaskGroup`, bounded `ThreadChannel`, `--strict-spawn-shared` (pozitif+negatif), LLVM/QBE farkı, `nox.thread.start(fn, arg)` 2-arg ve `--release` list transfer sınırı (`p_conc.nox`, `p_conc_strict_neg.nox`, `p_conc_transfer_neg.nox`).
- [x] **P-FILES** streaming chunk read/write, temp dir, `nox.path.safe_join` (**eksik parent dizin reddi bulgusu!**), atomic rename, FD cleanup, file seek (`p_files.nox`).
- [x] **P-FORMATS** `nox.json.pos_*` (`>2^53` i64), binary reader/writer (`f32`/`f64` eksikliği tespiti), `nox.gzip`, `noxclibs` ayrımı (`p_formats.nox`).
- [x] **P-TIMERS** monotonic clock, cancellation, deadline, `Instant` (`p_timers.nox`).
- [x] **P-NATIVE** `nox.ffi` / `Callback` / `EventQueue` ve `atlas.nox` freestanding profil sınırı (`nox.thread` engeli tespit edildi).
- [x] **P-WASM** `wasm32-wasi`/`wasmtime` (`p_wasm.nox`, `table_test.nox`, `probe_columnar_feasibility.nox` geçti) & `wasm32-freestanding` derlemesi; `archive.nox -> nox.zstd` WASM engeli izole edildi (`ADR-007`).
- [~] **P-MOBILE** (`NOT_RUN` — yerel makinede iOS simulator / Android emulator koşturulmadı; Nox 2.2.38 runtime/noxclibs kısıtı denetlendi).
- [x] **P-SIMD** QBE (`--emit-asm`) & LLVM `--release` (`otool -tv`) kontrolü: scalar bounds-checked / scalar-unrolled `fadd`, otomatik NEON vectorization varsayılmaz (`p_simd_loop.nox`).
- [x] Bağımlılık/lisans denetimi; `noxc sbom .` çıktısının arşivi (`project/baseline-sbom-v1.2.0.json`, MIT, `requires: []`).
- [x] Legacy test (`48/48` LLVM + CI QBE matrisi + örnekler) **gerçek koşum**.
- [x] Mevcut CI'ın gerçek platform kapsamının çıkarılması (`.github/workflows/ci.yml` / `release.yml` denetimi).

### E2.0.5 Baseline benchmark ve harness
- [~] Pinli Pandas/Polars sürümleriyle karşılaştırma harness (`benchmarks/expansion_ii/run_baseline.py` hazır; bu hostta `pandas`/`polars`/`pyarrow`/`numpy` kurulu olmadığından dürüstçe `"unavailable"` kaydedildi).
- [x] Baseline iş yükleri: numeric sum/filter/project, groupby, window, CSV, JSON, parallel, cold RSS (`benchmarks/expansion_ii/baseline_suite.nox`).
- [x] Protokol: ≥2 warmup, ≥7 ölçüm, median/p95/min/max, dış OS RSS ölçümü (`/usr/bin/time -l`), logical bytes ayrı, cold/warm ayrı, derleme süresi ayrı, checksum doğrulaması **zamanlamadan önce** (LLVM + QBE pariteli).
- [x] Ortam kaydı: Apple M4, 10 CPU, 16 GiB RAM, macOS 27.2, `noxc 2.2.38`, `Python 3.15.2`, `peers: unavailable`.
- [x] Ham CSV/JSON raporları + SHA256 manifest (`benchmarks/expansion_ii/results/baseline-v1.2.0.{json,csv}`, `MANIFEST.sha256`).
- [x] **Eşikleri (§17) sabit donanımda kalibre et** — `ADR-008` içinde kaydedildi (hiçbir §17 eşiği değiştirilmedi; A10 saygılı).
- [x] Kararlı sonuç fixture'larını dondur (`tests/expansion_ii/fixtures/baseline_checksums.json`).

### E2.0.6 ADR'ler
- [x] ADR-001 `DataFrame` vs `Table` ayrımı ve dönüşüm sözleşmesi (deep snapshot/copy).
- [x] ADR-002 dtype/nullable semantiği; `Null != NaN`; physical vs logical type.
- [x] ADR-003 sahiplik/immutability/alias modeli (`Table.rows` mutable → alias yok).
- [x] ADR-004 scheduler arayüzü ve paylaşımsız paket modeli (`parallel_100k` 98 MB clone maliyeti ölçüldü).
- [x] ADR-005 varsayılan bellek bütçesi ve `ExecutionOptions` varsayılanları.
- [x] ADR-006 Arrow/Parquet politikası (`Proposed Baseline` — **opsiyonel native codec'ler A2/A4 onayına tabi**).
- [x] ADR-007 modül/paket yerleşimi (`ColExpr` vs `Expr`, `atlas_core` WASM/freestanding ayrımı).
- [x] ADR-008 sürüm treni ve milestone'lar.
- [x] Roadmap + risk register güncelle (`R15`, `R16` eklendi).

### E2.0.7 Küçük feasibility kodu
- [x] Typed `Int64Column` + bit-packed `NullBitmap` + `Int64ColumnBuilder` için derlenebilir prototip (`tests/expansion_ii/probe_columnar_feasibility.nox`: `--strict-spawn-shared`, LLVM, LLVM `--release` 0.021 ms / 9 alloc, QBE 0.056 ms, `wasm32-wasi` 0.030 ms).
- [x] El yazımı saf `.nox` prototipi commit/test edilmeye hazır (otomatik kod üretimi kullanılmadı).

**Kabul (E2.0):**
- [x] Mevcut testlerin gerçek loglu sonuçları (`48/48` LLVM + QBE matrisi); WASM/freestanding blokajı izole edilip `ADR-007` ile çözüme bağlandı.
- [x] ≥1 baseline: numeric, groupby, window, CSV, JSON, parallel, RSS (`baseline-v1.2.0.{json,csv}`).
- [x] Tüm public API snapshot'ı; `noxc 2.2.38` yetenekleri açıkça kayıtlı.
- [x] **Hiçbir yeni API başarı iddiası yok.**

---

## FAZ E2.1 — Columnar storage, Series, schema (v1.3)

### E2.1.1 `DType`, `FrameSchema`, bitmap, byte/offset yardımcıları
- [x] `DType`: immutable logical descriptor; kararlı dtype ID; nullable ayrı; physical ayrı (`df_types.nox`).
- [x] Başlangıç tipleri: `Int64`, `Float64`, `Bool`, `Utf8`, `Null`, `Date`, `Datetime(ms, timezone?)`, mevcut arbitrary `Decimal`.
- [x] `FrameSchema` ↔ mevcut `Schema`/`ColumnDef` dönüşüm destek tablosu.
- [x] Validity bitmap (bit 1 = valid), **tail-bit normalizasyonu**, offset+length bounds check (`NullBitmap`).
- [x] Checked byte/offset aritmetiği (`checked_mul_nonneg`, `checked_add_nonneg`, `checked_slice_bounds`).
- [x] Yeni hata sınıfları: `DTypeError` (`errors.nox`, `__all__`, cause korunur).

### E2.1.2 Typed storage + chunked arrays
- [x] `ColChunk`/`ChunkedArray`: length, null count, dtype, validity, physical storage; chunk length toplamı checked (`df_array.nox`).
- [x] Numeric: typed `list[int]`/`list[float]` (hücre başına `Cell` allocation hot path'te yok).
- [x] Bool bitpack (64-bit kelimede bit-packed + tail normalizasyonu).
- [x] Utf8: offsets (n+1) + `list[u8]` data bytes; monoton, negatif olmayan; son offset == payload; geçersiz UTF-8 strict error, replacement explicit (`U+FFFD`); byte/codepoint ayrımı; gömülü NUL (`Binary`).
- [x] Builder: `reserve` / capacity hint → `append_value`/`append_null` → `finish` (finish sonrası sealed; tek owner, D1.2 write-back güvenli; lineer string append).
- [x] Memory tracker: live + reserved + peak (logical vs RSS ayrı raporlanır; sahte "exact cap" yok).
- [x] Decimal ve DateTime **lossless** typed model.
- [x] Varsayılan chunk 65536 satır; bayt bütçesiyle sınırlı; `rechunk()` explicit.

### E2.1.3 `Series` ve `DataFrame` temel
- [x] Typed reader'lar, `slice`, `take`, `rechunk`, `concat`, null count, skaler erişim (`df_series.nox`).
- [x] `DataFrame`: `FrameSchema` + eşit uzunlukta `Series` / chunked arrays; eşit-uzunluk invariant'ı (`df_frame.nox`).
- [x] Ortak facade (`Series` + `DataFrame`) + taşınabilir `atlas_core.nox` ve additive `atlas.nox` exportları.
- [x] Edge: boş/all-null, zero-column+nonzero-row (`dataframe_zero_col`), zero-row+schema (`dataframe_empty`), 120-sütunlu geniş tablo.

### E2.1.4 `Table` ↔ `DataFrame` dönüşümü
- [x] `Table.to_frame()` ve `DataFrame.to_table()` — **deep snapshot/copy**, O(n) maliyet `docs/expansion-ii/E2.1-columnar-storage.md` içinde belgelendi.
- [x] Her iki yönde kaynak mutasyon izolasyonu testi (`tests/columnar_storage_test.nox`).
- [x] Lossless olduğu durumlarda roundtrip property testi (`nox.property.Rng`).

### E2.1.5 Ek genişlikler ve tipler
- [x] Int8/16/32, UInt8/16/32/64 (cross-cast kontrollü); `Float32` probe kanıtı nedeniyle açıkça **`unsupported`** (Nox 2.2.38 `f32` tipi yok; sessiz float64 genişletme yasak).
- [x] Binary + Categorical dictionary (kodlar sınırda, sözlük benzersiz, kullanılmayan değer ≠ null, concat'ta remap).
- [x] dtype kapsam raporu (`docs/expansion-ii/E2.1-columnar-storage.md` + `project/api-coverage.csv`).

**Kabul (E2.1):**
- [x] %100 baseline yeşil (`49/49` LLVM + QBE + `wasm32-wasi` `wasmtime`).
- [x] Randomize chunk/bitmap/slice/roundtrip; extreme int, UTF-8, decimal, empty, all-null.
- [x] Mutasyon alias testi; **1M numeric satırda** Table'a göre bellek/hız karşılaştırması (`5.20 ms` / `53.3 MB` vs `71.92 ms` / `428.7 MB`).
- [x] Per-element numeric `Cell` yolu yok; core native import etmiyor.

---

## FAZ E2.2 — Vektörel kernel + typed Expression DSL (v1.4)

### E2.2.1 Kernel registry
- [x] Anahtar: operasyon + dtype(lar) + null/overflow modu; **batch/chunk başına dispatch** (`df_kernels.nox`, `KernelMeta`).
- [x] Her kernel için **scalar oracle** (`scalar_oracle_binary_arith`, `scalar_oracle_unary_math`, `scalar_oracle_compare`).
- [x] Numeric/boolean karşılaştırma, reduction, validity mask, broadcast (uzunluk 1 veya skaler; aksi `ShapeError`).
- [x] Checked integer `+,-,*,//,%` (`INT64_MIN // -1`, `INT64_MIN % -1`, sıfıra bölme); fast-math **kapalı**.
- [x] abs/sign/neg/clip/round/floor/ceil/log/exp/pow/sqrt/cumsum/diff (`nox.mathx` freestanding doğrulandı).

### E2.2.2 Expression node'ları ve binder
- [x] AST node/derinlik limitleri (`_MAX_EXPR_NODES=1024`, `_MAX_EXPR_DEPTH=128`); keyfi string eval **yok**.
- [x] Binder (`bind_expr`): sütun ID/tip çözümü, alias, literal, aggregate/scalar bağlam denetimi (`allow_agg`).
- [x] Tip çıkarımı (`BoundExpr.output_dtype`), bağımlılık kümesi (`dependencies`), alias yayılımı.
- [x] `when/then/otherwise`, `coalesce`, `cast` (strict) / `try_cast` (`TryCastResult` / `EvalResult.try_cast_failed_count`).
- [x] Dal değerlendirme güvenliği & optimizer barrier metadata (`BoundExpr.optimizer_barrier`).
- [x] Kleene 3VL: `null = x → unknown`, `false AND null = false`, `true OR null = true`, `NOT null = null`; filter yalnız `true`; `is_null`, `is_nan`, `is_finite` ayrı (`Null != NaN`).
- [x] Eski `Expr.evaluate` (iki değerli) davranışı snapshot testle korundu; explicit adapter `expr_from_legacy` sağlandı.
- [x] API: `col`, `lit_*`, `add/gt/eq_/...`, `.alias()` (operatör uydurma yok).

### E2.2.3 Namespace'ler
- [x] String: `str_len` (codepoint) / `str_byte_len`, `starts/ends/contains`, `slice`, `split`, `replace`, `trim`, `casefold`, `concat`; `str_regex_match` **sınırlı (`max_pattern_bytes=1024`) & opt-in**.
- [x] Türkçe `I/İ/ı/i` (`str_tr_lower`, `str_tr_upper`), emoji, byte/codepoint testleri (`tests/kernels_expr_test.nox`); locale'e bağlı çıktı yok.
- [x] Datetime (`dt_year..second`) / Decimal expression operasyonları; missing-vs-NaN API'leri (`is_nan`, `is_finite`, `fill_nan`).

### E2.2.4 DataFrame operasyonları
- [x] `select`/`select_exprs`, `with_columns`, `filter_expr`/`filter_mask`, `sort_by`/`sort_by_keys`, `take`, `drop`, `rename`, `head/tail`, `slice`, `cast_column`, `describe`.
- [x] Chunk-seviyesi fast-path + 64-bit maske taraması (`mask_to_selection_indices`) + monotonik `take()` imleci.

### E2.2.5 UDF ve semantik registry
- [x] Semantic registry kaydı (`KernelMeta` + `semantic_registry_lookup`).
- [x] Typed trusted host UDF (`UdfSpec` / `udf_expr`): giriş/çıkış DType şeması, uzunluk doğrulama, `pure/deterministic/streaming_safe` bayrakları; **varsayılan `optimizer_barrier=True`**; untrusted kod yükleme yok.
- [x] Hata zinciri (`raise ... from`).

**Kabul (E2.2):**
- [x] Her kernel scalar-differential + `nox.property` testli; exact int, checked overflow, IEEE özel değerler, Kleene 3x3 doğruluk tablosu, karışık dtype.
- [x] Eager 200k numeric filter+project benchmark: **`1.788 ms`** vs legacy **`29.881 ms`** (**`16.71x` hızlı**, `0.765x` RSS); `eval` yok; eski `Expr` **değişmedi**.

---

## FAZ E2.3 — Relational motor + ileri reshape (v1.5)

### E2.3.1 GroupBy
- [x] Collision-safe typed hash key (int/float/decimal lossless canonical; `2^53±1`, int64 min/max, `-0/+0`, NaN politikası; composite ayraç güvenliği; **her collision sonrası key compare** — artı tek-sütunlu `Int64` ve `Utf8` FNV-1a/byte-slice sıfır-kopyalı hızlı yol).
- [x] Deterministik gruplar (first-seen ordinal); fused aggregates; **mergeable partial state** (`PartialAggState.merge()`, count/sum/mean/variance/min/max/first/last/n_unique).
- [x] Yeni API'de null grup dahil (`drop_nulls=False` varsayılan, `drop_nulls=True` opt-in); Pandas modu ayrı.
- [x] Chunk-sınırı doğruluğu (`70,000` satır çok-chunk testi + `1M` skew benchmark); exact distinct `max_unique_state` ve `max_groups` bütçesi (`ResourceLimitError`).

### E2.3.2 Join
- [x] inner/left/right/full/cross/semi/anti; semi/anti sol sırayı ve şemayı korur.
- [x] Cardinality preflight (`validate`: `one_to_one`/`one_to_many`/`many_to_one`/`many_to_many`); pair materialization **öncesi overflow kontrolü** (`checked_add_nonneg` / `checked_mul_nonneg`).
- [x] dtype uyuşmazlığı reddi (`DTypeError`) veya explicit `coerce=True`; suffix çakışması hata (`SchemaError`); `nulls_equal` varsayılan `False`.
- [x] Tek-anahtarlı `Int64` hızlı yol + genel hash join; `join_sorted_merge`; cross join sınırlı; `max_output_rows` output cap (`ResourceLimitError`).
- [x] `join_asof` (`backward`/`forward`/`nearest`, `tolerance`, `by` partition + `SortError` sırasız sağ kontrolü).
- [x] Karmaşıklık raporu: `docs/expansion-ii/E2.3-relational-and-reshape.md` (`O(N+M+K)` ortalama + adversarial collision & output cap).

### E2.3.3 Sort / unique / concat / reshape
- [x] Stabil çok-anahtarlı sort (`DataFrame.sort_by_keys`) + `top_k`. *(Locale collation opt-in E2.7/unicode uzantısında.)*
- [x] `unique` (`keep="first"|"last"|"none"`, `maintain_order`), `is_duplicated`.
- [x] Concat (`concat_frames`): `vertical` (strict) / `diagonal` / `horizontal` (uzunluk/çakışma hataları explicit).
- [x] `unpivot`/`pivot`/`crosstab` (pivot duplicate → `AggregationError`, aggregation yoksa), `transpose` (dtype promosyonu explicit), `value_counts`, `rank_col`, `sample_rows(seed, with_replacement, weights)`.

### E2.3.4 Kategorik ve iç içe
- [x] `ListColumn`/`StructColumn`, `explode_list`/`unnest_struct` (`Null` liste → 1 `Null` satırı, boş `[]` liste → 0 satır); `_MAX_CHILD_ELEMENTS` eleman limiti; Categorical key & concat desteği (`Categorical` dict remap/equality).
- [x] Index/MultiIndex **E2.12'ye ertelenir** (ayrı milestone).

### E2.3.5 Window portu
- [x] Mevcut bağımsız-hesap `WindowContext` semantiği değişmeden yeni API'ye `FrameWindowContext` / `df.window(...)` olarak portlandı; orijinal giriş satır sırasını bozmadan hesaplar; planner sözleşmeleri hazır.

**Kabul (E2.3):**
- [x] Randomize join/group/sort diferansiyel + unit: `1:M`, `M:M`, `null`, collision, `2^53±1`, `-0/+0`, `NaN`, stabil tie, `70k` çok-chunk + **`1M` satır skew (`28.019 ms`, `50.05 MB` RSS)**, `100k` GroupBy **`5.77x`**, `25k` Join **`7.85x`**, `max_output_rows` / `max_groups` / `max_unique_state` hata + cleanup.
- [x] Pivot duplicate ve şema testleri (`tests/relational_engine_test.nox`); eski `WindowContext` fixture'ları değişmedi.

---

## FAZ E2.4 — LazyFrame planı + optimizer (v1.6)

### E2.4.1 Mantıksal plan
- [x] Immutable logical DAG ([df_plan.nox](df_plan.nox)); node'lar: `Scan`, `DataFrameSource`, `Projection`, `WithColumns`, `Filter`, `Aggregate`, `Join`, `Sort`, `Limit`, `Slice`, `Distinct`, `Union`, `Window`, `Explode`, `Sink`, `Materialize`, `UdfBarrier`.
- [x] Her node: çıktı şeması, girdi referansları, tahmini satır/bayt, ordering, partitioning, streaming uygunluğu, bağımlılıklar, yan etkiler, maliyet sınıfı. **Kararlı monotonic `node_id`** (pointer kimliği değil).
- [x] `collect()` mevcut E2.1–E2.3 operatörleriyle ([df_optimizer.nox](df_optimizer.nox), [df_lazy.nox](df_lazy.nox)).

### E2.4.2 Şema planlama ve explain
- [x] `collect_schema()` yalnızca sınırlı meta veriyle çıkarım yapar; tam sorgu çalıştırmaz/tarama yapmaz.
- [x] `explain(optimized=False/True)` metin + JSON (`explain_json`), kural izi ve streaming/blocking sınıflandırması.
- [x] `scan_lazy_source` tembel `Scan` açar (`in_memory_rel=None` olsa dahi plan inşası/explain çalışır); `read_*` eager kalır.
- [x] Plan serileştirme (`plan_to_json`, `plan_validate_serialized_json`): `"atlas.plan.v1"` sürüm + düğüm sayısı kontrolü, **callback içermez** (`UdfBarrier`/`udf_expr` reddedilir).

### E2.4.3 Optimizer geçişleri (sınırlı fixpoint, max pass)
- [x] 1) bind + şema/tip doğrulama + ad çözümü (`_pass_bind_validate` optimize kapalıyken de koşar).
- [x] 2) constant folding (güvenli int `+`/`-`/`*`/cmp), literal canonicalization, **3VL'e saygılı** Kleene boolean sadeleştirme.
- [x] 3) projection pushdown (gizli join/filter/order/unsafe-expr bağımlılıkları dahil; `10 -> 3` sütun azaltma), predicate pushdown (kaynak yetenek bildirimi; outer-join & exception kuralları), limit pushdown (yalnız güvenli durumlar).
- [x] 4) gereksiz identity projection eleme, filter/limit fusion, duplicate pure source dedup & execution memo cache.
- [x] 5) join build side seçimi, `Sort + Limit` → `top_k_fused` dönüşümü. *(Sıra+kardinalite korumalı çok-yönlü join reorder E2.5 maliyet istatistikleriyle genişler.)*
- [x] 6) fiziksel plan sınıflandırması (`memory` vs `streaming_spill`, batch size, blocking/materialize bariyeri).
- [x] Rewrite döngüsü tespiti (`seen_fps` plan parmak izi) + ulaşılabilirlik temizliği + `max_passes` sınırı.

### E2.4.4 Yasaklı yeniden yazımlar (negatif test zorunlu)
- [x] `Left` join sağ null-padded tarafına filter taşınmaz (`tests/lazy_opt_test.nox`).
- [x] `Limit` asla `Sort`/`Join`/`Aggregate`/`Filter`/`Window` öncesine alınmaz.
- [x] Hata görünürlüğü değişmez (`WithColumns(10 // z)` ardından `Filter(z > 0)` her iki modda `AggregationError` yükseltir); `UdfBarrier` aşılmaz; `NaN != Null` korunur; decimal rounding/sıra korunur.
- [x] Maliyet ipucu (`memory_budget_hint`) bütçe aşım izni değildir.

### E2.4.5 Maliyet, profil
- [x] `ExecutionProfile` + `OperatorProfile`: operatör başına gerçek satır, bayt, süre, spill, allocation tahmini, cache hit (hassas hücre değeri loglanmaz).
- [x] `collect_with_profile(optimize=False/True)` + optimizer trace.

**Kabul (E2.4):**
- [x] Plan inşası ve `collect_schema()` veri taramaz (`tests/lazy_opt_test.nox`).
- [x] `optimize` açık/kapalı eşitliği **1.050 seed'li randomize plan** + 4 negatif yasaklı-rewrite vakası ile doğrulandı.
- [x] Pushdown `200k` geniş taramada dekode sütun sayısını **`10 -> 3` (-70%)** düşürdü (`examples/lazy_optimizer_workflow.nox` & `bench_e2_4_pushdown`).

---

## FAZ E2.5 — Batch yürütme, paralel scheduler, bellek bütçesi (v1.7)

### E2.5.1 Bağlam ve arayüzler
- [x] `QueryContext`: bütçe, iptal, deadline, seçenekler, metrikler, kaynak snapshot'ları, temp workspace, task scope. **Global mutable durum yok.** (`df_exec.nox`: `QueryContext` / `QueryMetrics` / `CancelToken`)
- [x] `ExecutionOptions`: `memory_budget_bytes, spill_budget_bytes, max_rows, max_cells, max_output_bytes, max_threads, batch_rows, deadline, deterministic, allow_spill, spill_root, cancellation, strict_mode`; sıfır/negatif/anlamsız **peşinen reddedilir**; unbounded yalnız opt-in. (`execution_options_unbounded`)
- [x] Batch source `open/next/close`, operator transform/poll, sink `write/finish/abort`; EOS ≠ boş batch; `close` idempotent. (`BatchSource`, `BatchPullResult`, `BatchSink`)
- [x] Hata sınıfları: `PlanError`, `ExecutionError`, `CancelledQueryError`, `BudgetExceededError` (`ResourceLimitError` altı), `FormatError`. (`errors.nox`)

### E2.5.2 Streaming pipeline
- [x] Pull-based backpressure; opsiyonel bounded queue; **satır + bayt batch tavanı**. (`BoundedBatchQueue`, `batch_rows` + `batch_bytes`)
- [x] Bütçe tüm tamponları, hash tablolarını, join çıktısını, seçimi, merge state'i, IPC metadata'yı, decompression'ı kapsar (checked aritmetik). (`QueryContext.reserve_bytes`/`release_bytes`/`charge_output`)
- [x] `collect` aşımı reddeder; streaming sink tüm sonucu biriktirmez. (`tests/exec_streaming_test.nox`: `256 KiB` cap vs `100k` streaming `count_sum_agg` PASS; `500k` benchmark `106,608 B` vs `17.06 MB`)
- [x] `engine=streaming_required` desteklenmeyen node'da **açıkça başarısız**; `auto` fallback'i açıklar (sessiz sınırsız materialization yok). (`check_plan_streaming_eligibility` + `rule_trace`)
- [x] Deadlock testleri (tüketici tuttuğu kaynağı beklemez). (`tests/exec_streaming_test.nox`)

### E2.5.3 Paralel yürütme
- [x] Worker'a **izole paket / immutable snapshot**; standart list/dict/Buffer eşzamanlı mutasyonu yok. (`ColChunk.deep_clone_slice` + `clone_isolated_rel_slice` + `clone_isolated_col_expr`)
- [x] `--strict-spawn-shared` zorunlu; `nox.thread`/`spawn`/`Task`/channel yalnız backend probe sonrası. (`df_parallel.nox` + `atlas.nox` + `tests/parallel_scheduler_test.nox` 0 error)
- [x] Deterministik sabit partition ID + merge ağacı; worker başına partial state (global hash lock yok); sıcak anahtar bölme. (`_partition_bounds` + `PartialAggState.merge` sol-sağ deterministik sırası)
- [x] Worker istisnası orijinal cause ile yayılır; kardeşler iptal/drain/join; **detached task yok**. (`tg.cancel_all()` + tüm handle drain)
- [x] QBE'de doğrulanmamışsa **açık serial fallback**; `profile` gerçek backend + dereceyi raporlar. (`backend_reported="qbe_serial_fallback"`, `actual_workers=1`)
- [x] Klon (isolation) maliyeti ölçülür (sıfır-kopya varsayılmaz). (`isolation_clone_ns`, `isolation_clone_bytes` -> `500k` `3.77%` / `0.743 ms`)

### E2.5.4 Metrikler, iptal, hata
- [x] Kaynak metrikleri, deadline/cancel (batch arası kooperatif), hata yayılımı ve cleanup; eşzamanlı sorgu ve worker shutdown. (`cleanup_calls == 1`, 4 eşzamanlı sorgu izolasyonu)
- [x] Timeout her zaman kaynakları kapatır; kısmi sonuç atılır veya açıkça "partial" etiketlenir; iç içe sorgu oversubscribe/deadlock/global bulaşması yok. (`allow_partial_on_cancel` -> `status="partial"`; `child_context` `max_threads=1`)

### E2.5.5 Kalibrasyon
- [x] CPU/thread/backend benchmark; minimum batch boyutu ve paralel eşiklerini kalibre et. (`benchmarks/expansion_ii/bench_e2_5_exec.nox`, Apple M4 `--release`: `500k` Filter+Project `3.17x` speedup `4w`, `min_parallel_rows=50000`)
- [x] Kanıtsız unsafe paylaşımlı bellek ayarı yok.

**Kabul (E2.5):**
- [x] eager/lazy/serial/parallel **aynı değer ve sıra**; strict-spawn lint temiz. (`tests/parallel_scheduler_test.nox` LLVM + QBE + `--release` PASS)
- [x] Eşzamanlı/iç içe sorgu stresi; sınırlı transform RSS + logical memory; deadlock/failure/cancel testleri; gerçek worker sayısı raporlanır; desteklenmeyen streaming node'lar açık. (`tests/exec_streaming_test.nox` LLVM + QBE + `wasm32-wasi`/`wasmtime` PASS)

---

## FAZ E2.6 — Out-of-core ve spill (v1.8)

### E2.6.1 Spill deposu
- [x] Güvenli per-query dizin (açık kök altında), bayt/dosya/partition kotası, kullanıcı path kontrolü **yok**. (`df_spill.SpillStore` / `SpillConfig` / `_validate_segment_id` raw-byte check + `nox.tempfile.mkdtemp` + `nox.path.safe_join`)
- [x] Versiyonlu, sınırlı iç ikili format: şema/uzunluk/checksum; **allocation öncesi** tüm metadata doğrulanır. (`ATLASSP1` v1 `100`-bayt başlık + SHA-256 + `max_segment_rows/cols/bytes` ön-doğrulama)
- [x] Mümkünse atomik temp yazım/rename; hata/iptalde cleanup; disk dolu hata yayılır; **çağıranın dizinleri asla silinmez**. (`.tmp -> .sp` atomic rename, `except AtlasError` + `finally:` `store.cleanup()`, root/sibling korunumu testli)
- [x] Yetim dizin temizleyici yalnız doğrulanmış (sahiplik/yaş/kilit); varsayılan kalıcı spill yok. (`sweep_orphan_spill_dirs` yalnızca `.atlas_spill_owner.json` `atlas.spill.owner.v1` + yaş/aktif doğrulamasıyla siler)
- [x] Şifreleme istenir ama yoksa **fail closed**; gizlilik sınırları dokümante. (`xchacha20-poly1305` / `chacha20-poly1305` / `aes-256-gcm` ephemeral RAM anahtarı + AAD bağlama, desteklenmeyen şifreleyici `UnsupportedFeatureError`, umask sınırı `docs/expansion-ii/E2.6-out-of-core-spill.md`'de)
- [x] Hata enjeksiyonu: disk full, izin, bozuk spill, kısmi yazım. (`inject_fail_mode` + tamper/pre-alloc testleri `tests/out_of_core_spill_test.nox`)

### E2.6.2 Harici sort
- [x] Bütçe içinde sorted run'lar, sınırlı FD ile çok yollu merge, ayarlanabilir fan-in, kararlı ordinal; top-k güvenli. (`external_sort_rel`, `external_top_k_rel`, `__atlas_ooc_ord`, `eff_fan_in <= max_open_fds - 1`, sub-batch spill)

### E2.6.3 Partitioned hash aggregation
- [x] Radix/hash partition, skew tespiti, sınırlı özyineleme; aşırı tek partition → sort fallback veya hata. (`external_group_by_rel` salted hash özyinelemesi depth≤3 + `_sort_fold_segments_skew` streaming `PartialAggState` fold; %95 hot-key skew testli)
- [x] Exact vs approximate state politikası; dev veri setinde external algoritma/limitsiz iddia yok. (`exact_policy="exact"` zorunlu; `"approx"` → `UnsupportedFeatureError`)

### E2.6.4 Partitioned join
- [x] Streaming çıktı, satır limiti, spill merge sırası, full-outer eşleşmeyen takibi; sınırsız join sonucu `collect` edilemez ama output kotası altında stream edilir. (`external_join_rel`: `inner/left/right/full/semi/anti`, `_LORD`/`_RORD` deterministik sıra, `BatchSink("memory_collect")` `BudgetExceededError` vs `BatchSink("count_sum_agg")` streaming)

### E2.6.5 Uygunluk ve temizlik
- [x] Katı streaming uygunluk + fallback nedeni; FD tavanı; temp cleanup; iptal regresyonu. (`execute_plan_out_of_core`, `ExecutionProfile.spill_bytes` / `spill_files`, `CancelToken` temizliği `0` artık dizin)
- [x] Dataset: immutable kaynak listesi snapshot'ı, kararlı dosya sırası, değişiklik tespiti (mtime/size/hash), geçici çıktı asla girdi olmaz. (`DatasetSnapshot`, `create_dataset_snapshot` `exclude_dir` koruması, `verify_unchanged()`)

**Kabul (E2.6):**
- [x] Küçük bütçeyle memory vs spill **aynı sonuç**; girdi >2× logical bütçe; mümkünse kaynak > fiziksel RAM stres. (`tests/out_of_core_spill_test.nox` >3× bütçe LLVM/QBE/`--release`/`--strict-spawn-shared` PASS; `benchmarks/expansion_ii/run_e2_6_spill.py` 3.0× bütçe exact checksum parity)
- [x] Disk full/izin/bozulma/iptal'de hedef bozulmaz (desteklenen yerde); olağan hatada artık temp dosya yok; yetim kurtarma ayrı test. (`tests/out_of_core_spill_test.nox` PASS)

---

## FAZ E2.7 — Temporal, window, istatistik toolkit (v1.9)

### E2.7.1 Zaman tipleri
- [x] Date/Datetime/Duration + timezone audit; UTC epoch + timezone tanımlayıcı; offset ≠ zone ID.
- [x] Parse, localization/conversion, takvim offset'leri, DST (`raise/earliest/latest/null/shift` desteklendiği kadar), explicit precision; sabit duration vs takvim interval ayrı.

### E2.7.2 Pencereler
- [x] Satır ve zaman rolling (count/sum/mean/min/max/std/quantile), `min_periods`, `center`, `closed`; range window, partition window, cumulative, lag/lead/shift/diff/pct_change, EWM (adjust, null politikası), rank.
- [x] `group_by_dynamic`/`resample` (floor/ceil), forward/backward fill (limit + grup).
- [x] O(n²) fallback işaretli ve sınırlı; mevcut WindowContext davranışı değişmez.

### E2.7.3 As-of ve zamansal gruplama
- [x] As-of join (backward/forward/nearest, tolerance, exact match, deterministik tie); sorted key doğrulaması.
- [x] Zamansal gruplama, `interpolate` (explicit yöntem).

### E2.7.4 İstatistik
- [x] Ağırlıklı betimsel istatistik, corr/cov (Pearson/Spearman/Kendall; ties + pairwise missing), skew/kurtosis (estimator tanımı), histogram, mode, percentile rank, IQR, `describe`, corr matrisi; **O(p²)/O(n²) kaynak limitleri**.
- [x] Exact quantile yöntemleri (linear/lower/higher/nearest/midpoint); `ddof` integer; yetersiz n → null veya belgeli hata.
- [x] Stabil Neumaier/Welford/Chan, pairwise deterministik merge.
- [x] Approx (`approx_*`: HLL, t-digest/KLL) **yalnız** hata sınırı + seed + merge testinden sonra; exact'in yerine sessizce geçmez.

### E2.7.5 Veri setleri
- [x] Finans (Decimal), enerji/sensör zaman serisi, timezone roundtrip fixture'ları; hassasiyet ve kaynak kısıtları.

**Kabul (E2.7):**
- [x] DST geçişi, artık yıl, negatif epoch, hizasız pencere; decimal exactness; adversarial Welford/Neumaier + bağımsız oracle; rolling vs brute-force (random fixture); iddia edilen yerde sınırlı pencere.

---

## FAZ E2.8 — Dataset, paralel I/O, DB adaptörleri (v1.10)

### E2.8.1 Metin kaynakları
- [x] Columnar batch CSV/TSV/delimited okuyucular (mevcut streaming parser doğruluğunu koru); sınırlı şema çıkarımı veya explicit şema; sonradan uyumsuz satır → hata/permissive sayaç.
- [x] Projection pushdown (yine de çerçeveleme doğrulanır); predicate pushdown yalnız doğru parse edilmiş alanlarda.
- [x] Edge: çok satırlı tırnak, ayraç bayt sınırı, BOM/CRLF, boş satır, UTF-8, duplicate header politikası, baştaki sıfırlı ID, büyük int, null token, bozuk satır, decompression limiti.
- [x] NDJSON: satır başına sınırlı streaming; JSON array yalnız gerçekten artımlıysa; strict/permissive.

### E2.8.2 Dataset
- [x] Glob/bölümlü dizin: sınırlı dosya sayısı, deterministik sıra, kök allowlist, hive partition (explicit parser + tip şeması), traversal reddi.
- [x] Filter/projection pushdown yetenek matrisi; sıkıştırılmış adaptörler + oran limitleri.

### E2.8.3 Sink'ler
- [x] `sink_csv`, `sink_ndjson` batch'li; typed format, explicit null token, spreadsheet-safe opt-in (legacy değişmez), temp + rename, overwrite opt-in, **gerçek canonicalization** ile path kısıtı (symlink-race iddiası yok).
- [x] JSON: NaN/Inf politikası, int64 exact, Decimal string/açık kodlama.
- [x] Multi-part çıktı, güvenli çıktı dizin kuralları; sink öncesi tam collect yok (açık fallback raporlanır).

### E2.8.4 DB adaptörleri (opsiyonel, hosted)
- [x] SQLite/PostgreSQL/MySQL: parametreli değerler, dialect'e göre quoted identifier, explicit transaction/lifetime, cursor yalnız sürücü destekliyorsa.
- [x] Batch yazma + rollback, batch limitleri, sessiz DDL yok; kimlik bilgisi loglanmaz; varsayılan ağ yok.
- [ ] Feather entegrasyonu yalnız pinleme + smoke sonrası. *(Pinlenmemiş, `NOT_RUN` — E2.8 dışı tutuldu.)*

### E2.8.5 Benchmark
- [x] CSV/NDJSON throughput kalibrasyonu + RSS/FD/encoding/hata/decompression limit testleri; zorunlu DB bağımlılığı yok. *(100MB–1GB tam disk stres koşumu yerine 50k–200k Apple M4 `--release` kalibrasyonu çalıştırıldı.)*

**Kabul (E2.8):**
- [x] Direct batch vs legacy sonuç eşitliği (tırnak/CRLF, büyük int, null, baştaki sıfır, chunk sınırı); glob sayısı/path testleri; gerçek DB testleri (varsa) rollback+cleanup; streaming sink RSS ve kaynak bayt sayaçları.

---

## FAZ E2.9 — Arrow columnar interop (v1.11)

> **Politika:** Core pure-Nox kalır. Özel serileştirme "Arrow" diye pazarlanmaz. FFI adaptörü **A2/A4/A5/A11 onayı** gerektirir.

- [x] **E2.9.1** Spec-temelli dtype eşleme (18 düz DType: `Null`, `Bool`, `Int8/16/32/64`, `UInt8/16/32/64`, `Float64`, `Utf8`, `Binary`, `Date32`, `Timestamp`, `Duration`, `Decimal128`, `Categorical` DictionaryBatch + `ArrowNestedBatch` `List`/`Struct`); validity, sliced offset, 8-byte hizalama, little-endian + bit-exact `f64_to_ieee_bits` & `decimal128_to_le16`; desteklenmeyenler (`Float16/32`, `LargeUtf8/Binary/List`, `Union`, `Map`, `Time`, `Interval`, `FixedSize`, non-UTC tz, extension metadata, `isDelta=true`, `BodyCompression`) açıkça `UnsupportedFeatureError`; `arrow_supported_dtypes()` destek matrisi (`df_arrow_ipc.nox`, `df_arrow_io.nox`).
- [x] **E2.9.2** Pure-Nox IPC metadata reader/writer (`df_arrow_ipc.nox` — FlatBuffers V5 `_FbReader`/`_FbBuilder`, zero native deps, `--profile freestanding` + `wasm32-wasi` tam uyumlu; özel format yok).
- [x] **E2.9.3** IPC stream + file, record/dictionary batch, hizalama/padding, FlatBuffers metadata doğrulaması (vtable/offset/length/depth, `ArrowIpcLimits`), `ARROW1` footer+magic, continuation marker (`0xFFFFFFFF`), allocation öncesi şema/vektör uzunluğu doğrulama; bozuk/kesik/aşırı metadata reddi (`FormatError` / `ResourceLimitError`).
- [ ] **E2.9.4** (Opsiyonel, ayrı adaptör — **A2/A4/A5/A11 KAPISINDA KİLİTLİ**) Arrow C Data/C Stream (`ArrowArray`/`ArrowSchema`/`ArrowArrayStream`) onay olmadan uygulanmadı; `noxc sbom .` `"nox:native": "false"` korunuyor.
- [x] **E2.9.5** `PyArrow 26.0.1` ile çift yönlü wire fixture & oracle (`tests/expansion_ii/verify_arrow_pyarrow_oracle.py`), corpus provenance (`tests/expansion_ii/fixtures/arrow_ipc/{MANIFEST.sha256,PROVENANCE.md}`), negatif/fuzz/corrupt testleri (`tests/arrow_ipc_test.nox`), örnek (`examples/arrow_ipc_workflow.nox`), benchmark (`benchmarks/expansion_ii/bench_e2_9_arrow.nox` + `run_e2_9_arrow.py`) ve `docs/expansion-ii/E2.9-arrow-ipc.md`.

**Kabul (E2.9):** Desteklenen alt küme (18 düz DType + `Categorical` + `ArrowNestedBatch` `List`/`Struct`, sıkıştırmasız V5 File/Stream) `PyArrow 26.0.1` ile çift yönlü wire uyumludur; `arrow_supported_dtypes()` ve `E2.9-arrow-ipc.md` sınırları dürüstçe raporlar (`E2.9.4` C Data FFI A2/A4/A5/A11 kapısında kapsam dışı, tam Arrow paritesi iddia edilmez); core 100% pure-Nox (`--profile freestanding`, `wasm32-wasi`, QBE, `--strict-spawn-shared`).

---

## FAZ E2.10 — Parquet + pushdown (v1.12)

- [x] **E2.10.1** Metadata şeması, footer, **sınırlı Thrift Compact** reader/writer (`df_parquet.nox`), `PAR1` magic + footer uzunluğu (`ParquetLimits`), `PARE` şifreli dosya reddi, row group/column chunk/page header boyut-offset doğrulaması; `ParquetBatchReader` row-group streaming.
- [x] **E2.10.2** `PLAIN` + `RLE`/`BIT_PACKED` + `DICTIONARY_PAGE` (`RLE_DICTIONARY`/`PLAIN_DICTIONARY`), null definition levels (`<=1`), düz nullable tipler; sıkıştırma matrisi (`UNCOMPRESSED` + saf-Nox `SNAPPY` + hosted `GZIP`/`ZSTD` `ParquetExtCodec`; `BROTLI`/`LZ4`/`LZO` açık `UnsupportedFeatureError`); signed/unsigned ayrımı; `INT96` açıkça `UnsupportedFeatureError`.
- [x] **E2.10.3** Writer: row group/page boyutu (`ParquetWriteOptions`), **NaN-güvenli** `min_value`/`max_value`/`null_count` istatistikleri (NaN/all-null'da min/max atlanır), geçerli footer, atomik sink (`write_parquet`/`sink_parquet`), kararlı metadata.
- [x] **E2.10.4** `scan_parquet`/`sink_parquet`, projection pushdown + **muhafazakâr NaN-güvenli row-group pruning** (`row_groups_total`/`row_groups_read`/`row_groups_pruned`/`columns_decoded`), `df_dataset.nox` `format="parquet"` Hive partition pruning entegrasyonu.
- [x] **E2.10.5** `DataPage` V2 okuma desteği; `DELTA_*` / `BYTE_STREAM_SPLIT` / nested `max_rep_level > 0` (`List`/`Struct`/`Map`) / `Float32` için net `UnsupportedFeatureError` (**sessiz decode yok**).

**Kabul (E2.10):** `PyArrow 26.0.1` (Apache-2.0) + `DuckDB 2.0.1` (MIT) 2 bağımsız üretici corpus'u ile çift yönlü wire uyumluluğu test edildi (`tests/expansion_ii/verify_parquet_oracle.py`); düz nullable primitive/text/date/timestamp/decimal alt kümesi + `NaN`-güvenli pruning (`6.56×` hızlanma) ve bozuk dosya sınır hataları doğrulandı; nested/exotic codec'ler açıkça `UnsupportedFeatureError` üretir (**evrensel Parquet iddiası yok**).

---

## FAZ E2.11 — SQL frontend (v1.13)

> SQL, aynı typed expression + lazy motorun **frontend'idir**; ikinci executor değil. `eval`/shell/Python/gömülü DuckDB yok. `sql_adapter.nox` DDL/insert üretici rolünü korur.

- [x] **E2.11.1** Tokenizer (`df_sql_ast.nox`: quoted identifier, kaçışlı string, sayı, `--`/`/* */` yorum, `?`/`$1`/`:name` placeholder, operatör) + recursive-descent parser AST (sınırlı derinlik/token `SqlLimits`, `line`/`col` span'li deterministik `SqlError`); dialect `atlas_sql_v1`; varsayılan **tek, salt-okunur** statement; `SqlRegistry` (`df_sql.nox`); `docs/expansion-ii/E2.11-sql-frontend.md` dialect dokümanı.
- [x] **E2.11.2** `SELECT`/alias, `FROM` (kayıtlı tablo/derived subquery), `WHERE`, `GROUP BY`, `HAVING`, `ORDER BY` (`NULLS FIRST/LAST`), `LIMIT`/`OFFSET`, `DISTINCT`, `CASE`, `IS [NOT] NULL`, `IN`, `BETWEEN`, `LIKE`/`ILIKE`, `CAST`, skaler/aggregate fonksiyonlar, **typed `SqlParam` parametreler**; SQL NULL 3VL (`x = NULL`, `NOT IN (1, NULL)`, 0-satır `COUNT(*)=0`); `LogicalPlan`'a çeviri (string'den üretilmiş yürütülebilir Nox **yok**).
- [x] **E2.11.3** `INNER`/`LEFT`/`RIGHT`/`FULL`/`CROSS` JOIN, `SEMI`/`ANTI` (`IN`/`NOT IN` alt sorgu), `UNION ALL`/`DISTINCT`, non-recursive `WITH` CTE, window `OVER` (`ROW_NUMBER`/`RANK`/`DENSE_RANK`/`LAG`/`LEAD`/`SUM`). **Reddedilenler:** dinamik SQL, correlated subquery, `WITH RECURSIVE`, transaction/DDL/DML, dosya/ağ/`eval` fonksiyonları, `;` zincirleri / yorum hileleri.
- [x] **E2.11.4** `SQLContext.execute(sql, params, named_params, exec_opts, limits, cancel_token)` (`df_sql_host.nox`, string substitution yok), `explain` + optimizer yeniden kullanımı, `atlas sql` CLI (`main.nox` + `run_sql_cli` salt-okunur `--table name=path` + `--root-dir`, keyfi dosya okuma yok); kayıtlı kaynak snapshot sahipliği (`plan_from_rel`).
- [x] **E2.11.5** `SQLite` & `DuckDB 2.0.1` ile 12 sorguluk diferansiyel oracle (`tests/expansion_ii/verify_sql_oracle.py`), SQLi fuzz, akıcı `LazyFrame` API ile plan/çıktı eşitliği (`tests/sql_ctx_test.nox`, `bench_e2_11_sql.nox`), sorgu limitleri + `CancelToken` iptal; `SqlError` (`errors.nox`).

**Kabul (E2.11):** Eşdeğer fluent sorgu = SQL sorgusu (`0.610 ms` vs `0.642 ms`, birebir checksum); SQL NULL 3VL uç durumları, belirsiz kolon ve parametre testleri geçti; yetkisiz statement/dosya erken reddi (`SqlError`); shell/eval yok; optimizer yeniden kullanımı ve `SQLite`/`DuckDB 2.0.1` oracle doğrulandı; dialect kapsamı dokümante.

---

## FAZ E2.12 — Pandas ergonomisi, interop, analitik uzantılar (v1.14)

- [x] **E2.12.1** Opsiyonel immutable `Index`/`MultiIndex` (`df_index.nox`), `reindex`, `align_indexed` (`outer`/`inner`/`left`/`exact`), etiket vs konumsal seçim (`IndexedFrame.loc`/`loc_many`/`loc_slice` kapsayıcı vs `iloc`/`iloc_slice` yarı-açık), `dup_policy` (`all`/`first`/`last`/`error`), null/sıralama takibi, `indexed_from_rel` / `.to_rel()`. Çekirdek konumsaldır; implicit index yok.
- [x] **E2.12.2** Feature engineering (`df_features.nox`): `one_hot_encode_rel` (`handle_unknown="ignore"|"error"`), `series_cut`/`series_qcut` (`duplicates="error"|"drop"`), `rel_lag_features`, `series_clean_strings`, ve `train_test_split_rel` (deterministik SplitMix64, `group_col` zero-leakage, `time_col` kronolojik). Model eğitimi runtime bağımlılığı yok.
- [x] **E2.12.3** `group_apply_rel` (trusted sınırlı callback, `max_groups`), histogram/bar/line/scatter chart-ready JSON (`chart_*_json`, GUI/telemetri yok); `DenseMatrix` ve Householder QR `ols_fit` / `ols_fit_rel` / `ols_predict` (`df_analytics.nox`, rank-deficiency `AggregationError`, `NumPy lstsq` oracle).
- [x] **E2.12.4** Ayrı opsiyonel `adapters/ecosystem_interop.nox` (core/facade import etmez): XSS-kaçışlı `rel_to_safe_html_table`, `rel_to_markdown_table`, ham veri/sorgu sızdırmayan `rel_to_telemetry_summary_json`, ve pinlenmemiş dış paketler için dürüst `ecosystem_adapter_status()` (`NOT_PINNED_IN_NOX_JSON`; doğrulanmamış paket API iddiası yok).
- [x] **E2.12.5** Eski Table → yeni API, Pandas/Polars cookbook göç rehberi ([docs/expansion-ii/E2.12-ergonomics-cookbook.md](docs/expansion-ii/E2.12-ergonomics-cookbook.md)) ve çalışan örnek ([examples/ergonomics_analytics_workflow.nox](examples/ergonomics_analytics_workflow.nox)). XLSX **A11 kapısı nedeniyle kapsam dışı (`GATED_ON_A11`)**.

**Kabul (E2.12):** `Index`/`MultiIndex`/`align`/`reindex` politika testleri geçti ve legacy `Table` etkilenmedi (`tests/ergonomics_analytics_test.nox`); örnekler derlenip çalıştı; `ols_fit` `NumPy` oracle'ını geçti; adaptörler core import'unu kirletmez ve pinlenmemiş paketler için sahte API iddiası yapılmaz.

---

## FAZ E2.13 — Optimizasyon, çapraz platform olgunluğu, 2.0 RC

- [x] **E2.13.1** Tüm büyük iş yüklerini profille; typed kernel, sparse/dense mask, chunk boyutu, hash tablosu, fused scan, spill batching, allocation reuse optimizasyonu. Unsafe hız hilesi yok; SIMD yalnız CPU/ABI/doğruluk kapısı sonrası (A5). *(Unified RC benchmark `bench_e2_13_rc.nox` ile ölçüldü; native SIMD A5 kapısında kilitli.)*
- [x] **E2.13.2** Baseline vs yeni motor ve Pandas/Polars matrisi (§17): kaybedilen durumlar, kazançlar, tepe bellek; platform/worker varsayılan ayarı; şişirilmiş karşılaştırma yok; **her kayıp raporlanır**. *(`benchmarks/expansion_ii/run_e2_13_peer_matrix.py` + `e2_13_peer_matrix.{json,csv,sha256}`: Polars 2.2.0 & Pandas 3.1.2 ile tüm kazanç ve kayıplar dürüstçe raporlandı.)*
- [x] **E2.13.3** Uzun fuzz/stres/ASAN-benzeri tanılama (desteklenen yerde), kaynak sızıntısı + worker hata testleri, supply-chain/dil denetimi, güvenlik incelemesi. *(`tests/rc_stress_security_test.nox` + `docs/expansion-ii/E2.13-security-threat-model.md` + `noxc sbom .` `"nox:native": "false"`.)*
- [x] **E2.13.4** WASM/browser/mobile alt kümesi ve native hedef matrisi (gizli native bağımlılık yok; deneysel/compile-only açıkça işaretli); opsiyonel FFI yolları lisans/ABI çapraz testi. *(`.github/workflows/ci.yml` + `E2.13-release-readiness-2.0-rc.md` cross-platform matrisi; Linux/Windows `CI_MATRIX_DEFINED`, Mobile `NOT_RUN`, FFI `GATED_ON_A2_A4_A5_A11`.)*
- [x] **E2.13.5** SemVer kararı, API freeze/compat snapshot, CHANGELOG, doküman/örnekler, tekrar üretilebilir manifest/lock, release artefaktları ve temiz tüketici smoke; kalan `BLOCKED` kayıtları sahibiyle gözden geçirme. *(`project/api-freeze-2.0-rc.md`, `docs/expansion-ii/E2.13-release-readiness-2.0-rc.md`; `nox.json` `1.2.0`'da bırakıldı — A7 maintainer onayı bekleniyor.)*

**Kabul (E2.13):** §6 (aşağıda) kontrol listesindeki tüm zorunlu kapılar; çözülmemiş kritik doğruluk/güvenlik kusuru yok; tam kapsam+benchmark+risk raporları (bilinmeyenler görünür); ölçülmüş çekirdek performans hedefleri veya onaylı istisnalar; gerekli Arrow/Parquet/lazy/out-of-core alt kümesi yoksa **stabil sürüm iddiası yok**; **açık onay olmadan otomatik publish yok (A7)**.

---

## FAZ E2.14 — Post-2.0 (ayrı onay; zorunlu değil)

- [ ] Ek Parquet kodlamaları / Arrow uzantıları, uzak object store (SSRF/kimlik bilgisi/sınırlı retry), memory-mapped IO/zero-copy, adaptif optimizer istatistikleri, gerçek SIMD kernel'leri, ek bilimsel istatistik/matris, zengin SQL, XLSX/ODS, WASM/mobile genişletme, dağıtık yürütme keşfi.
- [ ] GPU/distributed/ML/ABI uzantıları **ayrı tasarım + fizibilite kapısı**; sahte feature flag yok. Güvenlik yamaları ve branch uyumluluğu sürdürülür.

---

## 4. Çapraz izler (tüm fazlar boyunca)

### X-SEC — Güvenlik ve kaynak limitleri (AGENTS §15)
- [ ] Tehdit modeli dokümanı (güvenilmeyen dosya/ifade/SQL, sıkıştırılmış veri, bozuk şema/offset, FS yarışları, dev join, yüksek kardinalite, Unicode, eşzamanlılık, supply-chain). Güvenilir UDF **sandbox'lanmaz** (belgelenir).
- [ ] Limit seti (okuma/allocation **öncesi**): max dosya bayt, açılmış bayt, sıkıştırma oranı, satır, sütun, hücre, string bayt, şema metadata, sözlük girdisi, iç içelik, AST node, sort key, join çıktı satırı, grup sayısı, temp dosya, açık FD, thread, süre. Varsayılanlar bounded + ölçülmüş overhead; **sınır ve sınır+1 testi**; `n*m` öncesi checked multiply.
- [ ] Geçersiz magic/uzunluk/offset/overflow/özyineleme/desteklenmeyen codec/duplicate alan reddi; arşiv path kaçışı + symlink/reparse traversal reddi; güvenilmeyen URI kaynağı varsayılan yok.
- [ ] CSV spreadsheet injection güvenli modu (kontrol önekleri dahil), ham roundtrip varsayılan değişmez; SQL injection testleri (parametre, yorum/noktalı virgül, quoted identifier, kötü niyetli ad, yetkisiz tablo); ifade string'inden Nox kodu **yok**.
- [ ] İptal/timeout/worker hatası/disk full/OOM tahmini/bozuk spill/kısmi yazım/DB yarı-batch: cleanup + fail closed; "race-free overwrite / secure erase" yanlış iddiası yok; spill gizlilik notu.
- [ ] `nox.lock` tekrar üretilebilirliği, pinli compiler/bağımlılık, SBOM (`noxc sbom .`), lisans denetimi, checksum/imza (mevcutsa); repo/loglarda sır yok, fixture'larda yalnız sentetik veri; SECURITY.md güncel.

### X-DOC — Dokümantasyon
- [ ] Her faz için `docs/expansion-ii/<faz>.md`; API referansı; hata kodu/sınıf tablosu; hedef/platform matrisi; benchmark tekrar üretim rehberi.
- [ ] Çalışan örnekler **derlenip gerçek çıktı doğrulanır**; sözde-kod açıkça etiketli.
- [ ] İngilizce zorunlu, mümkünse Türkçe; semantik farklar (Pandas/Polars) açık.

### X-CI — CI kuralları (AGENTS §16.2)
- [ ] Hızlı kapı: unit/regresyon/küçük diferansiyel/strict lint. Zamanlanmış kapı: büyük+uzun perf, OOM/spill, fuzz, cross-format corpus, canary.
- [ ] Doğrulanan komutlar: `noxc version`, `noxc check [--strict-spawn-shared]` (atlas, atlas_fast, main + yeni modüller), `noxc test`, `noxc sbom .`.
- [ ] Compiler artefaktı pinli (sürüm/SHA); ayrıca pinli "latest stable" canary; **sessiz otomatik yükseltme yok**.
- [ ] macOS/Linux/Windows native işler; ARM iddiası yalnız ARM runner'dan; zorunlu kapıda `continue-on-error` yok.
- [ ] Test/özellik/backend/mimari matrisi yayını (pass/fail/not run/compile-only).
- [ ] Temiz tüketici paketi smoke (`requires[{alias,repo,ref}]`, `nox.lock`, eski + yeni import).
- [ ] Format kontrolü yalnızca geçici kopyada; ilgisiz PR'da repo-geneli reformat yok.

### X-PERF — Performans programı (AGENTS §17)
Eşikler **mühendislik hedefidir**, ölçülmüş skor değil. E2.0'da kalibre edilir.

| İş yükü | Boyut/varyant | Başlangıç başarı kriteri (ölçümden sonra kesinleşir) |
| :--- | :--- | :--- |
| Numeric sum/filter/project | 10k–10M; 1/10/100 sütun | legacy medyanına göre ≥2× (seçili hotspot), aynı sonuç |
| Frame belleği | 1M satır, 5 numeric, 0/10/90% null | logical buffer ≈ dtype bayt + bitmap; mümkünse tepe RSS ≤0.5× legacy |
| GroupBy | 10/1k/50k/1M grup; skew, çoklu agg | quadratic patlama yok; seçili fused iş yüklerinde ≥2× legacy |
| Join | küçük-büyük, eşit, skew, 1:1/1:M/M:M | doğru K; preflight/bütçe; seçili ≥2× legacy |
| CSV/NDJSON/Parquet | 10MB–10GB | gerçek MB/s; projection/pruning sonuçları; sabit şemada ~lineer |
| Lazy sorgu | scan+filter+proj+group+sort+limit | pushdown dostu sorguda unoptimized'a göre ≥1.5× |
| Paralel | 1/2/4/8 worker | numeric-ağır iş yükünde 4 worker ≥2× (donanım elveriyorsa); küçük veride regresyon ≤%10 |
| Out-of-core | kaynak >2× logical bütçe (+ mümkünse >RAM) | tam streaming sink veya sınırlı spill; exact; tepe RSS+spill bayt raporu |
| Peer karşılaştırma | pinli Polars/Pandas, eşit thread | oranlar ölçülür; 2.0 hedefi: seçili çekirdek iş yüklerinde Polars medyanının 2× içinde; **her kayıp raporlanır** |

- [ ] Protokol: ≥2 warmup, ≥7 ölçüm, median/p95/min/max, dış RSS, logical bayt, allocation sayısı (ölçülebiliyorsa), decoded satır/sütun/bayt, spill bayt, wall vs CPU, cold/warm; IO ve compute ayrı + uçtan uca; derleme süresi gizlenmez; checksum zamanlamadan önce; en iyi koşu seçimi yok.
- [ ] Mevcut çekirdek benchmark'ında regresyon ≤%10 (gürültü/güven analizi sonrası; aksi belgelenmiş onaylı takas).
- [ ] "Polars seviyesinde hız" ifadesi temsilî ölçüm olmadan **yasak**.

### X-COMPAT — Geriye uyumluluk
- [ ] v1.2-eşdeğeri public API'yi import edip `Table.rows`, `Cell`, eski `Expr`, CSV + JSON roundtrip, eski `WindowContext` ve hata sınıflarını koşan **compat fixture**.
- [ ] `Table`/`Cell`/`Expr` alan ve semantiği değişmez; `Table.rows` yeni storage'a **alias edilmez**; yeni API ayrı isim alanı; dönüşüm explicit.
- [ ] Yeni facade isimleri için çakışma kontrolü (gerekirse `atlas.frame`, `atlas.query` namespace).

---

## 5. Test stratejisi kontrol listesi (AGENTS §16.1)

- [ ] **Unit:** her dtype/operatör, shape hataları, null/NaN/Inf, int extremleri, iç içe offset, bitmap padding, memory tracker reserve/release, endian, alignment, UTF-8, locale, timezone.
- [ ] **Property:** Table↔DataFrame (lossless), chunk/append/slice/rechunk eşdeğerliği vs scalar, hash-eşit ⇒ compare-eşit, concat birleşme, join cardinality, partition'lar arası group merge, deterministik sort, optimizer plan eşdeğerliği. Seed saklanır; minimize repro commit edilir (`nox.property`).
- [ ] **Differential:** pinli Pandas/Polars ve bağımsız scalar model; hizalı mod/dtype; şema, null mask, exact int/Decimal/string, satır sayısı, sıra/tie, float toleransı + NaN/Inf işareti; bilinçli sapma listesi; Python yalnız dev.
- [ ] **Backend/platform:** QBE/LLVM yeni modüllere genişletilir; 1/2/4/8 worker; tekrarlı eşzamanlı/iç içe sorgu; kuyruk doluyken iptal, worker hatası, deadline, tutulan rezervasyon, spill cleanup, deterministik grup sırası.
- [ ] **Format interop:** PyArrow/Polars/Pandas ile Arrow IPC + Parquet iki yön; kötü niyetli metadata, max sınırlar, her yapısal sınırda kesik dosya, compression bomb, offset overflow, desteklenmeyen kodlama net hata. Corpus: provenance+lisans+sha256+format sürümü.
- [ ] **Integration:** scan→optimize→streaming/spill→sink→read, eager vs lazy eşitliği; dosya izinleri, mevcut hedef, Unicode path, symlink, disk hataları; yerel gerçek DB; ağ testleri izole/varsayılan kapalı; uçtan uca iş akışları (satış, Decimal finans, DST zaman serisi, yüksek kardinalite join, arşiv ingest, dataset analitiği, SQL join).
- [ ] **Fuzz:** ifade AST, SQL parser, CSV tırnak/chunk sınırı, NDJSON, Arrow FlatBuffers, Parquet Thrift/page, iç spill okuyucu; CPU/bellek/süre sınırlı harness; her crash repro'lanır; hız için doğrulama zayıflatılmaz.
- [ ] **Resource:** sabit batch/state ile satır büyürken bellek ölçeklenmesi; yüksek kardinalite → spill/hata; temp dosya/FD sızıntısı ve RSS kontrolü (tekrarlı sorgu, iptal, iç içe task).

---

## 6. Stabil sürüm kabul listesi (AGENTS §19)

- [ ] Orijinal Atlas API'leri değişmedi (veya major onaylı + göç planı); mevcut suite zayıflatılmadan geçiyor.
- [ ] Pure-Nox columnar çekirdek, bağımsız Series/DataFrame, dtype registry, null bitmap, numeric/text/Decimal/temporal, chunk'lar, typed expression; **per-cell numeric hot path yok**.
- [ ] Join/groupby/reshape/window/time-series/istatistik kapsamı test+doküman; exact int/Decimal güvenilirliği; bilinçli semantik farklar açık.
- [ ] Lazy planner, explain/profile, güvenli optimizer kuralları ve optimized/unoptimized diferansiyel suite; optimizer tahmin yürütmesi yok.
- [ ] Sınırlı streaming motoru, backpressure, parallel/serial eşdeğerliği, iptal, disk spill, harici sort/partitioned group/join, gerçek kaynak raporları.
- [ ] CSV/NDJSON/dataset scan/sink, Arrow IPC ve Parquet zorunlu alt kümeleri bağımsız doğrulanmış; desteklenmeyenler şeffaf, sessiz coercion yok.
- [ ] Salt-okunur SQL alt kümesi (aynı motor), explicit Index align API, ergonomi + göç cookbook; opsiyonel adaptörler ayrı.
- [ ] CI zorunlu native OS matrisi + backend kapsamı + strict-spawn-shared + hedef yetenekleri + sürümlü referans fixture'lar; sahte "passing" etiketi yok.
- [ ] Güvenlik incelemesi, fuzz corpus, bozuk girdi limitleri, crash/cleanup, yarış ve kaynak testleri; kritik giderilmemiş kusur yok.
- [ ] Performans hedefleri (legacy ve peer) ham loglarla ölçüldü; RSS ve logical bellek ayrı; tüm yavaş durumlar/sapmalar açıklandı; tam Pandas/Polars paritesi iddia edilmedi.
- [ ] Public docs, çalışan örnekler, `api-coverage.csv`, hata ve hedef matrisleri, benchmark tekrar üretim rehberi, release notları, SBOM/checksum/lock, temiz tüketici smoke.
- [ ] **Maintainer son yayını açıkça yetkilendirdi.**

---

## 7. Risk kaydı (başlangıç; E2.0.6'da genişletilir)

| ID | Risk | Olasılık | Etki | Azaltma | Sahip |
| :--- | :--- | :---: | :---: | :--- | :--- |
| R1 | Nox'ta generics/heterojen container/byte-packed list yetersiz → columnar storage tasarımı kısıtlı | Orta | Yüksek | E2.0 P-STORAGE/P-TYPES probe'ları; `IntSeries/FloatSeries/StringSeries` fallback; nox-lang issue önerisi (A9) | E2.0 |
| R2 | Liste alias/büyüme bayatlaması (D1.2) → sessiz veri bozulması | Orta | Yüksek | Owner-tek builder, geri-yazma deseni, alias mutasyon testleri | E2.1 |
| R3 | `parallel_exec` clone maliyeti paralel kazancı yer | Yüksek | Orta | Klon maliyeti ölçümü, eşik kalibrasyonu, serial fallback | E2.5 |
| R4 | QBE'de paralel/atomik farkları | Orta | Orta | Backend probe, açık serial fallback, gerçek backend raporu | E2.5 |
| R5 | Arrow/Parquet pure-Nox karmaşıklığı (FlatBuffers/Thrift/codec) takvimi aşar | Yüksek | Yüksek | Alt küme matrisi, ADR, opsiyonel onaylı FFI (A2/A4), şeffaf gating | E2.9–E2.10 |
| R6 | Snappy/Zstd saf uygulama eksikliği | Orta | Orta | Doğrulanmış saf uygulama / adaptör / `unsupported` | E2.10 |
| R7 | Optimizer yanlış yeniden yazımı → sessiz yanlış sonuç | Orta | Çok yüksek | Yasaklı rewrite listesi, ≥1000 seed diferansiyel, negatif testler | E2.4 |
| R8 | Spill'de gizli veri sızıntısı / yetim temp | Orta | Yüksek | Özel dizin, fail-closed şifreleme, cleanup testleri, spill'i yasaklama politikası | E2.6 |
| R9 | Performans hedefleri gerçekçi değil | Orta | Orta | E2.0 kalibrasyonu, A10 onaylı eşik değişimi, kayıplar raporlanır | X-PERF |
| R10 | Windows/ARM kapsama iddiası kanıtsız | Orta | Orta | Gerçek runner şartı, compile-only etiketi | X-CI |
| R11 | Legacy davranış bozulması (Table/Expr/Window) | Düşük | Çok yüksek | X-COMPAT fixture, her faz G3 | Tümü |
| R12 | Kapsam şişmesi (Pandas/Polars tam paritesi beklentisi) | Yüksek | Orta | Kapsam-dışı listesi, `api-coverage.csv`, dürüst pazarlama | Tümü |
| R13 | Eski doküman–gerçeklik tutarsızlığı | Yüksek | Düşük | E2.0.3 mismatch listesi (`project/public-api-inventory-v1.2.md`); stabil davranış sessizce değişmez | E2.0 |
| R14 | Core'a farkında olmadan native import sızar | Düşük | Yüksek | Native-import-yok testi, `atlas_core`/`wasm32-wasi` + `--profile freestanding` kapısı (`ADR-007`) | X-CI |
| R15 | `nox.path.safe_join` eksik parent dizinde `PathError` verir (`P-FILES` bulgusu) | Orta | Orta | Spill/write hedeflerinde önce kök içinde izinli parent dizini oluştur (`ADR-005`) | E2.6 / E2.8 |
| R16 | `atlas.nox` facade `archive.nox` (`nox.zstd`) ve `parallel_exec.nox` (`nox.thread`) yüzünden `wasm32-wasi`/`freestanding` derlemesini blokluyor | Yüksek | Yüksek | Columnar core'u (`atlas_core` / `df_*`) `nox.zstd`/`nox.thread`/`atlas_fast`'ten izole et (`ADR-007`) | E2.1 |
| R17 | `nox.binary` sınıfında `f32`/`f64` okuma/yazma yok (`P-FORMATS`) + `nox.thread.start(fn, list[int])` `--release` codegen hatası (`P-CONC`) | Yüksek | Orta | IEEE-754 bit codec'i (`nox.wasm.f64_bits`/saf yardımcı) ve `TaskGroup`/dizin dilimli worker paketleri (`ADR-004`, `ADR-006`) | E2.5 / E2.9 |

---

## 8. Her görev sonu rapor şablonu (AGENTS §20)

```text
Phase / task ID:
Summary and changed files:
Design decision / ADR:
Commands actually executed (compiler version, backend, OS):
Pass / fail / not run and exit codes:
New tests / fixtures and regression coverage:
Benchmark raw path, baseline and result (or N/A):
API / behavior / compatibility impact:
Security / resource implications:
Limitations, blockers, remaining risks:
Next small task:
```

---

## 9. İlk görev (AGENTS §20)

**Yalnız E2.0 — tam baseline audit.** Sıra:
1. [x] E2.0.1 sürüm/toolchain kaydı + eski AGENTS'ı sakla.
2. [x] E2.0.2 `project/expansion-ii-status.md`, `project/api-coverage.csv`, `project/capability-audit.md`, `docs/adr/`.
3. [x] E2.0.4 noxc probe'ları + tüm legacy test/benchmark gerçek koşumu (`P-MOBILE` `NOT_RUN`, peer karşılaştırma `unavailable`).
4. [x] E2.0.3 API envanteri + tutarsızlık listesi.
5. [x] E2.0.5 baseline benchmark + harness.
6. [x] E2.0.6/7 ADR'ler + küçük columnar feasibility kodu.

**Her şeyi tek commit ile yeniden yazma. Kaydedilmiş gerçek baseline olmadan E2.1'e geçme.**

> **Pusula:** Değer, NOX'un statik ve native karakterini koruyarak doğru, güvenilir, bellek-bütçeli analitik hesaplamaları kolaylaştırmaktır. Polars/Pandas ismi yerine karşılaştırılabilir kullanım akışları ve ölçülmüş sonuçlar sun. Her release gerçek, test edilebilir, dürüst ve geriye uyumlu olsun.
