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
| **E2.0** | Audit, baseline, compat freeze, ADR, feasibility | — (kod yok) | — | `[ ]` |
| **E2.1** | Columnar storage, `Series`, `FrameSchema` | v1.3 | E2.0 | `[ ]` |
| **E2.2** | Vektörel kernel + typed Expression DSL | v1.4 | E2.1 | `[ ]` |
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
- [ ] HEAD SHA, `v1.2.0` tag, `noxc version`, mimari/OS, working-tree durumu kaydet.
- [ ] Eski `AGENTS.md`'yi `docs/agents/atlas-expansion-i.md` altında **değiştirmeden** sakla (kök dosya değişimi A8 onayına tabi; Git geçmişinden doğrula).
- [ ] Mevcut release notları/CHANGELOG arşivle.
- [ ] `ATLAS_EXPANSION_AGENTS.md` ve bu TODO'yu `docs/agents/` altında versiyonla.

### E2.0.2 Durum ve takip dosyaları
- [ ] `project/expansion-ii-status.md`: faz, görev ID, durum (`TODO/IN_PROGRESS/BLOCKED/DONE`), test kanıtı, benchmark, commit, kalan risk, takip görevi.
- [ ] `project/capability-audit.md` (probe sonuçları).
- [ ] `project/api-coverage.csv` — kolonlar: `domain,feature,reference,atlas_api,status,scope,semantics_diff,test_id,benchmark_id,phase,notes`; durumlar `existing_verified|planned|partial|verified|unsupported`.
- [ ] `docs/adr/` dizini + ADR şablonu.
- [ ] Domain bazlı kapsam ölçümü: DataFrame/Series, dtype, index/alignment, missing, expressions, joins, groupby, windows, temporal, reshape, I/O, lazy/optimizer, streaming, SQL, statistics, interoperability, parallel, platform.

