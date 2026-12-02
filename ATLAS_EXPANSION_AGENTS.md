# AGENTS.md — ATLAS / EXPANSION II
## Pure-Nox columnar analytics, DataFrame, query optimizer and out-of-core execution

**Belge durumu:** Bağlayıcı geliştirme planı (önerilen Expansion II sözleşmesi; implementasyon raporu değildir).
**Başlangıç referansı:** Atlas v1.2.0, 19 Kasım 2026; depoda belirtilen noxc 2.2.38.
**Hedef:** Pandas'ın analitik işlev zenginliği ve Polars'ın sütun tabanlı, lazy, paralel yürütme yaklaşımına sahip bağımsız NOX analitik motoru. Tam Python API uyumluluğu ya da tüm benchmark'larda üstünlük taahhüdü değildir.
**Dil:** Kaynak kod ve ürün mantığı NOX; İngilizce API/diagnostics; İngilizce ve mümkünse Türkçe kullanıcı dokümantasyonu.
**Lisans:** Mevcut MIT korunur.

---

## 0. Ajanın görev yürütme sözleşmesi

Bu dosya mevcut Atlas deposuna yönelik **ikinci genişlemedir**. Sıfırdan proje oluşturma, stabil API'yi silme veya daha önce bitmiş işleri tekrar yazma talimatı değildir. İlk `AGENTS.md` dosyasının doğruluk, güvenlik, bağımsızlık, hata yönetimi ve sürümleme kuralları yürürlükte kalır. Bu belge yalnızca yeni motorun mimarisini ve genişleme sırasını ekler.

- İlk görevde eski `AGENTS.md`'yi `docs/agents/atlas-expansion-i.md` altında değiştirmeden sakla (depo sahibi kök dosyayı bununla değiştirecekse önce Git geçmişinden doğrula). Kök `AGENTS.md` bu belgeye dönüştürülebilir; eski metni kaybetme.
- Depodaki mevcut kodu, testleri, açık sorunları, sürüm politikasını ve capability matrisi ile CI'ı oku. Kullanıcının yerel değişikliklerini revert etme.
- `project/expansion-ii-status.md` oluştur: faz, görev ID, durum (`TODO`, `IN_PROGRESS`, `BLOCKED`, `DONE`), test kanıtı, benchmark, commit, kalan risk, takip görevi. `project/capability-audit.md`, `project/api-coverage.csv` ve `docs/adr/` oluştur.
- Her görev küçük, derlenebilir, test edilebilir bir değişiklik olarak yürütülsün. Her fazın sonunda bütün önceki fazların testleri yeşil olmalıdır. Faz kapılarını atlama; paralel çalışma yalnızca bağımsız modüller ve sabit arayüzler için yapılabilir.
- Yapılmamış işi `DONE` gösterme; test çalıştırılmadıysa bunu yaz. Çıktı uydurma, test silme, skip ekleyerek yeşil gösterme, sahte benchmark, boş implementasyon veya sessiz fallback yasaktır.
- Nox sınırlaması ile karşılaşıldığında minimal `.nox` repro, tam compiler sürümü, backend, hedef, komut ve beklenen/gerçek davranışı kaydet. Doğrulanmış taşınabilir alternatifi dene. Compiler düzeltmesi gerekiyorsa nox-lang için ayrı issue/patch öner; onay olmadan başka repo veya dilin davranışını değiştirme.
- Kullanıcı onayı gerektiren kararlar: public breaking change, core'a native dependency, yeni lisans yükümlülüğü, farklı storage format standardı, unsafe optimizasyon, telemetry/network varsayılanı, dış yayın, tag/release veya ana dala push. Bunları kendiliğinden onaylanmış kabul etme.
- Faz çıktıları: implementasyon + unit/negative/property testleri + API dokümanı + gerçek örnek + etkilenmiş platform matrisi + gerekiyorsa perf raporu + changelog. Tüm raporlar yerel olarak yeniden üretilebilir olmalıdır.

## 1. Birincil kaynaklar ve başlangıç envanteri

### 1.1 Birincil kaynakların sırası

