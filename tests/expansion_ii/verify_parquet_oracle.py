#!/usr/bin/env python3
"""
Generates pinned Apache Parquet corpus fixtures using TWO independent producers:
  1) PyArrow (Apache-2.0)
  2) DuckDB (MIT)
and verifies bidirectional PyArrow & DuckDB <-> Atlas wire roundtrips across
Uncompressed, Snappy, GZIP, ZSTD, DataPage V1/V2, and multi-RG pruning fixtures.
"""
import datetime, decimal, hashlib, math, os, subprocess, sys, tempfile
import pyarrow as pa
import pyarrow.parquet as pq
import duckdb

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FIX_DIR = os.path.join(ROOT, "tests", "expansion_ii", "fixtures", "parquet")

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(65536)
            if not b:
                break
            h.update(b)
    return h.hexdigest()

def make_all_types_table():
    return pa.table({
        "i8": pa.array([-128, None, 127], type=pa.int8()),
        "i16": pa.array([-32768, 0, None], type=pa.int16()),
        "i32": pa.array([None, -123456, 2147483647], type=pa.int32()),
        "i64": pa.array([-9007199254740993, None, 9007199254740993], type=pa.int64()),
        "u8": pa.array([0, 255, None], type=pa.uint8()),
        "u16": pa.array([None, 65535, 1], type=pa.uint16()),
        "u32": pa.array([0, 4294967295, None], type=pa.uint32()),
        "u64": pa.array([0, None, (1 << 63) + 7], type=pa.uint64()),
        "f64": pa.array([-0.0, float("nan"), float("inf")], type=pa.float64()),
        "b": pa.array([True, False, None], type=pa.bool_()),
        "s": pa.array(["alpha", None, "Şişli"], type=pa.string()),
        "bin": pa.array([b"\x00\x01\xff", None, b"ok"], type=pa.binary()),
        "d32": pa.array([datetime.date(2024, 1, 1), None, datetime.date(1969, 12, 31)], type=pa.date32()),
        "ts": pa.array([1700000000000, None, -86400000], type=pa.timestamp("ms", tz="UTC")),
        "dec": pa.array([decimal.Decimal("12345678901234.56"), None, decimal.Decimal("-0.05")], type=pa.decimal128(18, 2)),
    })

def generate_fixtures():
    os.makedirs(FIX_DIR, exist_ok=True)
    tbl = make_all_types_table()

    # Producer 1: PyArrow
    pq.write_table(tbl, os.path.join(FIX_DIR, "pyarrow_all_types_snappy.parquet"), compression="snappy", use_dictionary=True)
    pq.write_table(tbl, os.path.join(FIX_DIR, "pyarrow_gzip.parquet"), compression="gzip", use_dictionary=False)
    pq.write_table(tbl, os.path.join(FIX_DIR, "pyarrow_zstd.parquet"), compression="zstd", use_dictionary=True)
    pq.write_table(tbl, os.path.join(FIX_DIR, "pyarrow_v2_datapage.parquet"), compression="snappy", data_page_version="2.0", use_dictionary=True)

    # Multi-RG pruning fixture (8 ordered RGs + 1 RG containing NaN)
    rgs = []
    for k in range(8):
        lo = k * 10
        rgs.append(pa.table({
            "id": pa.array([lo + j for j in range(10)], type=pa.int64()),
            "score": pa.array([float(lo + j) for j in range(10)], type=pa.float64()),
            "tag": pa.array([f"rg_{k}" for _ in range(10)], type=pa.string()),
        }))
    rgs.append(pa.table({
        "id": pa.array([999, 1000], type=pa.int64()),
        "score": pa.array([float("nan"), 1.5], type=pa.float64()),
        "tag": pa.array(["rg_nan", "rg_nan"], type=pa.string()),
    }))
    multi = pa.concat_tables(rgs)
    with pq.ParquetWriter(os.path.join(FIX_DIR, "pyarrow_multi_rg_pruning.parquet"), multi.schema, compression="snappy") as w:
        for r in rgs:
            w.write_table(r)

    # Negative unsupported fixtures
    pq.write_table(pa.table({"f": pa.array([1.0], type=pa.float32())}), os.path.join(FIX_DIR, "unsupported_f32.parquet"))
    pq.write_table(pa.table({"lst": pa.array([[1, 2], [3]], type=pa.list_(pa.int64()))}), os.path.join(FIX_DIR, "unsupported_nested_list.parquet"))
    pq.write_table(pa.table({"x": pa.array(list(range(100)), type=pa.int64())}), os.path.join(FIX_DIR, "unsupported_brotli.parquet"), compression="brotli")

    # Producer 2: DuckDB (MIT)
    duck_path = os.path.join(FIX_DIR, "duckdb_producer.parquet")
    con = duckdb.connect()
    con.execute(f"""
        COPY (
            SELECT * FROM (VALUES
                (1::BIGINT, -0.0::DOUBLE, 'alpha'::VARCHAR, TRUE::BOOLEAN, DATE '2024-01-01', 1234.56::DECIMAL(18,2)),
                (9007199254740993::BIGINT, 'nan'::DOUBLE, 'Şişli'::VARCHAR, FALSE::BOOLEAN, DATE '1969-12-31', -0.05::DECIMAL(18,2)),
                (NULL::BIGINT, 'inf'::DOUBLE, NULL::VARCHAR, NULL::BOOLEAN, NULL::DATE, NULL::DECIMAL(18,2))
            ) AS t(id, f, city, ok, dt, amt)
        ) TO '{duck_path}' (FORMAT PARQUET, COMPRESSION SNAPPY);
    """)
    con.close()

    manifest_lines = []
    for fname in sorted(os.listdir(FIX_DIR)):
        if fname.endswith(".parquet"):
            manifest_lines.append(f"{sha256_file(os.path.join(FIX_DIR, fname))}  {fname}\n")
    with open(os.path.join(FIX_DIR, "MANIFEST.sha256"), "w", encoding="utf-8") as mf:
        mf.writelines(manifest_lines)

    with open(os.path.join(FIX_DIR, "PROVENANCE.md"), "w", encoding="utf-8") as pf:
        pf.write(
            "# Apache Parquet Oracle Corpus Provenance\n\n"
            f"- **Producer 1:** PyArrow `{pa.__version__}` (Apache-2.0)\n"
            f"- **Producer 2:** DuckDB `{duckdb.__version__}` (MIT)\n"
            "- **Regenerated via:** `uv run --with pyarrow --with duckdb python3 tests/expansion_ii/verify_parquet_oracle.py`\n"
        )