### E2.0.3 Public API envanteri
- [ ] `__all__`, facade export'ları, constructor'lar ve **mutable alanlar** (`Table.rows`) envanteri.
- [ ] Legacy semantik tablosu (null/NaN/overflow/sort/hash/join/window) + ilgili test eşlemesi.
- [ ] Doküman–gerçeklik tutarsızlık listesi (eski docs Decimal/DateTime/JSON'dan geride olabilir; **stabil davranış sessizce değişmez**).
- [ ] `api-coverage.csv`'yi **mevcut** özelliklerle `existing_verified` olarak doldur (var olanı yeniden planlama).
- [ ] Yeni isim çakışması kontrolü: `Expression` vs `Expr`, `col`, `Series`, `scan_*`, `DataFrame` mevcut facade ile.

### E2.0.4 Compiler / platform probe süiti (AGENTS §14.1)
Her probe: minimal `.nox` repro + `noxc version` + backend + hedef + komut + beklenen/gerçek. Pinli baseline `noxc 2.2.38` **ve** ayrıca pinli yeni stabil sürüm (repo head değil).

- [ ] **P-TYPES** enum veri varyantları, match, generics, protocols, `__all__`, type alias, `:=`, optional narrowing, exception chaining.
- [ ] **P-STORAGE** typed primitive `list[int]/list[float]`, byte-packed fixed-width liste, `Buffer`/`nox.binary`/`nox.mem` API, **list alias/growth/clone** (D1.2), `str` byte offset, immutable erişim.
- [ ] **P-MATH** int wrap / fixed-width trap, NaN/Inf, Decimal işlemleri, epoch/timezone sınırları.
- [ ] **P-CONC** `spawn`/`await`, thread channels, bounded queue, `--strict-spawn-shared`, reentrant/multi-query, LLVM/QBE farkı.
- [ ] **P-FILES** streaming chunk read/write, temp dir, `nox.path.safe_join`, symlink, atomic rename, FD cleanup, file seek.
- [ ] **P-FORMATS** `nox.json.pos_*`, binary reader, compression codec'leri, `noxclibs` varlığı.
- [ ] **P-TIMERS** monotonic clock, cancellation, deadline, sleep/yield.
- [ ] **P-NATIVE** FFI/NAPI/NNI sınırları, C Data layout + callback lifetime, hedef kısıtları.
- [ ] **P-WASM** `wasm32-wasi`/freestanding import & capability matrisi.
- [ ] **P-MOBILE** iOS simulator / Android emulator çekirdek modül desteği.
- [ ] **P-SIMD** LLVM auto-vectorization IR/asm kanıtı veya stabil intrinsics; scalar eşdeğerlik.
- [ ] Bağımlılık/lisans denetimi; `noxc sbom .` çıktısının arşivi.
- [ ] Legacy test + `atlas_fast` smoke **gerçek koşum** (loglu).
- [ ] Mevcut CI'ın gerçek platform kapsamının çıkarılması (hangi OS/mimari gerçekten koşuyor).

### E2.0.5 Baseline benchmark ve harness
- [ ] Pinli Pandas/Polars sürümleriyle karşılaştırma harness (Python **yalnız dev/oracle**; ürün Python gerektirmez).
- [ ] Baseline iş yükleri: numeric sum/filter/project, groupby, window, CSV, JSON, parallel, RSS.
- [ ] Protokol: ≥2 warmup, ≥7 ölçüm, median/p95/min/max, dış OS RSS ölçümü, logical bytes ayrı, cold/warm ayrı, derleme süresi ayrı, checksum doğrulaması **zamanlamadan önce**.
- [ ] Ortam kaydı: donanım, OS, RAM, CPU, güç modu, compiler/backend bayrakları, peer sürümleri, thread sayısı, seed, veri boyut/şekil/null oranı, cache durumu.
- [ ] Ham CSV/JSON raporları + imzalı manifest; ölçülemeyen metrik "unavailable" (0 değil).
- [ ] **Eşikleri (§17) sabit donanımda kalibre et** — değişiklik A10 onayı.
- [ ] Kararlı sonuç fixture'larını dondur.

### E2.0.6 ADR'ler
- [ ] ADR-001 `DataFrame` vs `Table` ayrımı ve dönüşüm sözleşmesi (deep snapshot/copy).
- [ ] ADR-002 dtype/nullable semantiği; `Null != NaN`; physical vs logical type.
- [ ] ADR-003 sahiplik/immutability/alias modeli (`Table.rows` mutable → alias yok).
- [ ] ADR-004 scheduler arayüzü ve paylaşımsız paket modeli (clone maliyeti ölçülür).
- [ ] ADR-005 varsayılan bellek bütçesi ve `ExecutionOptions` varsayılanları.
- [ ] ADR-006 Arrow/Parquet politikası (pure-Nox vs opsiyonel FFI) — **A2/A4 onayı gerekir**.
- [ ] ADR-007 modül/paket yerleşimi (nested import izni yoksa flat konvansiyon + çakışma önleme).
- [ ] ADR-008 sürüm treni ve milestone'lar.
- [ ] Roadmap + risk register güncelle.

### E2.0.7 Küçük feasibility kodu
- [ ] Typed array + validity bitmap + builder için küçük derlenebilir prototip (LLVM+QBE).
- [ ] Üretilmiş kod commit edilecekse **deterministik generator + checksum** da commit.

**Kabul (E2.0):**
- [ ] Mevcut testlerin gerçek loglu sonuçları; blok varsa repro + çözüm planı.
- [ ] ≥1 baseline: numeric, groupby, window, CSV, JSON, parallel, RSS.
- [ ] Tüm public API snapshot'ı; noxc yetenekleri açıkça kayıtlı.
- [ ] **Hiçbir yeni API başarı iddiası yok.**

---

## FAZ E2.1 — Columnar storage, Series, schema (v1.3)

### E2.1.1 `DType`, `FrameSchema`, bitmap, byte/offset yardımcıları
- [ ] `DType`: immutable logical descriptor; kararlı dtype ID; nullable ayrı; physical ayrı.
- [ ] Başlangıç tipleri: `Int64`, `Float64`, `Bool`, `Utf8`, `Null`, `Date`, `Datetime(ms, timezone?)`, mevcut arbitrary `Decimal`.
- [ ] `FrameSchema` ↔ mevcut `Schema`/`ColumnDef` dönüşüm destek tablosu.
- [ ] Validity bitmap (bit 1 = valid), **tail-bit normalizasyonu**, offset+length bounds check.
- [ ] Checked byte/offset aritmetiği (n·m çarpımı öncesi checked multiply).
- [ ] Yeni hata sınıfları: `DTypeError` (+ `__all__`, cause korunur).

### E2.1.2 Typed storage + chunked arrays
- [ ] `Array`/`ChunkedArray`: length, null count, dtype, validity, physical storage; chunk length toplamı checked.
- [ ] Numeric: typed `list[int]`/`list[float]` (hücre başına `Cell` allocation **hot path'te yasak**).
- [ ] Bool bitpack (hedef; P-STORAGE kanıtına bağlı).
- [ ] Utf8: offsets (n+1) + data bytes; monoton, negatif olmayan; son offset == payload; geçersiz UTF-8 strict error, replacement explicit; byte/codepoint ayrımı; gömülü NUL.
- [ ] Builder: `reserve → append_value/append_null → finish` (finish sonrası kapanır; tek owner); lineer string append (quadratic yok).
- [ ] Memory tracker: live + reserved + peak (logical vs RSS ayrı raporlanır; sahte "exact cap" yok).
- [ ] Decimal ve DateTime **lossless** typed model.
- [ ] Varsayılan chunk 65536 satır; bayt bütçesiyle sınırlı; `rechunk()` explicit.

### E2.1.3 `Series` ve `DataFrame` temel
- [ ] Typed reader'lar, `slice`, `take`, `rechunk`, `concat`, null count, skaler erişim.
- [ ] `DataFrame`: şema + eşit uzunlukta chunked arrays; eşit-uzunluk invariant'ı.
- [ ] Generic sözleşme compiler izin vermezse `IntSeries/FloatSeries/StringSeries` + ortak facade.
- [ ] Edge: boş/all-null, zero-column+nonzero-row, zero-row+schema, çok geniş tablo.

### E2.1.4 `Table` ↔ `DataFrame` dönüşümü
- [ ] `Table.to_frame()` ve `DataFrame.to_table()` — **deep snapshot/copy**, O(n) maliyeti belgelenir.
- [ ] Her iki yönde kaynak mutasyon izolasyonu testi.
- [ ] Lossless olduğu durumlarda roundtrip property testi.

### E2.1.5 Ek genişlikler ve tipler
- [ ] Int8/16/32, UInt8/16/32/64 (cross-cast kontrollü); Float32 **yalnız probe kanıtlarsa** (sessiz float64 genişletme yasak, aksi halde `unsupported`).
- [ ] Binary + Categorical dictionary (kodlar sınırda, sözlük benzersiz, kullanılmayan değer ≠ null, concat/join'de remap).
- [ ] dtype kapsam raporu.

**Kabul (E2.1):**
- [ ] %100 baseline yeşil.
- [ ] Randomize chunk/bitmap/slice/roundtrip; extreme int, UTF-8, decimal, empty, all-null.
- [ ] Mutasyon alias testi; **1M numeric satırda** Table'a göre bellek karşılaştırması.
- [ ] Per-element numeric `Cell` yolu yok; core native import etmiyor.

---

## FAZ E2.2 — Vektörel kernel + typed Expression DSL (v1.4)

### E2.2.1 Kernel registry
- [ ] Anahtar: operasyon + dtype(lar) + null/overflow modu; **batch başına tek dispatch**.
- [ ] Her kernel için **scalar oracle** (referans yol her zaman mevcut).
- [ ] Numeric/boolean karşılaştırma, reduction, validity mask, broadcast (uzunluk 1 veya skaler; aksi hata).
- [ ] Checked integer `+,-,*,//,%` (`INT64_MIN / -1`, sıfıra bölme); fast-math **kapalı**.
- [ ] abs/sign/clamp/round/floor/ceil/log/exp/pow/sqrt/clip/cumulative/diff (math yetenek probe'una bağlı).

### E2.2.2 Expression node'ları ve binder
- [ ] AST node/derinlik limitleri; keyfi string eval **yok**.
- [ ] Binder: sütun ID/tip çözümü, alias/duplicate ad, selector genişletme, literal, aggregate/scalar/window bağlamı.
- [ ] Tip çıkarımı, bağımlılık kümesi, alias/dependency yayılımı.
- [ ] `when/then/otherwise`, `coalesce`, `cast` (strict) / `try_cast` (başarısızlık→null + diagnostik sayaç).
- [ ] Dal değerlendirme güvenliği: short-circuit vs eager tanımı; optimizer geçersiz dal hatasını sessizce açığa çıkaramaz.
- [ ] Kleene 3VL: `null = x → unknown`, `false AND null = false`, `true OR null = true`, `NOT null = null`; filter yalnız `true`; `is_null`, `is_nan`, `is_finite` ayrı.
- [ ] Eski `Expr.evaluate` (iki değerli) davranışı snapshot testle korunur; eşleşiyorsa explicit adapter.
- [ ] API: `col`, `lit_*`, `add/gt/...`, `.alias()` (operatör aritmetiği uydurma yok).

### E2.2.3 Namespace'ler
- [ ] String: length (byte/codepoint), starts/ends/contains, slice, split, replace, trim, normalize, casefold, concat, encode/decode; regex **sınırlı & opt-in**.
- [ ] Türkçe `I/İ/ı/i`, emoji, combining marks, geçersiz UTF-8 testleri; locale'e bağlı çıktı yok.
- [ ] Datetime/Decimal expression operasyonları; missing-vs-NaN API'leri.

### E2.2.4 DataFrame operasyonları
- [ ] `select`, `with_columns`, `filter`, `sort`, `take`, `drop`, `rename`, `head/tail`, `slice`, `cast`, `describe`.
- [ ] Güvenli olduğunda expression fusion; seçim bitmask vs sparse indeks ölçümü.

### E2.2.5 UDF ve semantik registry
- [ ] Semantic registry kaydı: accepted dtype, result type, broadcast, null/NaN/overflow, ordering, empty input, determinism, error class, streaming state size, pushdown safety.
- [ ] Typed trusted host UDF: giriş/çıkış şeması, null/uzunluk doğrulama, purity/determinism/streaming bayrakları; **varsayılan optimizer bariyeri**; untrusted kod yükleme yok.
- [ ] Hata zinciri (`raise ... from`).

**Kabul (E2.2):**
- [ ] Her kernel scalar-differential + property testli; exact int, checked overflow, IEEE özel değerler, Kleene doğruluk tabloları, karışık dtype.
- [ ] Eager numeric benchmark legacy'ye göre; `eval` yok; eski `Expr` **değişmedi**.

---

## FAZ E2.3 — Relational motor + ileri reshape (v1.5)

### E2.3.1 GroupBy
- [ ] Collision-safe typed hash key (int/float/decimal lossless canonical; `2^53±1`, int64 min/max, `-0/+0`, NaN politikası; composite ayraç güvenliği; **her collision sonrası key compare**).
- [ ] Deterministik gruplar (first-seen ordinal); fused aggregates; **mergeable partial state** (count/sum/mean/variance/min/max).
- [ ] Yeni API'de null grup dahil (drop_nulls opt-in); Pandas modu ayrı.
- [ ] Chunk-sınırı doğruluğu; yüksek kardinalite/skew adaptasyonu; exact median/distinct/quantile state bütçeye yazılır.

### E2.3.2 Join
- [ ] inner/left/right/full/cross/semi/anti; semi/anti sol sırayı korur.
- [ ] Cardinality preflight (tahmin ≠ garanti); pair materialization **öncesi overflow kontrolü**; `one_to_one/one_to_many/many_to_one/many_to_many` doğrulama.
- [ ] dtype uyuşmazlığı reddi veya explicit coercion; suffix çakışması hata; `nulls_equal` varsayılan false.
- [ ] Hash build/probe tarafı seçimi (güvenli istatistikle); sorted merge join; cross join sınırlı; output cap.
- [ ] As-of prototip (temporal dtype hazır olunca).
- [ ] Karmaşıklık raporu: O(N+M+K) ortalama + adversarial davranış.

### E2.3.3 Sort / unique / concat / reshape
- [ ] Stabil çok-anahtarlı sort (tie = satır ordinal; per-key order, null yerleşimi, NaN sıralaması bağımsız); top-k; locale collation opt-in.
- [ ] `unique` (keep first/last/none, maintain_order), distinct.
- [ ] Concat: strict/diagonal/horizontal (uzunluk uyuşmazlığı explicit).
- [ ] unpivot/pivot/crosstab (pivot duplicate → hata, aggregation yoksa), transpose (dtype promosyonu explicit), `value_counts`, `rank`, `sample(seed, replacement, weights)`.

### E2.3.4 Kategorik ve iç içe
- [ ] Categorical remap; `List`/`Struct`, `explode`/`unnest` (null vs boş liste ayrımı); derinlik/eleman limiti.
- [ ] Index/MultiIndex **E2.12'ye ertelenir** (ayrı milestone).

### E2.3.5 Window portu
- [ ] Mevcut bağımsız-hesap WindowContext semantiğini yeni API'ye uygun yerde taşı (legacy değişmez); planner'a hazır aggregation sözleşmeleri.

**Kabul (E2.3):**
- [ ] Randomize join/group/sort diferansiyel: 1:M, M:M, null, collision, `2^53`, stabil tie, **1M satır skew**, max output cap hata+cleanup.
- [ ] Pivot duplicate ve şema testleri; eski WindowContext fixture'ları değişmedi.

---

## FAZ E2.4 — LazyFrame planı + optimizer (v1.6)

### E2.4.1 Mantıksal plan
- [ ] Immutable logical DAG; node'lar: Scan, DataFrameSource, Projection, WithColumns, Filter, Aggregate, Join, Sort, Limit, Slice, Distinct, Union, Window, Explode, Sink, Materialize, UdfBarrier.
- [ ] Her node: çıktı şeması, girdi referansları, tahmini satır/bayt, ordering, partitioning, streaming uygunluğu, bağımlılıklar, yan etkiler, maliyet sınıfı. **Kararlı ID** (pointer kimliği değil).
- [ ] `collect()` mevcut eager operatörlerle (ilk sürüm).

### E2.4.2 Şema planlama ve explain
- [ ] `collect_schema` tam sorgu çalıştırmaz (sınırlı).
- [ ] `explain(optimized=False/True)` metin + JSON; kural izi; streaming/blocking sınıflandırması.
- [ ] `scan_*` tembel açar; `read_*` eager.
- [ ] Plan serileştirme (varsa) versiyonlu, doğrulanmış, **callback içermez**.

### E2.4.3 Optimizer geçişleri (sınırlı fixpoint, max pass)
- [ ] 1) bind + şema/tip doğrulama + ad çözümü.
- [ ] 2) constant folding (yalnız güvenli saf ifadeler; hata davranışı sabit), literal canonicalization, **3VL'e saygılı** boolean sadeleştirme.
- [ ] 3) projection pushdown (gizli join/filter/order sütunları dahil), predicate pushdown (kaynak yetenek bildirimi; null & outer-join kuralları), slice/limit pushdown (yalnız güvenli).
- [ ] 4) gereksiz projection eleme, CSE, duplicate scan (yalnız saf deterministik), operator fusion.
- [ ] 5) join stratejisi/build side; maliyet temelli reorder **yalnız sıra+cardinality korunuyorsa**; partition sayısı; top-k + partial aggregation.
- [ ] 6) fiziksel plan: memory vs streaming/spill, batch size, worker, bariyer, sink.
- [ ] Rewrite döngüsü tespiti + sınır.

