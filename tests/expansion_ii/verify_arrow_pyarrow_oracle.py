#!/usr/bin/env python3
"""
Generates pinned Apache Arrow IPC V5 corpus fixtures using PyArrow 26.0.1
(Apache-2.0 license) and verifies bidirectional PyArrow <-> Atlas wire roundtrips.
"""
import decimal, hashlib, os, subprocess, sys, tempfile
import pyarrow as pa
import pyarrow.ipc as ipc

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FIX_DIR = os.path.join(ROOT, "tests", "expansion_ii", "fixtures", "arrow_ipc")

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(65536)
            if not b:
                break
            h.update(b)
    return h.hexdigest()

def make_flat_table():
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
        "d32": pa.array([19723, None, -1], type=pa.date32()),
        "ts": pa.array([1700000000000, None, -86400000], type=pa.timestamp("ms", tz="UTC")),
        "dur": pa.array([500, None, -250], type=pa.duration("ms")),
        "dec": pa.array([decimal.Decimal("12345678901234.56"), None, decimal.Decimal("-0.05")], type=pa.decimal128(18, 2)),
        "cat": pa.array(["x", "y", None]).dictionary_encode(),
    })

def make_nested_table():
    return pa.table({
        "id": pa.array([10, 20, 30], type=pa.int64()),
        "lst": pa.array([[1, None, 2], [], None], type=pa.list_(pa.int64())),
        "st": pa.array([{"a": 7, "b": "hi"}, None, {"a": None, "b": "Şişli"}], type=pa.struct([("a", pa.int64()), ("b", pa.string())])),
    })

def generate_fixtures():
    os.makedirs(FIX_DIR, exist_ok=True)
    flat = make_flat_table()
    with ipc.new_file(os.path.join(FIX_DIR, "flat_all_types.arrow"), flat.schema) as w:
        w.write_table(flat)
    with ipc.new_stream(os.path.join(FIX_DIR, "flat_all_types.arrows"), flat.schema) as w:
        w.write_table(flat)

    # Sliced non-zero offset fixture (exercises non-zero list offsets)
    base_nest = pa.table({
        "id": pa.array([1, 2, 3, 4, 5], type=pa.int64()),
        "lst": pa.array([[1, 2], [3], [4, 5], [], None], type=pa.list_(pa.int64())),
        "st": pa.array([{"a": 1}, {"a": 2}, {"a": 3}, None, {"a": 5}], type=pa.struct([("a", pa.int64())])),
    }).slice(2, 3)
    with ipc.new_file(os.path.join(FIX_DIR, "sliced_offsets.arrow"), base_nest.schema) as w:
        w.write_table(base_nest)

    nested = make_nested_table()
    with ipc.new_file(os.path.join(FIX_DIR, "nested_list_struct.arrow"), nested.schema) as w:
        w.write_table(nested)

    # Unsupported negative fixtures (must raise UnsupportedFeatureError in Atlas)
    with ipc.new_file(os.path.join(FIX_DIR, "unsupported_f32.arrow"), pa.schema([("f", pa.float32())])) as w:
        w.write_table(pa.table({"f": pa.array([1.0], type=pa.float32())}))
    with ipc.new_file(os.path.join(FIX_DIR, "unsupported_large_utf8.arrow"), pa.schema([("s", pa.large_string())])) as w:
        w.write_table(pa.table({"s": pa.array(["x"], type=pa.large_string())}))
    with ipc.new_file(os.path.join(FIX_DIR, "unsupported_tz_ny.arrow"), pa.schema([("t", pa.timestamp("ms", tz="America/New_York"))])) as w:
        w.write_table(pa.table({"t": pa.array([0], type=pa.timestamp("ms", tz="America/New_York"))}))
    z_opts = ipc.IpcWriteOptions(compression="zstd")
    with ipc.new_file(os.path.join(FIX_DIR, "unsupported_zstd.arrow"), pa.schema([("x", pa.int64())]), options=z_opts) as w:
        w.write_table(pa.table({"x": pa.array(list(range(200)), type=pa.int64())}))

    # Provenance & SHA256 manifest
    manifest_lines = []
    for fname in sorted(os.listdir(FIX_DIR)):
        if fname.endswith(".arrow") or fname.endswith(".arrows"):
            manifest_lines.append(f"{sha256_file(os.path.join(FIX_DIR, fname))}  {fname}\n")
    with open(os.path.join(FIX_DIR, "MANIFEST.sha256"), "w", encoding="utf-8") as mf:
        mf.writelines(manifest_lines)

    with open(os.path.join(FIX_DIR, "PROVENANCE.md"), "w", encoding="utf-8") as pf:
        pf.write(
            "# Arrow IPC Oracle Corpus Provenance\n\n"
            f"- **Generator:** PyArrow `{pa.__version__}`\n"
            "- **License:** Apache-2.0\n"
            "- **Format:** Apache Arrow IPC V5 (`ARROW1` file + stream framing, uncompressed)\n"
            "- **Regenerated via:** `uv run --with pyarrow python3 tests/expansion_ii/verify_arrow_pyarrow_oracle.py`\n"
        )