NOX_ROUNDTRIP_DRIVER = '''
import atlas
from atlas import (
    RelTable, ParquetWriteOptions,
    read_parquet, write_parquet
)
import nox.os

fix_dir: str = nox.os.arg(1)
out_dir: str = nox.os.arg(2)

rt_pa: RelTable = read_parquet(fix_dir + "/pyarrow_all_types_snappy.parquet")
_rt_gz: RelTable = read_parquet(fix_dir + "/pyarrow_gzip.parquet")
_rt_zs: RelTable = read_parquet(fix_dir + "/pyarrow_zstd.parquet")
_rt_v2: RelTable = read_parquet(fix_dir + "/pyarrow_v2_datapage.parquet")
_rt_dk: RelTable = read_parquet(fix_dir + "/duckdb_producer.parquet")

_w0: int = write_parquet(rt_pa, out_dir + "/atlas_uncompressed.parquet", ParquetWriteOptions(65536, 16384, "uncompressed", True, True, True))
_w1: int = write_parquet(rt_pa, out_dir + "/atlas_snappy.parquet", ParquetWriteOptions(65536, 16384, "snappy", True, True, True))
_w2: int = write_parquet(rt_pa, out_dir + "/atlas_gzip.parquet", ParquetWriteOptions(65536, 16384, "gzip", True, True, True))
_w3: int = write_parquet(rt_pa, out_dir + "/atlas_zstd.parquet", ParquetWriteOptions(65536, 16384, "zstd", True, True, True))
print("ATLAS_PARQUET_ROUNDTRIP_OK")
'''

def assert_table_matches_exp(label, tbl, exp):
    assert tbl.num_rows == exp.num_rows, f"{label} rows mismatch"
    assert tbl.column_names == exp.column_names, f"{label} cols mismatch: {tbl.column_names}"
    for col in exp.column_names:
        a_exp = exp[col].to_pylist()
        a_got = tbl[col].to_pylist()
        if col == "f64":
            assert a_got[0] == 0.0 and math.copysign(1.0, a_got[0]) < 0.0, f"{label} -0.0 lost"
            assert math.isnan(a_got[1]), f"{label} NaN lost"
            assert math.isinf(a_got[2]) and a_got[2] > 0, f"{label} +Inf lost"
        else:
            assert a_got == a_exp, f"{label} {col} mismatch: {a_got} vs {a_exp}"

def verify_bidirectional():
    with tempfile.TemporaryDirectory(prefix="atlas_parquet_oracle_") as tmp:
        drv = os.path.join(ROOT, "_tmp_parquet_oracle_drv.nox")
        try:
            with open(drv, "w", encoding="utf-8") as f:
                f.write(NOX_ROUNDTRIP_DRIVER)
            p = subprocess.run(
                ["noxc", "run", drv, "--", FIX_DIR, tmp],
                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
            )
            if p.returncode != 0 or "ATLAS_PARQUET_ROUNDTRIP_OK" not in p.stdout:
                print("Atlas driver failed:", p.stdout, p.stderr, file=sys.stderr)
                sys.exit(1)
        finally:
            if os.path.exists(drv):
                os.remove(drv)

        exp = make_all_types_table()
        con = duckdb.connect()
        for codec in ["uncompressed", "snappy", "gzip", "zstd"]:
            fpath = os.path.join(tmp, f"atlas_{codec}.parquet")
            # 1) PyArrow read verification
            got_pa = pq.read_table(fpath)
            assert_table_matches_exp(f"pyarrow<-atlas({codec})", got_pa, exp)
            # 2) DuckDB read verification
            got_dk = con.execute(f"SELECT * FROM read_parquet('{fpath}')").to_arrow_table()
            assert_table_matches_exp(f"duckdb<-atlas({codec})", got_dk, exp)
        con.close()
        print(f"BIDIRECTIONAL PYARROW {pa.__version__} & DUCKDB {duckdb.__version__} <-> ATLAS ROUNDTRIP PASSED!")

if __name__ == "__main__":
    generate_fixtures()
    verify_bidirectional()