### E2.4.4 Yasaklı yeniden yazımlar (negatif test zorunlu)
- [ ] Outer join altına null-reject kanıtsız filter taşıma yok.
- [ ] limit'i sort/join/group öncesine alma yok.
- [ ] Hata görünürlüğünü değiştirme yok; nondeterministic/yan etkili UDF taşıma yok.
- [ ] Gerekli sütunu düşürme yok; decimal rounding sırası değişmez; NaN≠null; kararlı çıktı sırası korunur.
- [ ] Maliyet değeri bütçeyi aşma izni **değildir**.

### E2.4.5 Maliyet, profil
- [ ] Tahmini istatistik/maliyet; join stratejisi seçimi; opsiyonel pure ortak alt plan yeniden kullanımı.
- [ ] `profile`: operatör başına gerçek satır, bayt, süre, spill, allocation tahmini, cache hit (hassas değer loglanmaz).
- [ ] Optimizer kapatma seçeneği + trace.

**Kabul (E2.4):**
- [ ] Plan inşası, dokümante sınırlı şema dışında **scan yapmaz**.
- [ ] optimize on/off eşitliği **≥1000 seed'li plan** + negatif vakalar.
- [ ] Pushdown ölçülebilir materialization/decoded-column azaltır; explain gerçek yürütmeyi yansıtır; sıra/hata semantiği değişmez.