NOX_ROUNDTRIP_DRIVER = '''
import atlas
from atlas import (
    RelTable, ArrowWriteOptions, ArrowNestedBatch,
    read_ipc_file, write_ipc_file,
    read_ipc_stream_file, write_ipc_stream_file,
    read_ipc_nested_file, write_ipc_nested_file
)
import nox.os

fix_dir: str = nox.os.arg(1)
out_dir: str = nox.os.arg(2)

rt_f: RelTable = read_ipc_file(fix_dir + "/flat_all_types.arrow")
_w1: int = write_ipc_file(rt_f, out_dir + "/atlas_flat.arrow", ArrowWriteOptions(True))

rt_s: RelTable = read_ipc_stream_file(fix_dir + "/flat_all_types.arrows")
_w2: int = write_ipc_stream_file(rt_s, out_dir + "/atlas_flat.arrows", ArrowWriteOptions(True))

nb: ArrowNestedBatch = read_ipc_nested_file(fix_dir + "/nested_list_struct.arrow")
_w3: int = write_ipc_nested_file(nb, out_dir + "/atlas_nested.arrow", ArrowWriteOptions(True))
print("ATLAS_ROUNDTRIP_OK")
'''

def verify_bidirectional():
    with tempfile.TemporaryDirectory(prefix="atlas_arrow_oracle_") as tmp:
        drv = os.path.join(ROOT, "_tmp_arrow_oracle_drv.nox")
        try:
            with open(drv, "w", encoding="utf-8") as f:
                f.write(NOX_ROUNDTRIP_DRIVER)
            p = subprocess.run(
                ["noxc", "run", drv, "--", FIX_DIR, tmp],
                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
            )
            if p.returncode != 0 or "ATLAS_ROUNDTRIP_OK" not in p.stdout:
                print("Atlas driver failed:", p.stdout, p.stderr, file=sys.stderr)
                sys.exit(1)
        finally:
            if os.path.exists(drv):
                os.remove(drv)

        # Read Atlas-generated IPC File & Stream back in PyArrow 26.0.1!
        exp_flat = make_flat_table()
        got_file = ipc.open_file(os.path.join(tmp, "atlas_flat.arrow")).read_all()
        got_stream = ipc.open_stream(os.path.join(tmp, "atlas_flat.arrows")).read_all()
        for label, tbl in [("file", got_file), ("stream", got_stream)]:
            assert tbl.num_rows == exp_flat.num_rows, f"{label} rows mismatch"
            assert tbl.column_names == exp_flat.column_names, f"{label} cols mismatch"
            for col in exp_flat.column_names:
                a_exp = exp_flat[col].to_pylist()
                a_got = tbl[col].to_pylist()
                if col == "f64":
                    import math
                    assert a_got[0] == 0.0 and math.copysign(1.0, a_got[0]) < 0.0, f"{label} -0.0 lost"
                    assert math.isnan(a_got[1]), f"{label} NaN lost"
                    assert math.isinf(a_got[2]) and a_got[2] > 0, f"{label} +Inf lost"
                elif col == "d32":
                    # PyArrow Date32 reads back as datetime.date
                    assert a_got == a_exp, f"{label} d32 mismatch: {a_got} vs {a_exp}"
                else:
                    assert a_got == a_exp, f"{label} {col} mismatch: {a_got} vs {a_exp}"

        # Read Atlas-generated Nested IPC File back in PyArrow 26.0.1!
        exp_nest = make_nested_table()
        got_nest = ipc.open_file(os.path.join(tmp, "atlas_nested.arrow")).read_all()
        assert got_nest.to_pydict() == exp_nest.to_pydict(), f"nested mismatch: {got_nest.to_pydict()}"
        print(f"BIDIRECTIONAL PYARROW {pa.__version__} <-> ATLAS ROUNDTRIP PASSED!")

if __name__ == "__main__":
    generate_fixtures()
    verify_bidirectional()