1. Atlas gerçek kaynak kodu, testleri, mevcut `AGENTS.md` ve sabitlenmiş release: https://github.com/mburakmmm/atlas
2. NOX derleyicisi/stdlib/test fixtures: https://github.com/mburakmmm/nox-lang — `AGENTS.md`, `VERSIONING.md`, `docs/language/`, `docs/stdlib/`, `docs/tools/`, `docs/apis/`, `nox-teknik-spesifikasyon.md`.
3. Resmî belgeler: https://noxlang.com/ — https://noxpkg.noxlang.com/
4. Davranış ve kapsam referansları (Atlas'a birebir kopyalanmayacak):
   - https://pandas.pydata.org/docs/user_guide/index.html
   - https://docs.pola.rs/user-guide/ ve https://docs.pola.rs/user-guide/lazy/optimizations/
   - https://docs.pola.rs/user-guide/lazy/sources_sinks/
   - https://arrow.apache.org/docs/format/Columnar.html
   - https://arrow.apache.org/docs/format/CDataInterface.html
   - https://parquet.apache.org/docs/file-format/
   - https://github.com/apache/parquet-format
   - https://h2oai.github.io/db-benchmark/ (benchmark yaklaşımı, lisans ve veri üretimi ayrı denetlenir).

Her harici format için spec revizyonunu ve referans uygulama sürümünü sabitle. Pandas/Polars'ın güncel sürümlerinin davranışını tahmin etme; referans fixture'larını sürüm pinli araçlarla üret. Kaynaklar çelişirse çalışan pinli compiler ve test, belgeye göre daha güçlü kanıttır; farklılıkları kaydet, silme.

### 1.2 İncelenen başlangıç durumu

`nox.json` sürümü 1.2.0, `source: nox`, `requires: []`; `atlas.nox` facade, `atlas_fast.nox` opt-in desktop hızlandırıcı. README/CHANGELOG 48 test suite ve noxc 2.2.38 bildiriyor. CI dosyasında macOS/Linux/Windows runner'ları, strict-spawn-shared ve backend testleri mevcut; tüm CPU mimarilerinde başarılı koşum veya indirme sayısı bu belgeden kanıtlanmış sayılmaz. `noxc` mevcut hazırlık ortamında çalıştırılmadı. Faz E2.0'da gerçek koşum zorunludur.

Var olan özellikler korunur:
- `table.nox`: `Table.schema: Schema`, `Table.rows: list[list[Cell]]`, constructor ve erişim metotları; select/drop/rename/filter/sort/slice, missing işlemleri, stats, join/window/reshape wrapper'ları.
- `values.nox`: `Cell` ve `CellKind`, checked int64, sayısal karşılaştırma, Decimal, epoch-ms tabanlı DateTime; `TYPE_*` sabitleri ve eski constructor'lar.
- `expr.nox`: `Expr` ve `ExprOp`, tipli predicate yardımcıları ve `evaluate(...) -> bool`.
- `groupby.nox`, `join.nox`, `key_encoding.nox`, `sort.nox`, `concat.nox`, `reshape.nox`, `window.nox`: mevcut relational, statistical ve window davranışları (özellikle WindowContext bağımsız hesaplama sözleşmesi).
- `stats.nox`: Neumaier, Welford, quantile/IQR ve NaN/Inf politikaları.
- `csv_adapter.nox`, `delimited.nox`, `json_adapter.nox`, `io.nox`, `archive.nox`, `streaming.nox`: CSV/TSV/custom delimiter, JSON, tape parser (v1.1.0), güvenli dosya ve arşiv işlemleri, bounded CSV scan ve online aggregation.
- `parallel_exec.nox`: worker'lara izole paketler, deterministic merge, mevcut `parallel=True` opsiyonları. Paylaşılan mutable durum ve kopya maliyeti yeni aşamada ayrıca ölçülür.
- `temporal.nox`, `sql_adapter.nox`, validation bileşenleri; opsiyonel `atlas_fast.nox`: yyjson, xxhash, pcre2, lz4/zstd/brotli. SQL kod üreticisi SQL query engine değildir; tüm pratik depolama/target destek iddiaları test gerektirir.

İncelenen kaynaklar: `README.md`, `AGENTS.md`, `CHANGELOG.md`, `nox.json`, `docs/api.md`, `docs/data-model.md`, `docs/architecture.md`, `docs/roadmap.md`, `table.nox`, `values.nox`, `expr.nox`, `parallel_exec.nox`, `.github/workflows/ci.yml`. Bazı eski dokümanlar Decimal/DateTime/JSON gibi güncel özelliklerden geride olabilir. Bu tutarsızlıklar Faz E2.0'da giderilir, stabil davranış sessizce değiştirilmez.

### 1.3 Genişleme kapsamının ölçülmesi

`project/api-coverage.csv`: her satır `domain,feature,reference,atlas_api,status,scope,semantics_diff,test_id,benchmark_id,phase,notes`. Durumlar `existing_verified`, `planned`, `partial`, `verified`, `unsupported`. Aynı isimli fonksiyonlar tam davranış eşitliği anlamına gelmez. Şu domain'lerin kapsamını ayrı ölç: DataFrame/Series, dtype, index/alignment, missing, expressions, joins, groupby, windows, temporal, reshape, I/O, lazy/optimizer, streaming, SQL, statistics, interoperability, parallel, platform.

Pandas parity: günlük analitik işlevlerin kapsamı ve ergonomi; Polars parity: sütun tabanlı motor, query plan, optimizer, batched streaming ve paralel performans. Python'un dinamik nesne modeli, keyfi `object` dtype, NumPy/SciPy'nin tümü, distributed cluster, ML training, GPU, plotting GUI ve pandas'ın tüm legacy imzaları bu programın zorunlu hedefi değildir.

## 2. Değişmez ilkeler

1. **Pure NOX core:** yeni motorun veri yapıları, tip denetimi, expression planner, execution ve temel formatları `.nox` ile yazılır; Python/Pandas/Polars/DuckDB bir runtime backend olamaz. Python sadece dev/test oracle ve benchmark runner olarak opsiyonel kullanılabilir. Arrow/Parquet için isteğe bağlı adapter sınırı aşağıda belirtilir.
2. **Geriye uyumluluk:** v1.x `Table`/`Cell`/`Expr` public sembolleri, anlamları, hata türleri, sıra ve null politikaları korunur. Public `Table.rows` mutable bir liste olduğundan eski API'yi yeni columnar storage ile sessizce alias etme. Yeni API ayrı isim alanı; dönüşüm explicit. Mevcut `Table` alanları kaldırılmaz/değişmez (major kararına kadar).
3. **Statik NOX:** `Any`, runtime eval/exec, Python reflection/decorator wrapper, dinamik method dispatch uydurma yok. Yeni söz dizimi, stdlib imzası ve platform özelliği pinli compiler prototipiyle doğrulanır. `__all__`, type aliases, enum/match, generics/protocol, `@derive` yalnız doğrulanmış kullanımda.
4. **Null != NaN:** bool, sıfır, boş string ve null ayrı; NaN/Inf ayrı değerler. Kullanıcıya belgelenmiş operasyon ve cast semantiği sunulur. IEEE semantiği ile toplam sıralama/eşdeğer hash sözleşmesi farklı olabilir.
5. **Sayısal bütünlük:** int64 wrap veya fixed-width trap sonuç olarak görünmez; önleyici checked arithmetic, size/index/cardinality çarpımları da kontrol edilir. Decimal hiçbir zaman sessiz float'a dönüştürülmez. Scalar ve vektör çekirdekleri aynı doğruluk sözleşmesine uyar.
6. **Bellek ve kaynak bütçesi:** her allocation, ara tablo, hash state, buffer, kuyruğun büyümesi, spill ve decompression denetlenir. `collect()` tüm sonucu materialize eder; eager ve out-of-core reklamları ayrıdır. Bütçesiz, sınırsız state kullanan operatör streaming diye sunulmaz.
7. **Determinism:** eşit input/config/seed ve sıra sözleşmesiyle sonuç tutarlı; parallel float sonuçlar için belirlenmiş merge sırası veya açık tolerans modu. Unordered mod opt-in. Hash collision ile satır kaybı yok.
8. **Güvenlik:** keyfi kod çalıştırma, SQL string concat, keyfi dosya/network erişimi, credentials sızıntısı, untrusted native path ve pickle benzeri unsafe deserialize yasaktır. CLI default salt okunur analiz; yazma ve overwrite açık olmalıdır.
9. **Yapılandırma explicit:** global mutable query state, scheduler state veya implicit connection yasak; engine/scope/context nesneleri. Eski kodda mevcut global köprüler varsa envantere al ve reentrancy test et; yeni motora taşımadan izole et.
10. **Ölç, sonra optimize et:** scalar reference olmadan SIMD; profiler olmadan unsafe pointer; doğruluk testi olmadan hız iddiası; kalibrasyon olmadan sabit eşik yok. Core release native fallback gerektirmeden derlenip çalışmalıdır.

## 3. Hedef sürüm ve mimari harita

Sürümler örnek release treni, gerçek sürüm SemVer ve mevcut en yüksek sürüme göre seçilecek. `1.3+` additive; `2.0` yalnız kapılar tamamlanınca ve major gerekçesi varsa. Bu plan otomatize publish izni değildir.

```text
Existing API: atlas.nox / Table / Cell / Expr / atlas_fast.nox
    | explicit conversion; baseline reference and regression suite
    v
New API: DataFrame / Series / Expression / LazyFrame / Dataset / SQLContext
    |
    +-- Eager executor -----------+
    +-- Logical plan -> binder -> optimizer -> physical planner
                                  |
                          Batch execution graph
                    source -> transforms -> sink
                     |        |        |       |
                  kernels  operators  budget scheduler/spill
                     |        |        |
                         Columnar storage
            Array / ChunkedArray / validity / offsets / schema
                     |
     CSV / NDJSON / JSON / Arrow IPC / Parquet / database / optional adapters
```

Önerilen dosya haritası (önce NOX import ve package layout probe):

```text
atlas.nox                    # eski facade, yalnız additive export
atlas_fast.nox               # var olan desktop turbo modülü
frame.nox / series.nox       # yeni public API
columnar/                    # dtype, bitmap, chunks, builders, arrays, snapshots
kernels/                     # scalar, numeric, compare, utf8, temporal, reduce
expressions/                 # nodes, bind, typeinfer, evaluate, functions
relational/                  # joins, aggregates, sort, distinct, reshape, window
query/                       # logical, physical, optimizer, stats, explain, profile
execution/                   # context, batch, budget, scheduler, operators, spill
formats/                     # sources/sinks, csv, ndjson, arrow, parquet, dataset
sql/                         # lexer, parser, binder, translator, context
analytics/                   # stats, rolling, timeseries, index, categorical
adapters/                    # optional db, arrow C ABI, parquet native, ecosystem
benchmarks/expansion_ii/
tests/expansion_ii/
docs/expansion-ii/
project/
```

Nox nested package/import kuralları izin vermiyorsa mevcut flat modül konvansiyonuna uy; isim çakışmasını önle ve ADR kaydet. İki backend'in AST/IR tutarlılığı ayrı test edilir; üretilmiş kod commit edilecekse deterministik generator ve checksum da commit edilir.

## 4. Public API ve kullanım sözleşmesi

Aşağıdaki örnekler **önerilen hedef API**; gerçekte henüz yoktur. Nox sözdizimi ve isimleri Faz E2.0/1'de compiler ile onaylanacak; doğru çalışmayan örnek dokümana runnable diye eklenmeyecek. Fluent ergonomi hedefi: mümkün olduğu ölçüde explicit expression constructor, overload veya Python operator aritmetiği uydurulmaz.

```text
from atlas import DataFrame, Series, LazyFrame, ExecutionOptions
from atlas import scan_csv, col, lit_int, add, gt, sum_expr, mean_expr

q: LazyFrame = scan_csv("sales.csv", options).filter(gt(col("qty"), lit_int(0)))
q = q.with_columns([add(col("price"), col("tax")).alias("gross")])
q = q.group_by([col("region")]).agg([sum_expr(col("gross")).alias("revenue")])
print(q.explain())
result: DataFrame = q.collect(exec_options)
```

Yeni isimler (`Expression`, `Expr` ayrımı, `col`, `Series`, `scan_*`) için mevcut facade collision check zorunlu. Gerekirse `atlas.frame`, `atlas.query` olarak namespace edilir. `Table.to_frame()` ve `DataFrame.to_table()` gibi additive dönüşümler deep snapshot/copy; O(n) maliyeti belgelenir. Eski `Expr.evaluate` iki değerli davranışı yeni expression mode ile aynı sayılmaz; explicit adapter ile semantik eşleşiyorsa optimize edilir.

API tasarım ilkeleri:
- `DataFrame` şema + aynı row count'lu chunked arrays; `Series` tek typed array + name. `FrameSchema`/`DType` mevcut `Schema`/`ColumnDef`'i genişletmeden temsil edebilir; conversion destek tablosu zorunlu.
- `select`, `with_columns`, `filter`, `sort`, `take`, `slice`, `head`, `tail`, `drop`, `rename`, `cast`, `unique`, `group_by`, `join`, `concat`, `describe`, `lazy`, `collect`, `sink_*`, `explain`, `profile` gibi hedef API.
- Value semantics: veri ve şema immutable snapshot; noxc sınıflarının alan görünürlüğü/alias davranışı mümkün kıldığı ölçüde internal buffer dışarı sızmaz. Mutable builder tek owner; finish sonrası kapanır. In-place update API'si v1 için yok; kopyasız view ancak kanıt varsa.
- `Series[int]` tarzı generic sözleşme compiler kısıtına göre; mixed dtype DataFrame için tagged sınıflar / enum ve typed storage. Generics ve heterogeneous containers doğrulanmazsa `IntSeries`, `FloatSeries`, `StringSeries` + common facade. bool, str ve nullable tipler gerçek typed reader ile erişilebilir.
- Error public isimleri mevcut hiyerarşiyle uyumlu; yeni `DTypeError`, `PlanError`, `ExecutionError`, `CancelledQueryError`, `FormatError`, `BudgetExceededError` (var olan `ResourceLimitError` altı/adapter) eklenebilir. Exception cause korunur; cancellation/timeout ayrı sınıflandırılır. Hata mesajlarında row/column/operator, güvenli metadata, error code; sensitive value veya tüm veri yok.
- `ExecutionOptions`: memory_budget_bytes, spill_budget_bytes, max_rows, max_cells, max_output_bytes, max_threads, batch_rows, deadline, deterministic, allow_spill, spill_root, cancellation handle, strict_mode. Sıfır/negatif/anlamsız değerler upfront reddedilir; explicit unbounded yalnız güvenilir veri ve opt-in.

## 5. Veri modeli: columnar storage standardı

Yeni çekirdek, Arrow benzeri mantıksal buffer sözleşmesini benimser; bunu Arrow ABI/IPC uyumluluğu diye pazarlama. Format uyumluluğu E2.9'da kanıtlanır.

- `DType`: immutable logical descriptor; dtype ID stable, nullable separate; physical type separate. `Int64`, `Float64`, `Bool`, `Utf8`, `Null`, `Date`, `Datetime(ms, timezone?)`, mevcut arbitrary Decimal; ardından Int8/16/32, UInt8/16/32/64, Float32 (varsa exact storage), Binary, Categorical, Duration, Time, Decimal128 (precision/scale), List, Struct. Int64 ve float64 varsayılan. UInt64/int64 cross cast kontrolü; Float32 mevcut compiler desteği yoksa native bytes üzerinden gerçek round-to-f32 kanıtı veya unsupported; float64'e sessiz genişletilmez.
- `Array`/`ChunkedArray`: logical length, null count, dtype, validity buffer (bit 1 = valid), physical storage; chunk length toplamı checked. Empty/all-null, zero columns + nonzero rows ve zero rows + schema test edilir. Bitmap tail bits normalize edilir. Offset + length bounds check.
- Numeric storage: validator ile typed `list[int]`, `list[float]`, verified fixed-width list/buffer; her hücreye `Cell` allocate etmek hot path'te yasak. Bool bitpack hedef. Byte-packed list hakkında Nox dokümanı var; gerçek layout/stride/alignment compiler probe gerekir. `nox.mem`, `nox.buffer`, `nox.binary` stable API ile kullan; internal runtime header erişme.
- UTF-8/Binary: offsets (n+1) + data bytes, monotonic nonnegative offsets, son offset == payload length (slice view'da base offset checked). Geçersiz UTF-8 strict error, replacement explicit option; indexing byte/code point ayrımı. String concat lineer append builder; quadratic string build yok. Embedded NUL binary'de geçerli.
- Nested List: parent offsets + child array; Struct: equal-length child arrays + parent bitmap, child null semantics; depth/total child elements limiti. Categorical dictionary values unique; codes in bounds; unused dictionary values ve null ayrı; concat/join'de dictionary remap yapılır. Arbitrary Decimal ile Decimal128 lossless mapping mümkün değilse explicit error veya documented opt-in lossy conversion.
- Chunk size: varsayılan öneri 65536 rows; bytes budget, variable-size data ve cache locality ile sınırla. `rechunk()` explicit; slice/gather/take checked. Same dtype metadata/zone/scale match zorunlu. Slice views yalnız mutable alias ve lifetime testleri geçerse; aksi halde copy. Copy-on-write iddiası için mutable alias üzerinde gerçek proof gerekir.
- Index: positional default; optional immutable `Index` / `MultiIndex` Pandas-style compatibility katmanına ait. Core expression operations position-based; label alignment yalnız açık `align_on_index`/adapter. Duplicate index, null labels, sort order ve reindex toleransı policy.
- Builder API: reserve/check before allocate; append_null/value, finish seals. Memory tracker live + reserved + peak bytes tutar; Nox runtime allocation overhead ölçülür, logical bytes ile process RSS ayrı raporlanır. No fake exact memory cap when allocator not controllable.

## 6. Semantik kontratlar: doğruluk tablosu

Her fonksiyon bir semantic registry kaydı taşır: accepted dtype, result type, broadcasting, null policy, NaN/Inf policy, overflow, ordering, empty input, determinism, error class, streaming state size, pushdown safety. Eager/lazy/parallel/streaming ortak kayıt kullanır.

- Comparisons: yeni expression `null = x` => unknown, `is_null` explicit; filter sadece true satırlar. Kleene `false AND null=false`, `true OR null=true`, `NOT null=null`. `is_nan` ve `is_finite` ayrı. Legacy Expr davranışı snapshot testlerle korunur. `nulls_equal` join default false; group keys null bucket explicit (varsayılan yeni API'de null grup dahil, drop_nulls opt-in); Pandas mode ayrıca.
- Hash keys: eşit kabul edilen int/float/decimal için lossless canonical encoding ve equality doğrulaması; `2^53 ± 1`, int64 min/max, -0/+0, NaN canonicalization policy, composite strings with separators; her collision sonrası key compare. Farklı equality modes hash'i de değiştirir.
- Arithmetic: integer +,-,*,//,% checked; `INT64_MIN / -1` ve zero divide; float IEEE ve strict finite mode; decimal precision/scale/rounding explicit (banker's default öneri, actual nox.decimal doğrula). Scalar broadcast, length mismatch error; automatic index align yok.
- Reduction: `count_rows` vs `count_valid` farklı, null-only ve empty sum/mean/min/max policy explicit. `ddof` integer; insufficient n => null veya belgeli error; stable Neumaier/Welford/Chan, pairwise deterministic merges; median/quantile interpolation policy (linear/lower/higher/nearest/midpoint), exact vs approximate isimleri ayrı.
- Sort: stable default, tie row ordinal, per-key order/null placement/NaN ranking; descending null ordering independent. Locale collation opt-in ve dependency disclosure; binary/Unicode code point açık.
- Join result shape: cardinality preflight (estimates not guarantees); overflow check before pair materialization; configurable `one_to_one`, `one_to_many`, `many_to_one`, `many_to_many`; mismatched dtypes reject or explicit coercion; suffix collision error. Semi/anti preserve left order. As-of ordered numeric/temporal key, backward/forward/nearest, tolerance and exact matches, deterministic ties.
- Selection/order: stable order where promised, lazy optimizer cannot weaken; `unique` keep first/last/none, maintain_order; `explode` null/empty list distinction; pivot duplicate error unless aggregation. Concat horizontal length mismatch explicit pad/strict; vertical schema strict or diagonal union explicit.
- Temporal: UTC epoch integer plus timezone descriptor; date vs datetime vs duration; ambiguous/nonexistent DST explicit `raise/earliest/latest/null/shift` as supported. Fixed duration vs calendar interval distinct; leap year, negative epoch, month-end, timezone conversion vs localization. Avoid treating timezone offset as zone ID.
- Index compatibility: label align union/intersection/exact, missing labels, duplicates, label slice inclusive vs positional half-open; `.loc`/`.iloc` analogs optional typed methods. No implicit index in Polars-like API.

## 7. Compute kernels and expression engine

- Kernels operate on typed arrays, batch validity masks and selection vector. Reference scalar path always available. Kernel registry keyed by operation + dtype(s) + null/overflow mode; dispatch once per batch, not per cell.
- Numeric: arithmetic, comparison, min/max, abs, sign, clamp, round, floor/ceil, log/exp/pow/sqrt, mod, clip, cumulative and diff, boolean masks. Checked math must not be invalidated by compiler optimizations; fast-math off by default. Math functions capability support verified.
- Strings: length bytes/codepoints, starts/ends, contains, slice, split, replace, trim, normalize, casefold, regex matching/extraction opt-in bounded, concatenate, encode/decode. Turkish `I/İ/ı/i`, emoji, combining marks, invalid UTF-8 tests. No locale default dependent output.
- Conditional `when/then/otherwise`, coalesce, fill/drop_null, fill_nan, null checks, concat string, cast strict/non-strict; `try_cast` failures become null with diagnostic count, no invisible default. Branch evaluation safety: define short-circuit or eager behavior, optimizer cannot expose invalid branch errors silently.
- Bound expressions resolve column IDs and types, validate alias, duplicate names, selector expansion, literals, aggregate vs scalar vs window context. Enforce AST node/depth limits; no arbitrary string eval. Column dependency set maintained. Expression semantic hash includes alias only where output identity matters; UDF cannot be silently optimized.
- Vectorized expression evaluator avoids row-wise `Cell` materialization; fused map/filter/project where semantic safe. Selection bitmask and sparse selection indexes measured. Broadcasting length 1 or scalar only explicit. Aggregation output length one per group; window returns aligned input rows.
- UDF API: typed trusted host callback with input/output schemas, null/length validation, declared purity, deterministic and streaming flags; untrusted user no code loading. Default optimizer barrier, bounded output and cancellation if cooperative; arbitrary callbacks cannot guarantee preemption. No optional dependency on Python UDF.
- SIMD path optional: CPU feature detection, alignment, tail handling, null masks, exact integer overflow; scalar fallback for unknown CPUs/targets. Only documented compiler/runtime intrinsics or explicitly approved optional adapter. Auto-vectorization can be reported if generated code/profile demonstrates it, not asserted from source. No ISA-specific code in portable core without gating.

## 8. Relational, reshape and statistical engine

- GroupBy: hash table collision safe; partial states mergeable (count/sum/mean/variance/min/max, approximate sketches). Multiple aggregates fused. Group first-seen ordinal; high cardinality and skew adaptive. Exact median/distinct/quantile state charged memory, spill/sort fallback or explicit resource limit. `group_by_dynamic` and rolling group temporal separate.
- Joins: hash build/probe side chosen using safe stats, cardinality/predicate semantics; sort-merge for sorted inputs, cross joins bounded, left/right/full, semi/anti, as-of, optional non-equi via bounded algorithm. Many-to-many output sampled estimates plus exact demand accounting. Outer join null padding and order. No unconditional O(N+M) if actual output K; report O(N+M+K) average and adversarial behavior.
- Sort: stable sort indexes/typed columns; top-k partial selection for limit; external merge at spill. Never reorder ties implicitly if `maintain_order` required. Stable row ids only for current query; no persistent identity from row ordinal.
- Reshape: concat/union, diagonal concat, melt/unpivot, pivot/pivot_table, transpose (dtype promotion explicit), explode/unnest, stack/unstack through index adapter, nested arrays, `value_counts`, `crosstab`, `rank`, `sample(seed, replacement, weights)` and dedup.
- Descriptive stats: sum/min/max/count/mean, median, variance/std, quantiles, mode, skew/kurtosis (estimator definition), covariance/correlation (Pearson/Spearman/Kendall with ties and pairwise missing policies), weighted averages, cumulative extrema, percentile rank, IQR, histogram bins, describe, corr matrix; resource limits for O(p²) and O(n²) algorithms.
- Approximate stats: HyperLogLog distinct, t-digest or KLL quantiles only after error bounds, seed/reproducibility and merge tests; separate `approx_*` API, precision metadata. Never substitute exact result without request.
- Time series: row rolling count/sum/mean/min/max/std/quantile, min_periods, center/closed bounds; temporal rolling (duration), resample floor/ceil, dynamic/calendar window, as-of, timezone-aware, lag/lead/shift/diff/pct_change, interpolate explicit method, forward/backward fill with limit and groups, EWM with adjust and null policy; O(n²) fallback flagged and bounded. Existing WindowContext pending column access behavior unchanged.
- Pandas compatibility: optional explicit Index/MultiIndex, join/align/reindex, label time windows, wide/long, hierarchical labels with flat metadata mapping; no dynamic object dtype. Document unsupported operations and migration cookbook.

## 9. Logical query planner and optimizer

`LazyFrame` is immutable logical DAG; creating a plan does not scan data except bounded schema inference/metadata if documented. `collect_schema` bounded and does not execute full query. `scan_*` lazily opens source, `read_*` eager. Plan state serializable only as versioned validated safe schema if implemented; no arbitrary callbacks in serialized plan.

Nodes: Scan, DataFrameSource, Projection, WithColumns, Filter, Aggregate, Join, Sort, Limit, Slice, Distinct, Union, Window, Explode, Sink, Materialize, UdfBarrier. Each declares output schema, input references, estimated rows/bytes, ordering, partitioning, streaming eligibility, dependencies, side effects and cost class. Use stable IDs, not pointer identity.

Pass order (bounded fixpoint, max passes, explain output):
1. bind + schema/type validate + name resolution;
2. constant folding (only safe pure expressions, error behavior stable), literal canonicalization, boolean simplification that respects 3VL;
3. projection pushdown (include hidden join/filter/order columns), predicate pushdown (source capabilities, null and outer-join rules), slice/limit pushdown (only safe order/cardinality);
4. eliminate redundant projections, expression common subexpression and duplicate scans (pure deterministic inputs only); operator fusion and streaming suitability;
5. join strategy / build side, cost-based inner join reorder only if order and cardinality semantics preserved; choose partition counts using stats; top-k and partial aggregation;
6. physical plan selection: memory or streaming/spill, batch size, workers, materialization barriers, sink.

Forbidden rewrites: moving filter below outer join without null rejection proof; pushing limit before sort/join/group; changing exception visibility; moving nondeterministic or side-effecting UDF; dropping required columns; changing decimal rounding order; treating NaN as null; violating stable output order. Cost values estimates, never authorization to exceed budget. `explain(optimized=False/True)` and physical explain text/JSON, optimizer rule trace, schema and streaming/blocking classification. `profile` records actual rows, bytes, time, spill, allocation estimates, cache hits per operator; no sensitive value logging.

Test every rule with optimized vs nonoptimized fixtures plus random plan generator and negative cases. A plan that cannot safely optimize still executes via unoptimized reference. Infinite optimizer rewrite cycles detected and bounded.

## 10. Execution runtime, scheduler and spill

- QueryContext per execution owns budget, cancellation, deadline, options, metrics, source snapshots, temp workspace, task scope. DataFrame handle independent of query lifecycle. No global mutable worker packet in new code.
- Batch source protocol `open/next/close`, operator transform/poll, sink `write/finish/abort`; exact signatures based on Nox protocols/async. End-of-stream distinct from empty batch; close idempotent. Pull-based backpressure default; optional bounded queue for parallel source/decode. Batch byte cap as well as row cap. Producer blocked on budget; consumer never waits for resources it holds (deadlock tests).
- Allocations/reservations tracked with checked arithmetic. Budget includes buffers, hash tables, join output, selection, merge states, IPC metadata and decompression. Memory accounting conservative; process overhead + RSS measured separately. `collect` rejects over-limit; streaming sink accumulates no full result. `engine=streaming_required` fails explicitly for unsupported plan nodes; auto explains fallback, no silent unbounded materialization.
- Parallel shared-nothing packets: worker receives immutable snapshots or isolated copies certified by Nox; no concurrent mutation of standard lists/dicts/Buffer, no unsafe reference transfer. `--strict-spawn-shared` mandatory on relevant entrypoints. Use `nox.thread`, `spawn`, `Task`, channels or documented safe sharing only after backend probe. Bound workers/queue and per-query resource shares. Worker exception propagates original cause, siblings cancel/cooperatively drain/join; never detach background tasks. QBE weaker capabilities use explicit serial fallback unless verified equivalent parallel transfer. `profile` reports actual backend and degree.
- Deterministic fixed partition IDs and merge tree. Per-worker partial states rather than global hash lock; split hot keys with mergeable reductions. Task cancellation check between bounded chunks; no hard preempt promise on foreign driver or arbitrary callback. Timeout always closes resources; dispose of partial results or explicitly label partial. Nested queries do not oversubscribe, deadlock, or cross-contaminate globals.
- Spill: private per-query directory created securely under explicit root, quotas on bytes/files/partitions, no path user control. Versioned bounded internal binary format with schema/length/checksum; validate all metadata before allocation. Atomic temp writes/rename when supported, clean up on failure/cancel. Disk full/error propagates; never delete caller-owned dirs. Recovery sweeper only for validated orphan directories (ownership, age, lock), default no persistent spill. Document filesystem and confidentiality limits; if encryption requested unavailable fail closed.
- External sort: sorted runs within budget; multiway merge with bounded open descriptors, stable ordinal and configurable fan-in. Partitioned hash group/join: radix/hash partitions, skew detection and bounded recursion; severe single partition falls back to sort or error. Do not claim exact median on huge dataset without external algorithm or resource fallback. Unbounded join result cannot be collected, but streaming output supported subject to output quota.
- Dataset: immutable source list snapshot, explicit partition schema and stable file order; detect changed input mtime/size/hash where reliable, abort or documented snapshot behavior. Temporary output is never included as query input. Cancellation during sink deletes only temporary files and keeps previous destination.

## 11. I/O and interoperability

### 11.1 Portable text and databases

- Existing CSV/TSV/JSON parsers preserved. New scan adapters build columnar chunks directly; schema inference bounded sample or explicit schema; later incompatible rows explicit error/permissive counts. Projection pushdown avoids materializing unused fields but still validates framing; predicate pushdown allowed only for correct parsed fields. Multi-line quoting, delimiter crossing byte boundary, BOM/CRLF, empty lines, UTF-8, duplicate header policy, leading zero IDs, huge integers, null tokens, malformed rows, decompression limit. NDJSON streaming parsed one bounded line at a time; JSON array incremental only when genuinely incremental.
- Writers use typed formats, explicit null token, spreadsheet-safe export opt-in (legacy unchanged), temp file + rename, overwrite opt-in, path confinement with real canonicalization and no symlink-race claims. `sink_csv`, `sink_ndjson`, `sink_parquet`, `sink_ipc` use batches. JSON cannot represent NaN/Inf without policy; preserve int64 exact, Decimal as string or explicit encoded number policy; nested mapping documented.
- DB adapters (SQLite/Postgres/MySQL) optional hosted: parameterized values, quoted identifiers by dialect, explicit transaction/lifetime, streaming cursor only if driver supports it; avoid `fetch_all` memory claims. Batch writes with transaction rollback, per-batch limits and no silent DDL. External SQL pushdown only via known safe generated predicates; no credentials logs or auto DB discovery. No network by default.
- Dataset scan partitioned directories/globs: bounded file count, deterministic order, path-root allowlist; hive partitions explicit parser and type schema, invalid traversal rejected. Remote object store/HTTP connector optional future, restricted endpoints/SSRF/credentials, retries bounded with no auto network on import.

### 11.2 Arrow and Parquet strategy

Default core remains pure NOX. Use stable format specifications as truth and PyArrow/another independent implementation as cross-oracle in tests. Do **not** market custom serialization as Arrow/Parquet. A staged native format subset is acceptable only with published compatibility matrix and explicit UnsupportedFeatureError. If approved, optional FFI adapter can accelerate interoperability without requiring native libs for core imports; separate module, pin ABI and license, release ownership cleanup, no native handles in public core API.

Arrow E2.9 substeps:
- Arrow logical/physical mapping: primitive widths, validity bitmap, UTF-8/Binary offsets, null, date/time/duration, dictionary, decimal128, nested list/struct. Null parent semantics, sliced offsets, alignment and little-endian validation. Map unsupported large offsets/extension/union/timezones explicitly. Endianness and checked offsets; no casts of external buffers to unaligned pointers.
- IPC stream and file: schema metadata, record batch, dictionary batch, alignment/padding, FlatBuffers metadata validation (including offset/length/depth). Implement verified bounded parser or approved library adapter. Footer and magic, continuation marker, compression only declared codecs. Validate schema and vector lengths before allocation. Truncated, malformed, oversized metadata rejected. File read/write and stream independently tested with PyArrow.
- C Data Interface (optional hosted): `ArrowArray`, `ArrowSchema`, `ArrowArrayStream` layout and release callbacks per spec. FFI only approved; ownership transfer tested, exactly-once release, lifetime pin, no use-after-free, no double-free, no zero-copy claim without lifetime/ABI proof. In pure path copying is fine. Release cross-platform and leak tests.

Parquet E2.10 substeps:
- Thrift Compact Protocol bounded reader/writer; magic footer and metadata length; schema, row groups, column chunks, page header sizes/offsets checked. Decode PLAIN, RLE/bit-packed levels and dictionary, null definition levels, primitive values. Row-group streaming, projection, conservative stats pruning; only skip if stats trustworthy, exact semantics known; no NaN/null/collation inference error.
- Support initial explicit matrix: primitive flat types, UTF-8, date, supported timestamp units, decimal precision/scale, dictionary + plain, uncompressed plus verified Snappy/Gzip/Zstd codecs. Snappy dependency absent => pure implementation verified or approved adapter or unsupported; distinguish signed/unsigned, INT96 handled only if implemented. Then Data Page V2, Delta encodings, nested repeated/definition levels, Large lists as proven. Each combination tested; unknown encryption, encodings and codecs fail clearly. No silent corrupt output when unsupported.
- Writer chooses row group/page size under budget, stable metadata, statistics (safe min/max/null count), compression optional. Atomic sink and valid footer. Interop two directions with PyArrow/Polars; file corpus from at least two producers, read/write round-trip, large integer/decimal/temporal fidelity. Projection/pruning quantified using bytes read and rows decoded. Parquet typed nested semantics release-gated; no promise of all formats or all codecs initially.

Extra adapters later: XLSX/ODS via explicitly approved optional safe parser with zip bomb, XML entity/formula disabled and no macro evaluation; no mandatory Office format dependency, no XLSX runtime license assumption. Feather = Arrow IPC compatibility where verified, not NOX Feather ORM confusion. Avro/ORC optional separately scheduled by usage, not advertised before tests.

## 12. SQLContext: native analytical SQL subset

SQL is a frontend for the same typed expression and lazy engine, not a second independent executor. No `eval`, shell, Python, embedded DuckDB or external DB required for core SQL. Existing `sql_adapter.nox` preserves DDL/insert generator role.

- Lexer handles quoted identifiers, escaped string literals, numbers, comments, placeholders, operators; parser with bounded depth/token count and deterministic errors with spans. Define dialect `atlas_sql_v1`, case sensitivity, identifiers reserved words and SQL semantics separately. Only a single read-only statement by default.
- Initial grammar: SELECT list and aliases, FROM registered DataFrame/Dataset, WHERE, GROUP BY, HAVING, ORDER BY, LIMIT/OFFSET, DISTINCT, CASE, IS NULL, IN, BETWEEN, scalar/aggregate functions, typed parameters. Then INNER/LEFT/RIGHT/FULL/CROSS JOIN and safe semi/anti forms, UNION ALL/DISTINCT, simple nonrecursive CTE, window OVER with supported frame clauses, subqueries (explicit subset). No dynamic SQL, correlated subquery, recursive CTE, transaction/DDL/DML, external file/network functions until separate review.
- Binder resolves qualified names, aliases, ambiguity, aggregate scope, null semantics and type compatibility. Translate to `LogicalPlan`; no string-generated executable NOX. Register tables explicitly and snapshot source ownership; no untrusted ability to register arbitrary filesystem paths. `SQLContext.execute(sql, params)` requires typed param values, avoids string substitution. DDL/DML unsupported before execution, including semicolon chains and comments tricks.
- SQL parity fixtures against SQLite/DuckDB only when semantics match (SQL NULL vs legacy Atlas policies), include dialect differences in docs. `EXPLAIN` shows actual plan. Unexpected functions/types cause specific `SqlError`; do not silently reinterpret SQL.

## 13. Scientific analytics and ecosystem integration

Goal is capable analytical tooling, not a claim to replace NumPy/SciPy or an ML toolkit. Optional `analytics` namespace for statistics, numeric matrices and workflows.

- Correlation/covariance matrices with pairwise/listwise complete cases, sample/population estimator, minimum sample count; robust summaries MAD, trimmed/winsorized (explicit bounds), ECDF, histogram, z-score, standardize/normalize, weighted statistics. Separate small matrix operations (transpose, dot, covariance, solve if numerically verified) under numeric namespace; 2D shape, stride, conditioning and overflow checked. Use verified `nox.mathx`/math; don't handwave numerical error bounds. Linear regression descriptive OLS only with rank-deficiency detection, QR or stable justified algorithm, versioned results and numerical test oracles; optional extended statistics do not block core stable release unless marked mandatory in coverage.
- Feature engineering: one-hot/category encoding with unknown handling, binning (equal width/quantile, duplicate boundaries), lagged features, time bucketing, string cleanup, deterministic train/test split by seed/group/time where appropriate. No model training runtime dependency.
- Visualization integration: export typed chart-ready data/JSON (histogram, scatter, line, aggregated bar), no GUI, no external analytics telemetry. Aura/Nyx own presentation, not Atlas.
- Noxen adapter: explicit typed schema/model validation; support existing `@derive("json")` bridge; do not assume runtime reflection invokes arbitrary methods. Feather adapter: typed DB rows, query results and bulk transactions; inspect APIs at pinned revisions. Nova: optional source adapter with timeouts, content/output limits. Prism: explicit pixel table or image metadata conversions, no image codec dependency. Ember/Chronos: scheduled/background workflows using immutable job parameters and bounded resource usage, no dependency on worker state. Pulse/Obsidian: opt-in instrumentation, bounded-cardinality labels, no source data/query text by default; Vault config only via optional adapter. Quartz: optional development test integration, not mandatory runtime. Glyph/Nyx/Aether: chart/table exports and safe rendering of untrusted cells; no HTML generated without escaping.
- Avoid dependency cycles: Atlas core imports none of these packages. Adapters in separate package/module opt-in. Verify registry identity, SemVer, licensing and `nox.lock`. Never invent any external framework API based on name alone.

## 14. NOX capability audit and platform matrix

### 14.1 Mandatory probes

Faz E2.0 before implementing public signatures. Pin a released baseline (initial candidate noxc 2.2.38) and additionally test a separately pinned recent stable release; repository head is not a stable binary release. `noxc version`, architecture, target, cap set, backend and exact command recorded. Use compiler docs, existing fixture and minimal runnable probe (positive and negative).

| Area | Probe / required evidence | Fallback |
|---|---|---|
| Statik türler | enum data variants, match, generics, protocols, `__all__`, type aliases, `:=`, optional narrowing, exception chaining | explicit typed classes and adapters |
| Storage | typed primitive lists, byte-packed fixed-width lists, Buffer/Binary API, list alias/growth/clone behavior, `str` byte offsets, immutable access | typed list with checked copying |
| Math | integer wrapping and fixed-width trap, float NaN/Inf, Decimal ops, timezone/epoch limits | checked preflight, strict unsupported errors |
| Concurrency | `spawn`/`await`, thread channels, bounded queues, ownership, `--strict-spawn-shared`, multi-query/reentrant, LLVM/QBE difference | serial operator, explicit profile |
| Files | streaming chunk reads/writes, temp dirs, nox.path.safe_join, symlinks, atomic rename, descriptor cleanup, file seek | bounded read/write with documented limits |
| Formats | `nox.json.pos_*`, binary reader, CSV, compression codecs, noxclibs availability | portable parser or optional module |
| Timers | monotonic clock, cancellation, deadline, sleep/yield | cooperative per-batch timeout, unsupported if absent |
| Native | FFI/NAPI/NNI stable boundaries, CData layout + callback lifetimes, target restrictions | copying adapter, no core dependency |
| WASM | wasm32-wasi / freestanding exact import/capability matrix, memory, execution in verified host | restricted pure subset, no fake target pass |
| Mobile | iOS simulator/Android emulator toolchain, supported core modules/FFI | experimental restricted subset |
| SIMD | LLVM auto-vectorization IR/asm evidence or stable intrinsics; scalar equivalence | scalar typed kernels |

Notes: NOX docs describe `int` wrapping and fixed-width arithmetic that may terminate on overflow; preserve Atlas checked error model proactively. Some docs describe backend-specific concurrency restrictions and target-dependent stdlib availability. Never transfer mutable arrays across worker threads just because code compiles. `nox.json` exact int64 reading depends on correct accessors, never blanket float conversion. Use pin-specific reality over old docs. The current `parallel_exec.nox` clone-based model exists; benchmark isolation overhead, do not assume zero-copy.

### 14.2 Target tiers

- Tier 1: Linux x86-64, macOS arm64, Windows x86-64 native; all mandatory core and hosted functionality, CI real runtime. Existing Windows runner tests preserved; platform features not proven on ARM or Intel cannot receive passing badges solely from cross compile.
- Tier 2: Linux arm64, macOS x86-64 and other supported hosted targets; actual runtime execution or explicitly `compile-only` classification. LLVM/QBE core parity where supported; native SIMD optional.
- Tier 3 experimental: wasm32-wasi / wasm32-freestanding hosted capability model, browser WASM, iOS/Android; pure columnar/expression subset, files/threads/timezone/codec availability audited and unsupported features separate. No new import of native-only package through core facade. No direct freestanding kernel support claim without actual target test.
- Use explicit `atlas_fast` and optional adapters; capability fallbacks never change values, exception semantics or ordering. Test native-only import doesn't occur in portable core. Publish feature/backend/architecture test matrix (pass/fail/not run/compile-only).

## 15. Security, resource limits and data handling

Threat model: untrusted input files, user expressions and SQL, compressed data, malformed schemas and offsets, filesystem races, very large joins, high-cardinality states, Unicode tricks, concurrency races, supply-chain risk. Code callers and installed trusted UDFs are not sandboxed.

- Before allocation/read: max file bytes, uncompressed bytes, compression ratio, rows, columns, cells, string bytes, schema metadata, dictionary entries, nesting, AST nodes, sort keys, join output rows, group count, temp files, open FD, thread cap, time budget. Default configurable bounded limits, document exact defaults and measured overhead. Test boundary and boundary+1. No `n*m` prior to checked multiply.
- Reject invalid format magic, length/offset out-of-range, integer overflow, recursive structures, unsupported codecs, duplicate invalid fields. Archive paths must not escape root, no symlinks/reparse traversal; secure file opens where supported. No untrusted URI source by default; prevent SSRF and credentials leakage in optional remote adapter.
- CSV spreadsheet injection safe mode (including control prefixes); no mutation of raw round-trips by default. HTML escaping belongs to UI consumers. SQL injection tests: parameters, comment/semicolon, quoted identifier, malicious names, unauthorized table access. No arbitrary expression strings converted into Nox code.
- Cancel/timeout/worker failure, disk full, OOM estimate, corrupted spill, partial writes, DB fail mid-batch: cleanup, fail closed, original destination intact if guaranteed by platform. Avoid false claims about race-free overwrite or secure erase. Document spill privacy: sensitive data may persist in temp storage, default private dir and cleanup, optional policy to prohibit spill.
- `nox.lock` reproducibility, pinned compiler and dependency refs, software bill of materials via actual supported noxc commands, license audit. Release checksums/signatures where available. No secrets in repo/logs, synthetic data only in committed fixtures. Security report path and responsible disclosure in existing SECURITY.md.

## 16. Testing strategy and release gates

### 16.1 Required tests

- Preserve all current ~48 suites and baseline outputs. Add compatibility fixture that imports published v1.2-equivalent public API and exercises `Table.rows`, `Cell`, old Expr, existing CSV and JSON roundtrip, old `WindowContext` and error classes. Existing docs/guarantees cannot be changed just to make tests pass.
- Unit: every dtype and operator, shape errors, null/NaN/Inf, int extremes, nested offsets, bitmap padding, memory tracker reserve/release, endian, alignment, UTF-8, locale, time zone.
- Property: Table <-> DataFrame where lossless; random sequences/chunks vs scalar, append/slice/rechunk equivalence, hash equals implies equal compare mode hash, concat associativity where order matches, join cardinality on generated inputs, group merge across partitions, deterministic sort, optimizer plan equivalence. Seed persisted; replays and minimized repros checked in. Use `nox.property` or existing verified property helpers.
- Differential: same input against version-pinned Pandas/Polars and independent scalar model; choose semantically aligned modes/dtypes. Capture schema, null mask, exact integers/Decimal/string, row count, order/ties, floats tolerance + NaN/Inf signs. Explicitly list intentional divergence. Match seed/sampling algorithm only if contract same; otherwise invariants/statistical tests. Python reference tool development-only; generated fixtures reproducible and no Python runtime required.
- Backend/platform: existing QBE/LLVM tests extended to new modules. Test strict-spawn-shared with CLI flag verified; 1/2/4/8 workers if available, repeated concurrent/nested queries. Scheduler stress cancel while queues full, worker failure, deadlines, memory reservations held, spill cleanup, deterministic group order.
- Format interoperability: PyArrow and Polars/Pandas read/write supported Arrow IPC and Parquet files both directions, adversarial malformed metadata, max boundaries, truncated file at every structural boundary, compression bombs, offset overflow, unsupported encodings explicit. Corpus with provenance, license, sha256, format versions; fuzz fixtures no user data.
- Integration: scan -> optimized -> streaming/spill -> sink -> read, eager vs lazy equality; file permissions, existing destinations, Unicode path, symlink, disk errors; DB adapters with local real DB if enabled. Network tests isolated/off by default. End-to-end workflows: sales, finance Decimal, time-series DST, high-cardinality joins, archive ingestion, dataset analytics, SQL joins.
- Fuzz: expression AST, SQL parser, CSV quote/chunk boundaries, NDJSON, Arrow FlatBuffers metadata, Parquet Thrift/page compression, internal spill reader; caps enforced. CPU/memory/time limits around fuzz harness, repro every crash. No weakening validation for speed.
- Resource: for bounded workloads memory scaling measured (row count grows while fixed batch/state), high cardinality triggers spill/error cleanly, temp file/FD leak and process RSS check across repeated queries, cancel and nested tasks. No benchmark with fabricated allocations.

### 16.2 CI rules

Use exact commands verified by `noxc --help` and existing CI; examples below are gates, not a substitute for a runnable CI file.

```sh
noxc version
noxc check atlas.nox
noxc check --strict-spawn-shared atlas.nox
noxc check atlas_fast.nox
noxc check --strict-spawn-shared atlas_fast.nox
noxc check main.nox
noxc test
noxc sbom .
```

- Pin compiler artifact (version, SHA/provenance where available), test separately pinned latest stable compatibility canary, never silently auto-upgrade required baseline. Existing CI uses installer; resolve pin mechanisms and test them. Mac/Linux/Windows native jobs; cross-backend runs where supported. Avoid claiming Linux ARM/Windows ARM runner based on only x86 runner.
- Add suites for new facade, kernels, planner, streaming, SQL etc. Each test is real `.nox`; keep independent test process semantics and nonzero on failure. Run format check on temporary copy if no check-only fmt command verified; never reformat entire repo in unrelated PR. No `continue-on-error` for mandatory gate.
- CI fast gate: unit/regression/differential small/strict lint. Scheduled gate: large+long-running perf, OOM/spill, fuzz, cross-format corpus, canary. Release requires recent successful mandatory jobs with real result; self-hosted resource-heavy checks report hardware.
- Smoke fresh consumer package with correct manifest `requires[{alias,repo,ref}]`, `nox.lock`, imports for legacy & new. Documentation examples compiled and actual output checked. Mark pseudocode as such. Core without optional noxclibs required.

## 17. Performance program

Do not promise Python vs NOX universal speedup. Use independent repeatable benchmarks and profiling; hardware, OS, RAM, CPU architecture, power mode, compiler flags/backend, peer library versions, thread counts, data generator seed, dataset sizes/shape/null ratio, storage/cache state recorded. No comparison against row-wise Python for vectorized Atlas, benchmark equivalent Pandas/Polars APIs. Reference datasets include H2O db-benchmark-like joins/groupby, TPC-H-inspired openly generated workloads (not certified TPC result), financial Decimal, time-series, wide/long tables, string-heavy, skewed/high-cardinality, null-heavy, nested data.

| Workload | Sizes and variants | Initial success criterion (target after measurement) |
|---|---|---|
| Numeric sum/filter/project | 10k, 100k, 1M, 10M; 1/10/100 cols | new motor >=2x median legacy on agreed numeric hotspots; same results |
| Frame memory | 1M rows, 5 numeric cols, 0/10/90% null | logical buffer near dtype bytes+bitmap; process peak RSS <=0.5x legacy target when feasible |
| GroupBy | 10/1k/50k/1M groups; skew, multi-agg | no quadratic blowup; 2x legacy target selected fused workloads; exact count/sum |
| Joins | small-large, equal, skew, 1:1, 1:M, M:M | correct K; preflight/budget; target 2x legacy on selected workloads |
| CSV/NDJSON/Parquet | 10MB/100MB/1GB/10GB where possible | actual throughput MB/s; projection/pruning results; near linear time for fixed schema |
| Lazy query | scan+filter+projection+group+sort+limit | fewer decoded/retained columns/rows, >=1.5x unoptimized median target on pushdown-friendly query |
| Parallel | 1/2/4/8 workers, same inputs | prefer >=2x speedup at 4 workers on numeric heavy workload when hardware permits; overhead measured, no small-data regression >10% |
| Out-of-core | source >2x configured logical memory budget and at least one source > physical RAM when lab permits | complete streaming sink or bounded spill, exact results, report peak RSS + spill bytes, no fake materialization |
| Peer comparisons | equivalent Polars/Pandas with pinned versions and threads | measure ratios; 2.0 target selected core workloads within 2x Polars median or faster; report every loss, no marketing gate by cherry-pick |

These thresholds are **engineering targets**, not current measured scores. E2.0 records reference medians and calibrates thresholds on fixed hardware; changing thresholds requires documented justification and user review. Mandatory correctness independent of performance target. For stable release any missed target listed explicitly with cause, remediation and owner; no "Polars-level speed" wording absent representative measurements. Relative performance to legacy must not regress existing core >10% on stable benchmark after noise/confidence analysis unless documented user-approved tradeoff.

- Minimum 2 warmups, 7 measured runs (or justify more/less for huge data), median/p95/min/max, peak RSS via external OS measurement, logical bytes, allocation count if instrumentable, decoded rows/columns/bytes, spill bytes, wall vs CPU, cold/warm separately. Same input materialization, dtype and output, verify checksum with exact/tolerance rules before timing. Keep IO and compute timings separated and end-to-end reported. Include compilation separately (AOT compile not hidden as runtime). Pin CPU workers, signed benchmark manifests and raw CSV/JSON reports; no manually chosen best run. Compare actual results with Polars/Pandas on equivalent semantics; approximate is separate from exact.
- Benchmark runner optional Python/shell tooling only; NOX workload implementations and reusable data generator are primary; scripts do not require Python for product. Record environment and baseline commit, avoid hidden network. CPU/RSS metric unavailable => report unavailable, not zero. Optional SIMD/native paths compared against portable path with same input.

## 18. Fazlı geliştirme yol haritası

`E2` = Expansion II. Fazlar sıralı capability gates; bağımsız adapter/probe işleri paralel olabilir, ancak downstream public guarantees ilgili kapıdan önce tamamlanmış sayılmaz. Her faz aşağıdaki acceptance kriterleri + §16 ortak gate'i ile kapanır. Sürüm tahminleri bağlayıcı değildir. Faaliyetteki sürüme göre SemVer seç; v1.x additive yol, v2.0 yeni motor stabilization milestone. Release tag/publish ayrı kullanıcı kararı.

### E2.0 — Audit, baseline, compatibility freeze (başlangıç)

**Amaç:** Var olan Atlas'ı doğru ölçmek ve yeni API'nin teknik zemininin izin verdiğini doğrulamak.

- E2.0.1: HEAD SHA, v1.2.0 tag ve noxc toolchain kaydet, clean working tree durumunu yaz; mevcut AGENTS ve release notes arşivle.
- E2.0.2: Public API inventory (`__all__`, facade exports, constructor/mutable fields), legacy semantics/tests, doc mismatch list. `project/api-coverage.csv` doldur; mevcut özelliği tekrar planlama.
- E2.0.3: §14 probe suite yaz; minimum compiler, target matrix, dependency/license audit. Legacy test ve fast adapter smoke çalıştır. Eski CI gerçek platform kapsamı çıkar.
- E2.0.4: Baseline benchmarks + Pandas/Polars karşılaştırma harness, versioned fixture ve raw metrics; memory probe. Stable result fixtures freeze.
- E2.0.5: ADR: separate frame vs Table, dtype/nullable semantics, ownership, scheduler interface, default budget, optional Arrow/Parquet policy, release milestones. Roadmap ve risk register güncelle.

**Kabul:** mevcut testlerin sonucu gerçek loglu; blok varsa repro ve çözüm planı; ≥1 baseline numeric, groupby, window, CSV, JSON, parallel, RSS benchmark; all public API snapshot; noxc capabilities explicit. Hiçbir yeni API başarı iddiası yok. Bu faz kapanmadan storage implementation başlatma.

### E2.1 — Columnar storage, Series, schema (öneri v1.3)

- E2.1.1: `DType`, `FrameSchema`, immutable/external metadata; typed arrays, bitmap, checked byte/offset helpers.
- E2.1.2: Numeric/int64/float64/bool/utf8/null storage + chunked arrays, reserve/build/finish lifecycle. DateTime and Decimal lossless storage through verified typed model.
- E2.1.3: Series typed readers, slice/take/rechunk, concat, null counts, scalar access; DataFrame construction/inspection and equal-length invariants.
- E2.1.4: Build Table<->DataFrame explicit conversion; preserve source mutation isolation in both directions; very wide, zero row/column cases.
- E2.1.5: Additional widths and Binary + categorical dictionary as supported; type coverage report; no float32/fixed-width use until probe proves storage.

**Kabul:** 100% baseline; randomized chunk/bitmap/slice/roundtrip, extreme ints/UTF8/decimal/empty/all-null; mutation alias test; no Cell-per-element numeric path; memory comparison on 1M numeric rows; correct pure core imports.

### E2.2 — Vectorized kernels and typed Expression DSL (öneri v1.4)

- E2.2.1: Kernel registry, scalar oracle, numeric/boolean compare/reductions, validity masks and broadcast.
- E2.2.2: Expression nodes, binder, type inference, alias/dependency propagation, conditional/coalesce/cast.
- E2.2.3: String namespace, regex caps, datetime/decimal expression operations, missing-vs-NaN APIs.
- E2.2.4: DataFrame `select`, `with_columns`, `filter`, `sort`, `take`, `drop`, `rename`, `head/tail`, describe; expression fusion when safe.
- E2.2.5: Optional typed trusted UDF (isolated barrier), error chaining, operation semantics registry and documented examples.

**Kabul:** every kernel scalar-differential and property tests; exact integers, checked overflow, IEEE special values, Kleene truth tables, mixed dtypes; eager numeric benchmark relative to legacy; no use of eval. Existing Expr remains unchanged.

### E2.3 — Relational engine and advanced reshape (öneri v1.5)

- E2.3.1: Collision-safe typed hash keys, deterministic groups, fused aggregates and merge states. Chunk-boundary correctness.
- E2.3.2: Inner/left/right/full/cross/semi/anti join, cardinality validation and bounded output; sorted merge join; as-of prototype once temporal dtype ready.
- E2.3.3: Stable multi-key sort, top-k, unique/distinct, concat strict/diagonal/horizontal, unpivot/pivot/crosstab, rank and sample.
- E2.3.4: Categorical remap and nested List/Struct, explode/unnest; optional Index/MultiIndex implementation milestone separated to E2.12.
- E2.3.5: Port existing window independent semantics where applicable into new API without changing legacy; planner-ready aggregation contracts.

**Kabul:** randomized join/group/sort differential incl. 1:M/M:M/null/collision/2^53, stable ties, skewed 1M rows, maximum output cap error/cleanup; pivot duplicate and schema tests; old WindowContext fixtures unchanged.

### E2.4 — LazyFrame logical planning & optimizer (öneri v1.6)

- E2.4.1: Immutable logical plan and binder; DataFrameSource, Scan, lazy API; collect via existing eager operators.
- E2.4.2: schema-only planning, explain raw and optimized, per-node dependency and streaming traits.
- E2.4.3: projection/predicate/slice pushdown (scan capabilities declared), safe constant folding, redundant projection removal, expression CSE and fusion.
- E2.4.4: estimated cost stats, join strategy choice/top-k optimization and optional pure common subplan reuse. Guard against rewrite cycles.
- E2.4.5: `collect`, `collect_schema`, `explain`, `profile`; optimizer off option and trace.

**Kabul:** construction no scan beyond documented bounded schema; optimize on/off equality >=1000 seeded plans + negative cases; pushdown reduces measured materialization/decoded columns; explain actually reflects execution, not fake plan text; no changed order/error semantics.

### E2.5 — Batch execution, parallel scheduler and memory budget (öneri v1.7)

- E2.5.1: QueryContext/budget/cancellation, batch source/operator/sink interfaces, physical plan choices.
- E2.5.2: Streaming transform pipeline, bounded queues, backpressure/EOF/error conventions; in-memory aggregation state tracked.
- E2.5.3: worker isolated packets, deterministic merge tree, per-query scheduling, no global mutable state; serial fallback verified.
- E2.5.4: query resource metrics, deadlines/cancel, failure propagation and cleanup. Concurrent queries and worker shutdown.
- E2.5.5: CPU/thread/backend benchmark, calibrate minimum batch sizes and parallel thresholds. No unsafe shared memory tuning before proofs.

**Kabul:** same eager/lazy/serial/parallel values and order, strict spawn lint; concurrent/nested query stress; bounded transform RSS and logical memory; deadlock/failure/cancel tests; actual worker count reported; unsupported streaming nodes explicit.

### E2.6 — General out-of-core and spill engine (öneri v1.8)

- E2.6.1: secure per-query spill store, bounded versioned format, cleanup and disk budget; failure injection.
- E2.6.2: external stable sort, partial runs and multiway merge; top-k safe.
- E2.6.3: partitioned hash aggregation with spill/merge; skew handling and cardinality caps; exact vs approximate state policies.
- E2.6.4: partitioned joins, streaming output, row limits, spill merge order and full outer unmatched tracking.
- E2.6.5: strict streaming eligibility and fallback reason, file descriptor cap, temp cleanup and cancellation regression.

**Kabul:** same results for memory and spill using small budget; input >2x logical budget, heavy stress with source > physical RAM when available; bounded operators documented and measured, disk full/permission/corruption/cancel leaves destination intact where supported; no surviving temp files on ordinary failure; orphan recovery tests separate.

### E2.7 — Advanced temporal, windows and statistical toolkit (öneri v1.9)

- E2.7.1: Date/Datetime/Duration and timezone type audit; parsing, localization/conversion, calendar offsets, DST, explicit precision.
- E2.7.2: row/time rolling, range windows, partition windows, cumulative, lag/lead, EWM, rank, min_periods, closed bounds, group_by_dynamic/resample.
- E2.7.3: as-of join and sorted key verification, tolerance, nearest ties; temporal grouping and interpolate.
- E2.7.4: weighted descriptive stats, corr/cov, skew/kurtosis, histograms, exact quantile methods; optional approximate sketches separately tested.
- E2.7.5: Finance (Decimal), energy/sensor temporal datasets, time zone roundtrip and comparison fixtures; precision and resource constraints.

**Kabul:** DST transition/leap year/negative epoch/misaligned window tests, decimal exactness, numerical adversarial Welford/Neumaier and independent oracle, rolling update vs brute-force on random fixtures, bounded windows where claimed.

### E2.8 — Dataset, parallel I/O and native database adapters (öneri v1.10)

- E2.8.1: columnar batch CSV/TSV/delimited readers; preserve existing streaming parser correctness, bounded schema inference and projection; NDJSON scan/sink, JSON strict/permissive behavior.
- E2.8.2: dataset multi-file/partition scanning, deterministic order, filter/projection pushdown capability matrix, compressed adapters and ratio limits.
- E2.8.3: write sinks incl. atomicity/overwrite, multi-part output and safe output directory rules; no full collect before sink unless explicit fallback reported.
- E2.8.4: optional SQLite/PostgreSQL/MySQL query/transaction adapters, verified cursor semantics, typed params and bounded inserts. Feather integration only after pinning and smoke test.
- E2.8.5: benchmark CSV/NDJSON throughput 100MB–1GB, file descriptor/encoding/error tests; no mandatory db dependency.

**Kabul:** direct batches vs legacy results incl. quotes/CRLF, huge ints, nulls, leading zeros, chunk boundary; dataset glob count/path tests; real DB tests if adapters included, rollback and cleanup; streaming sink RSS and source byte counters.

### E2.9 — Arrow columnar interoperability (öneri v1.11)

- E2.9.1: spec-driven dtype mapping, validity/offset/endian validation and layout fixtures; compatibility/support matrix.
- E2.9.2: pure NOX IPC metadata reader/writer prototype; if blocked by compiler/format complexity, ADR with optional approved FFI path and transparent feature gating; no substitute proprietary format.
- E2.9.3: IPC stream, file, record/dictionary batches, basic compression when verified; primitive/utf8/null/date/time/decimal, nested incrementally.
- E2.9.4: optional Arrow C Data Interface/C Stream (separate adapter); lifetime ownership, release exactly once, copy vs view honestly indicated.
- E2.9.5: bidirectional PyArrow/Polars fixtures, spec corpus and fuzz; endian/offset/metadata overflow attack tests.

**Kabul:** supported files written by Atlas readable by independent tools, and vice versa; tested dtype fidelity; unsupported declared explicitly; no core native dependency unless separate approval. If IPC subset incomplete, do not mark full Arrow parity; E2.13 gate checks mandatory subset.

### E2.10 — Parquet analytics and pushdown (öneri v1.12)

- E2.10.1: Parquet metadata schema, footer, Thrift Compact bounded parser, page/row-group streaming.
- E2.10.2: PLAIN and RLE/bit-pack/dictionary encodings for primitive fields, null levels, supported compression matrix, exact numeric semantics; Snappy/Gzip/Zstd based on confirmed codecs.
- E2.10.3: writer, row group/page sizing, dictionary selection, stats, safe footer and atomic sink.
- E2.10.4: `scan_parquet`, `sink_parquet`, projection + conservative row-group pruning, explain/profile includes read/skip counters, dataset partition awareness.
- E2.10.5: page V2, delta and nested support in order of fixture demand; optional approved adapter for otherwise unsupported combinations, no silent decode.

**Kabul:** bidirectional tests with PyArrow/Polars and independent fixture producers; minimum flat nullable primitive/text/date/decimal subset supported or blocker explicitly raised; corrupt file bounded failures; 1GB workload where feasible, measured pruning; nested/codec coverage separate, no universal Parquet claim.

### E2.11 — SQL frontend and analytical query interface (öneri v1.13)

- E2.11.1: SQL tokenizer/parser AST, typed parameters, read-only registry and binder, dialect docs.
- E2.11.2: core SELECT/WHERE/GROUP/HAVING/ORDER/LIMIT + CASE, casts, null semantics; translate to LazyFrame.
- E2.11.3: joins/UNION/CTE and window OVER for verified subset; subquery only if semantics supported. Unsupported statements reject.
- E2.11.4: SQLContext explain and optimizer reuse, secure parameter handling, CLI `atlas sql` read-only default with explicit registered datasets; no arbitrary file read functions.
- E2.11.5: differential SQL fixtures, SQLi fuzz, plan equality against fluent API, query limits and cancellation.

**Kabul:** equivalent fluent query equals SQL query; SQL NULL edge cases and ambiguity/parameter tests; unauthorized statements/files rejected early; no shell/eval; optimizer reused and documented dialect coverage.

### E2.12 — Pandas-style ergonomics, interoperability and analytics extensions (öneri v1.14)

- E2.12.1: optional Index/MultiIndex, reindex, align, label and positional selection, duplicates and ordering; explicit conversions from/to positional frame.
- E2.12.2: Series operations and `.str`/temporal/category accessor equivalents where NOX supports; function naming consistency; reshape/stack/unstack, value counts, feature engineering.
- E2.12.3: group apply (trusted bounded callback), categorical bins, one-hot, interpolation, histogram and chart-ready output; extended matrix/stats optional scope documented.
- E2.12.4: adapters for Noxen/Feather/Nova/Nyx/Aether/Aura/Quartz/Pulse based on real public APIs; separate dependency graph and integration smoke.
- E2.12.5: full migration guide from old Table, Pandas and Polars cookbook with runnable Nox; reader/writer formats, SQL and server dashboards. XLSX optional only if separately approved.

**Kabul:** duplicate-index/align/reindex policy tests and legacy unaffected; examples compile/run with pinned NOX; adapters fail safely and do not pollute core imports. Coverage report identifies parity vs intentional divergence; no unverified package API claims.

### E2.13 — Hot-loop optimization, cross-platform maturity & 2.0 release candidate

- E2.13.1: profile all major workloads, optimize typed kernels, sparse/dense masks, chunk sizing, hash tables, fused scans, spill batching and allocation reuse. No unsafe speed hacks; optional SIMD only after CPU/ABI/correctness gate.
- E2.13.2: baseline vs new engine and Pandas/Polars benchmark matrix (§17); analyze slower cases, wins and peak memory; tune per-platform/worker defaults, avoid inflated comparisons.
- E2.13.3: long fuzz/stress/ASAN-like diagnostics where supported; resource leaks and worker failure; supply-chain/language audit, security review.
- E2.13.4: WASM/browser/mobile subset and native target matrix, no hidden native dependencies; mark experimental/compile-only explicitly. Optional FFI paths cross-test release licenses and ABI.
- E2.13.5: SemVer decision, API freeze/compat snapshot and changelog; docs/examples, reproducible manifest/lock, release artifacts and smoke in clean consumer. Review remaining `BLOCKED` entries with owner; release candidate only after gates.

**Kabul:** all mandatory gates §19 satisfied, no unresolved critical correctness/security defect, full coverage+benchmark/risk reports with unknowns visible; measured core performance targets or documented exceptions approved; no stable release claim if required Arrow/Parquet/lazy/out-of-core subset absent. No autonomous publish without explicit approval.

### E2.14 — Post-2.0 growth (separate future approvals)

Potential: additional Parquet encodings and Arrow extensions, remote object store, memory mapped IO/zero-copy, adaptive optimizer statistics, true SIMD kernels, more scientific stats/matrix, richer SQL, optional XLSX/ODS, further WASM/mobile, distributed execution exploration. These are explicitly **not mandatory** for E2.13 unless user changes scope. GPU/distributed cluster/ML/ABI extension proposals require separate design and feasibility gates, no fake feature flags. Maintain branch compatibility and security fixes.

## 19. Stable release acceptance checklist

- [ ] Original Atlas APIs unchanged or major changes explicitly approved with migration plan. Existing test suite passing without weakening.
- [ ] Pure NOX columnar core, independent Series/DataFrame, dtype registry, null bitmap, numeric/text/Decimal/temporal, chunks and typed expressions; no per-cell numeric hot path.
- [ ] Join/groupby/reshape/window/time-series/statistics scope tested and documented; exact integer/Decimal reliability; intentional semantic differences clearly explained.
- [ ] Lazy planner, explain/profile, safe optimizer rules and optimized/unoptimized differential suite; no unsupported optimizer guessing.
- [ ] Bounded streaming engine, backpressure, parallel/serial equivalence, cancellation, disk spill, external sort/partitioned group/join, actual resource reports.
- [ ] CSV/NDJSON/dataset scan/sink, Arrow IPC and Parquet mandatory supported subsets verified independently; unsupported categories transparent and not silently coerced.
- [ ] Read-only SQL subset via same engine, explicit Index alignment API, baseline ergonomics and migration cookbook. Optional adapters separate.
- [ ] CI mandatory native OS runtime matrix with backend scope, strict-spawn-shared, target capabilities, reference fixtures versioned; no fabricated passing labels.
- [ ] Security review, fuzz corpus, malformed input limits, crash/cleanup tests, race and resource tests; no critical unmitigated defect.
- [ ] Performance target vs row engine and peers measured with raw logs; RSS and logical memory distinct; all slower cases and deviations disclosed. Do not claim full Pandas/Polars parity.
- [ ] Public docs, examples runnable, API coverage CSV, error and target matrices, benchmark reproduction guide, release notes, SBOM/checksum/lock as supported, clean consumer smoke.
- [ ] Maintainer has reviewed and explicitly authorized final publication.

## 20. Reporting and next autonomous assignment

Ajan her görev sonunda aşağıdaki formatta rapor verir:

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

**İlk görev:** Yalnız E2.0 complete baseline audit. Depodan mevcut sürüm ve kaynakları kontrol et, old AGENTS sakla, `project/expansion-ii-status.md` ve `project/api-coverage.csv` aç, noxc probe'ları ve tüm legacy tests/benchmark'ları çalıştır; columnar model için ADR ve küçük compiler feasibility kodu hazırla. Her şeyi tek commit ile yeniden yazma; E2.1'den önce kaydedilmiş gerçek baseline şarttır.

**Pusula:** Atlas'ın değeri, NOX'un statik ve native karakterini koruyarak doğru, güvenilir, bellek-bütçeli analitik hesaplamaları kullanıcı için kolaylaştırmasıdır. Polars/Pandas ismini kullanmak yerine onlarla karşılaştırılabilir kullanım akışları ve ölçülmüş sonuçlar sun. Her release gerçek, test edilebilir, dürüst ve geriye uyumlu olsun.