---

## FAZ E2.5 — Batch yürütme, paralel scheduler, bellek bütçesi (v1.7)

### E2.5.1 Bağlam ve arayüzler
- [ ] `QueryContext`: bütçe, iptal, deadline, seçenekler, metrikler, kaynak snapshot'ları, temp workspace, task scope. **Global mutable durum yok.**
- [ ] `ExecutionOptions`: `memory_budget_bytes, spill_budget_bytes, max_rows, max_cells, max_output_bytes, max_threads, batch_rows, deadline, deterministic, allow_spill, spill_root, cancellation, strict_mode`; sıfır/negatif/anlamsız **peşinen reddedilir**; unbounded yalnız opt-in.
- [ ] Batch source `open/next/close`, operator transform/poll, sink `write/finish/abort`; EOS ≠ boş batch; `close` idempotent.
- [ ] Hata sınıfları: `PlanError`, `ExecutionError`, `CancelledQueryError`, `BudgetExceededError` (`ResourceLimitError` altı), `FormatError`.

### E2.5.2 Streaming pipeline
- [ ] Pull-based backpressure; opsiyonel bounded queue; **satır + bayt batch tavanı**.
- [ ] Bütçe tüm tamponları, hash tablolarını, join çıktısını, seçimi, merge state'i, IPC metadata'yı, decompression'ı kapsar (checked aritmetik).
- [ ] `collect` aşımı reddeder; streaming sink tüm sonucu biriktirmez.
- [ ] `engine=streaming_required` desteklenmeyen node'da **açıkça başarısız**; `auto` fallback'i açıklar (sessiz sınırsız materialization yok).
- [ ] Deadlock testleri (tüketici tuttuğu kaynağı beklemez).

### E2.5.3 Paralel yürütme
- [ ] Worker'a **izole paket / immutable snapshot**; standart list/dict/Buffer eşzamanlı mutasyonu yok.
- [ ] `--strict-spawn-shared` zorunlu; `nox.thread`/`spawn`/`Task`/channel yalnız backend probe sonrası.
- [ ] Deterministik sabit partition ID + merge ağacı; worker başına partial state (global hash lock yok); sıcak anahtar bölme.
- [ ] Worker istisnası orijinal cause ile yayılır; kardeşler iptal/drain/join; **detached task yok**.
- [ ] QBE'de doğrulanmamışsa **açık serial fallback**; `profile` gerçek backend + dereceyi raporlar.
- [ ] Klon (isolation) maliyeti ölçülür (sıfır-kopya varsayılmaz).

### E2.5.4 Metrikler, iptal, hata
- [ ] Kaynak metrikleri, deadline/cancel (batch arası kooperatif), hata yayılımı ve cleanup; eşzamanlı sorgu ve worker shutdown.
- [ ] Timeout her zaman kaynakları kapatır; kısmi sonuç atılır veya açıkça "partial" etiketlenir; iç içe sorgu oversubscribe/deadlock/global bulaşması yok.

### E2.5.5 Kalibrasyon
- [ ] CPU/thread/backend benchmark; minimum batch boyutu ve paralel eşiklerini kalibre et.
- [ ] Kanıtsız unsafe paylaşımlı bellek ayarı yok.

**Kabul (E2.5):**
- [ ] eager/lazy/serial/parallel **aynı değer ve sıra**; strict-spawn lint temiz.
- [ ] Eşzamanlı/iç içe sorgu stresi; sınırlı transform RSS + logical memory; deadlock/failure/cancel testleri; gerçek worker sayısı raporlanır; desteklenmeyen streaming node'lar açık.

---

## FAZ E2.6 — Out-of-core ve spill (v1.8)

### E2.6.1 Spill deposu
- [ ] Güvenli per-query dizin (açık kök altında), bayt/dosya/partition kotası, kullanıcı path kontrolü **yok**.
- [ ] Versiyonlu, sınırlı iç ikili format: şema/uzunluk/checksum; **allocation öncesi** tüm metadata doğrulanır.
- [ ] Mümkünse atomik temp yazım/rename; hata/iptalde cleanup; disk dolu hata yayılır; **çağıranın dizinleri asla silinmez**.
- [ ] Yetim dizin temizleyici yalnız doğrulanmış (sahiplik/yaş/kilit); varsayılan kalıcı spill yok.
- [ ] Şifreleme istenir ama yoksa **fail closed**; gizlilik sınırları dokümante.
- [ ] Hata enjeksiyonu: disk full, izin, bozuk spill, kısmi yazım.

### E2.6.2 Harici sort
- [ ] Bütçe içinde sorted run'lar, sınırlı FD ile çok yollu merge, ayarlanabilir fan-in, kararlı ordinal; top-k güvenli.

### E2.6.3 Partitioned hash aggregation
- [ ] Radix/hash partition, skew tespiti, sınırlı özyineleme; aşırı tek partition → sort fallback veya hata.
- [ ] Exact vs approximate state politikası; dev veri setinde external algoritma/limitsiz iddia yok.

### E2.6.4 Partitioned join
- [ ] Streaming çıktı, satır limiti, spill merge sırası, full-outer eşleşmeyen takibi; sınırsız join sonucu `collect` edilemez ama output kotası altında stream edilir.

### E2.6.5 Uygunluk ve temizlik
- [ ] Katı streaming uygunluk + fallback nedeni; FD tavanı; temp cleanup; iptal regresyonu.
- [ ] Dataset: immutable kaynak listesi snapshot'ı, kararlı dosya sırası, değişiklik tespiti (mtime/size/hash), geçici çıktı asla girdi olmaz.

**Kabul (E2.6):**
- [ ] Küçük bütçeyle memory vs spill **aynı sonuç**; girdi >2× logical bütçe; mümkünse kaynak > fiziksel RAM stres.
- [ ] Disk full/izin/bozulma/iptal'de hedef bozulmaz (desteklenen yerde); olağan hatada artık temp dosya yok; yetim kurtarma ayrı test.

---

## FAZ E2.7 — Temporal, window, istatistik toolkit (v1.9)

### E2.7.1 Zaman tipleri
- [ ] Date/Datetime/Duration + timezone audit; UTC epoch + timezone tanımlayıcı; offset ≠ zone ID.
- [ ] Parse, localization/conversion, takvim offset'leri, DST (`raise/earliest/latest/null/shift` desteklendiği kadar), explicit precision; sabit duration vs takvim interval ayrı.

### E2.7.2 Pencereler
- [ ] Satır ve zaman rolling (count/sum/mean/min/max/std/quantile), `min_periods`, `center`, `closed`; range window, partition window, cumulative, lag/lead/shift/diff/pct_change, EWM (adjust, null politikası), rank.
- [ ] `group_by_dynamic`/`resample` (floor/ceil), forward/backward fill (limit + grup).
- [ ] O(n²) fallback işaretli ve sınırlı; mevcut WindowContext davranışı değişmez.

### E2.7.3 As-of ve zamansal gruplama
- [ ] As-of join (backward/forward/nearest, tolerance, exact match, deterministik tie); sorted key doğrulaması.
- [ ] Zamansal gruplama, `interpolate` (explicit yöntem).

### E2.7.4 İstatistik
- [ ] Ağırlıklı betimsel istatistik, corr/cov (Pearson/Spearman/Kendall; ties + pairwise missing), skew/kurtosis (estimator tanımı), histogram, mode, percentile rank, IQR, `describe`, corr matrisi; **O(p²)/O(n²) kaynak limitleri**.
- [ ] Exact quantile yöntemleri (linear/lower/higher/nearest/midpoint); `ddof` integer; yetersiz n → null veya belgeli hata.
- [ ] Stabil Neumaier/Welford/Chan, pairwise deterministik merge.
- [ ] Approx (`approx_*`: HLL, t-digest/KLL) **yalnız** hata sınırı + seed + merge testinden sonra; exact'in yerine sessizce geçmez.

### E2.7.5 Veri setleri
- [ ] Finans (Decimal), enerji/sensör zaman serisi, timezone roundtrip fixture'ları; hassasiyet ve kaynak kısıtları.

**Kabul (E2.7):**
- [ ] DST geçişi, artık yıl, negatif epoch, hizasız pencere; decimal exactness; adversarial Welford/Neumaier + bağımsız oracle; rolling vs brute-force (random fixture); iddia edilen yerde sınırlı pencere.

---

## FAZ E2.8 — Dataset, paralel I/O, DB adaptörleri (v1.10)

### E2.8.1 Metin kaynakları
- [ ] Columnar batch CSV/TSV/delimited okuyucular (mevcut streaming parser doğruluğunu koru); sınırlı şema çıkarımı veya explicit şema; sonradan uyumsuz satır → hata/permissive sayaç.
- [ ] Projection pushdown (yine de çerçeveleme doğrulanır); predicate pushdown yalnız doğru parse edilmiş alanlarda.
- [ ] Edge: çok satırlı tırnak, ayraç bayt sınırı, BOM/CRLF, boş satır, UTF-8, duplicate header politikası, baştaki sıfırlı ID, büyük int, null token, bozuk satır, decompression limiti.
- [ ] NDJSON: satır başına sınırlı streaming; JSON array yalnız gerçekten artımlıysa; strict/permissive.

### E2.8.2 Dataset
- [ ] Glob/bölümlü dizin: sınırlı dosya sayısı, deterministik sıra, kök allowlist, hive partition (explicit parser + tip şeması), traversal reddi.
- [ ] Filter/projection pushdown yetenek matrisi; sıkıştırılmış adaptörler + oran limitleri.

### E2.8.3 Sink'ler
- [ ] `sink_csv`, `sink_ndjson` batch'li; typed format, explicit null token, spreadsheet-safe opt-in (legacy değişmez), temp + rename, overwrite opt-in, **gerçek canonicalization** ile path kısıtı (symlink-race iddiası yok).
- [ ] JSON: NaN/Inf politikası, int64 exact, Decimal string/açık kodlama.
- [ ] Multi-part çıktı, güvenli çıktı dizin kuralları; sink öncesi tam collect yok (açık fallback raporlanır).

### E2.8.4 DB adaptörleri (opsiyonel, hosted)
- [ ] SQLite/PostgreSQL/MySQL: parametreli değerler, dialect'e göre quoted identifier, explicit transaction/lifetime, cursor yalnız sürücü destekliyorsa.
- [ ] Batch yazma + rollback, batch limitleri, sessiz DDL yok; kimlik bilgisi loglanmaz; varsayılan ağ yok.
- [ ] Feather entegrasyonu yalnız pinleme + smoke sonrası.

### E2.8.5 Benchmark
- [ ] CSV/NDJSON 100MB–1GB throughput; FD/encoding/hata testleri; zorunlu DB bağımlılığı yok.

**Kabul (E2.8):**
- [ ] Direct batch vs legacy sonuç eşitliği (tırnak/CRLF, büyük int, null, baştaki sıfır, chunk sınırı); glob sayısı/path testleri; gerçek DB testleri (varsa) rollback+cleanup; streaming sink RSS ve kaynak bayt sayaçları.

---

## FAZ E2.9 — Arrow columnar interop (v1.11)

> **Politika:** Core pure-Nox kalır. Özel serileştirme "Arrow" diye pazarlanmaz. FFI adaptörü **A2/A4/A5/A11 onayı** gerektirir.

- [ ] **E2.9.1** Spec-temelli dtype eşleme (primitive genişlikler, validity, UTF-8/Binary offsets, null, date/time/duration, dictionary, decimal128, nested list/struct); null-parent, sliced offset, hizalama, little-endian doğrulaması; desteklenmeyenler (large offsets/extension/union/timezone) açıkça `UnsupportedFeatureError`; destek matrisi.
- [ ] **E2.9.2** Pure-Nox IPC metadata reader/writer prototipi; compiler/format karmaşıklığı engellerse ADR + opsiyonel onaylı FFI yolu + şeffaf feature gating (yerine özel format **yok**).
- [ ] **E2.9.3** IPC stream + file, record/dictionary batch, hizalama/padding, FlatBuffers metadata doğrulaması (offset/length/depth), footer+magic, continuation marker, yalnız bildirilen codec'ler; allocation öncesi şema/vektör uzunluğu doğrulama; bozuk/kesik/aşırı metadata reddi.
- [ ] **E2.9.4** (Opsiyonel, ayrı adaptör) Arrow C Data/C Stream: `ArrowArray/ArrowSchema/ArrowArrayStream`, release callback tam bir kez, lifetime pin, use-after-free/double-free yok, kanıtsız zero-copy iddiası yok; sızıntı testleri.
- [ ] **E2.9.5** PyArrow/Polars ile iki yönlü fixture, spec corpus, fuzz; endian/offset/metadata overflow saldırı testleri; corpus provenance + lisans + sha256 + format sürümleri.

**Kabul (E2.9):** Atlas yazdığı desteklenen dosyalar bağımsız araçlarla okunur ve tersi; dtype sadakati test edilmiş; desteklenmeyenler açıkça bildirilmiş; **alt küme eksikse "tam Arrow paritesi" işaretlenmez**; core'a native bağımlılık yok.

---

## FAZ E2.10 — Parquet + pushdown (v1.12)

- [ ] **E2.10.1** Metadata şeması, footer, **sınırlı Thrift Compact** reader/writer, magic + metadata uzunluğu, row group/column chunk/page header boyut-offset doğrulaması; page/row-group streaming.
- [ ] **E2.10.2** PLAIN + RLE/bit-packed + dictionary, null definition levels, primitive değerler; sıkıştırma matrisi (uncompressed + doğrulanmış Snappy/Gzip/Zstd; Snappy yoksa saf doğrulanmış uygulama / onaylı adaptör / `unsupported`); signed/unsigned ayrımı; INT96 yalnız uygulanırsa.
- [ ] **E2.10.3** Writer: row group/page boyutu (bütçe altında), dictionary seçimi, **güvenli** min/max/null count istatistikleri, geçerli footer, atomik sink, kararlı metadata.
- [ ] **E2.10.4** `scan_parquet`/`sink_parquet`, projection + **muhafazakâr row-group pruning** (yalnız güvenilir istatistikle; NaN/null/collation hatası yok), explain/profile'da okunan/atlanan sayaçlar, dataset partition farkındalığı.
- [ ] **E2.10.5** Data Page V2, Delta kodlamaları, iç içe (repeated/definition levels), large list — fixture talebi sırasıyla; desteklenmeyen kombinasyon için onaylı adaptör veya net hata (**sessiz decode yok**).

**Kabul (E2.10):** PyArrow/Polars + ≥2 bağımsız üretici corpus ile iki yönlü test; düz nullable primitive/text/date/decimal alt kümesi **veya** açık blocker; bozuk dosyada sınırlı hata; mümkünse 1GB iş yükü + ölçülmüş pruning; nested/codec kapsamı ayrı — **evrensel Parquet iddiası yok**.

---

## FAZ E2.11 — SQL frontend (v1.13)

> SQL, aynı typed expression + lazy motorun **frontend'idir**; ikinci executor değil. `eval`/shell/Python/gömülü DuckDB yok. `sql_adapter.nox` DDL/insert üretici rolünü korur.

- [ ] **E2.11.1** Tokenizer (quoted identifier, kaçışlı string, sayı, yorum, placeholder, operatör) + parser AST (sınırlı derinlik/token, span'li deterministik hata); dialect `atlas_sql_v1`; varsayılan **tek, salt-okunur** statement; read-only registry + binder; dialect dokümanı.
- [ ] **E2.11.2** SELECT/alias, FROM (kayıtlı DataFrame/Dataset), WHERE, GROUP BY, HAVING, ORDER BY, LIMIT/OFFSET, DISTINCT, CASE, IS NULL, IN, BETWEEN, cast, skaler/aggregate fonksiyonlar, **typed parametreler**; SQL NULL semantiği; `LogicalPlan`'a çeviri (string'den üretilmiş yürütülebilir Nox **yok**).
- [ ] **E2.11.3** INNER/LEFT/RIGHT/FULL/CROSS JOIN, semi/anti, UNION ALL/DISTINCT, basit non-recursive CTE, window `OVER` (doğrulanmış frame alt kümesi), subquery (yalnız semantiği desteklenen alt küme). **Reddedilenler:** dinamik SQL, correlated subquery, recursive CTE, transaction/DDL/DML, dosya/ağ fonksiyonları, `;` zincirleri / yorum hileleri.
- [ ] **E2.11.4** `SQLContext.execute(sql, params)` (string substitution yok), explain + optimizer yeniden kullanımı, CLI `atlas sql` salt-okunur varsayılan + açık kayıtlı dataset'ler, keyfi dosya okuma fonksiyonu yok; kayıtlı kaynak snapshot sahipliği.
- [ ] **E2.11.5** SQLite/DuckDB ile diferansiyel fixture (yalnız semantik eşleşiyorsa; dialect farkları dokümante), SQLi fuzz, akıcı API ile plan eşitliği, sorgu limitleri + iptal; `SqlError` özel hata (sessiz yeniden yorumlama yok).

**Kabul (E2.11):** eşdeğer fluent sorgu = SQL sorgusu; SQL NULL uç durumları, belirsizlik ve parametre testleri; yetkisiz statement/dosya erken reddi; shell/eval yok; optimizer yeniden kullanımı; dialect kapsamı dokümante.

---

## FAZ E2.12 — Pandas ergonomisi, interop, analitik uzantılar (v1.14)

- [ ] **E2.12.1** Opsiyonel immutable `Index`/`MultiIndex`, `reindex`, `align` (union/intersection/exact), etiket vs konumsal seçim (`.loc`/`.iloc` benzeri typed metotlar; etiket slice kapsayıcı vs konumsal yarı-açık), duplicate/null etiket + sıralama politikası, konumsal frame ile explicit dönüşüm. Çekirdek konumsaldır; implicit index yok.
- [ ] **E2.12.2** Series operasyonları, `.str`/temporal/category accessor eşdeğerleri (Nox destekledikçe), `stack/unstack`, value_counts, feature engineering (one-hot unknown handling, binning duplicate sınırlar, lag, time bucket, string cleanup, seed/grup/zaman'a göre deterministik train/test split). Model eğitimi runtime bağımlılığı yok.
- [ ] **E2.12.3** group apply (trusted sınırlı callback), kategorik bin, interpolation, histogram, chart-ready çıktı (histogram/scatter/line/bar JSON; GUI/telemetri yok); küçük matris işlemleri ve OLS (rank-deficiency tespiti, QR/stabil algoritma, oracle) — opsiyonel kapsam belgelenir.
- [ ] **E2.12.4** Adaptörler (ayrı paket/modül, core import etmez; **gerçek public API ve pinlenmiş revizyon doğrulaması zorunlu — API'yi isimden uydurma**): Noxen (`@derive("json")` köprüsü), Feather (typed DB satırı/toplu transaction), Nova (timeout + içerik/çıktı limiti), Prism (piksel tablo/metadata, codec bağımlılığı yok), Ember/Chronos (immutable job param), Pulse/Obsidian (sınırlı kardinalite etiket, kaynak veri/sorgu metni yok), Quartz, Glyph/Nyx/Aether/Aura (güvenli kaçışlı çıktı). Registry kimlik/SemVer/lisans/`nox.lock` doğrulaması.
- [ ] **E2.12.5** Eski Table → yeni API, Pandas ve Polars cookbook göç rehberi (çalışan Nox); okuyucu/yazıcı formatları, SQL, dashboard örnekleri. XLSX **yalnız ayrıca onaylanırsa (A11)**: zip bomb, XML entity, formül/makro kapalı.

**Kabul (E2.12):** duplicate-index/align/reindex politika testleri ve legacy etkilenmez; örnekler pinli NOX ile derlenip çalışır; adaptörler güvenle başarısız olur ve core import'unu kirletmez; parity vs bilinçli sapma kapsam raporu; doğrulanmamış paket API iddiası yok.

---

## FAZ E2.13 — Optimizasyon, çapraz platform olgunluğu, 2.0 RC

- [ ] **E2.13.1** Tüm büyük iş yüklerini profille; typed kernel, sparse/dense mask, chunk boyutu, hash tablosu, fused scan, spill batching, allocation reuse optimizasyonu. Unsafe hız hilesi yok; SIMD yalnız CPU/ABI/doğruluk kapısı sonrası (A5).
- [ ] **E2.13.2** Baseline vs yeni motor ve Pandas/Polars matrisi (§17): kaybedilen durumlar, kazançlar, tepe bellek; platform/worker varsayılan ayarı; şişirilmiş karşılaştırma yok; **her kayıp raporlanır**.
- [ ] **E2.13.3** Uzun fuzz/stres/ASAN-benzeri tanılama (desteklenen yerde), kaynak sızıntısı + worker hata testleri, supply-chain/dil denetimi, güvenlik incelemesi.
- [ ] **E2.13.4** WASM/browser/mobile alt kümesi ve native hedef matrisi (gizli native bağımlılık yok; deneysel/compile-only açıkça işaretli); opsiyonel FFI yolları lisans/ABI çapraz testi.
- [ ] **E2.13.5** SemVer kararı, API freeze/compat snapshot, CHANGELOG, doküman/örnekler, tekrar üretilebilir manifest/lock, release artefaktları ve temiz tüketici smoke; kalan `BLOCKED` kayıtları sahibiyle gözden geçirme.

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
| R13 | Eski doküman–gerçeklik tutarsızlığı | Yüksek | Düşük | E2.0.3 mismatch listesi; stabil davranış sessizce değişmez | E2.0 |
| R14 | Core'a farkında olmadan native import sızar | Düşük | Yüksek | Native-import-yok testi, `atlas.nox` derleme kapısı (G6) | X-CI |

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
1. [ ] E2.0.1 sürüm/toolchain kaydı + eski AGENTS'ı sakla.
2. [ ] E2.0.2 `project/expansion-ii-status.md`, `project/api-coverage.csv`, `project/capability-audit.md`, `docs/adr/`.
3. [ ] E2.0.4 noxc probe'ları + tüm legacy test/benchmark gerçek koşumu.
4. [ ] E2.0.3 API envanteri + tutarsızlık listesi.
5. [ ] E2.0.5 baseline benchmark + harness.
6. [ ] E2.0.6/7 ADR'ler + küçük columnar feasibility kodu.

**Her şeyi tek commit ile yeniden yazma. Kaydedilmiş gerçek baseline olmadan E2.1'e geçme.**

> **Pusula:** Değer, NOX'un statik ve native karakterini koruyarak doğru, güvenilir, bellek-bütçeli analitik hesaplamaları kolaylaştırmaktır. Polars/Pandas ismi yerine karşılaştırılabilir kullanım akışları ve ölçülmüş sonuçlar sun. Her release gerçek, test edilebilir, dürüst ve geriye uyumlu olsun.
