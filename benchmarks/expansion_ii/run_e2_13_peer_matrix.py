#!/usr/bin/env python3
"""E2.13.1 & E2.13.2 RC Benchmark + Peer Matrix (Atlas Legacy vs Atlas Columnar vs Polars vs Pandas)."""
import csv
import hashlib
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BENCH_NOX = os.path.join(ROOT, "benchmarks", "expansion_ii", "bench_e2_13_rc.nox")
RESULTS_DIR = os.path.join(ROOT, "benchmarks", "expansion_ii", "results")

PEER_SCRIPT = r"""
import os, sys, time
os.environ["POLARS_MAX_THREADS"] = "1"
import polars as pl
import pandas as pd

engine, workload, n = sys.argv[1], sys.argv[2], int(sys.argv[3])

if workload in ("filter_sum", "groupby", "sql_filter_groupby"):
    ids = list(range(n))
    grps = [i % 1000 for i in range(n)]
    vals = [float((i * 17) % 10000) / 10.0 for i in range(n)]
    if engine == "polars":
        df = pl.DataFrame({"id": ids, "grp": grps, "val": vals})
    else:
        df = pd.DataFrame({"id": ids, "grp": grps, "val": vals})
elif workload == "join":
    lk = list(range(n))
    lv = [i * 3 for i in range(n)]
    rk = [(i * 2) % n for i in range(n)]
    rv = [i * 5 for i in range(n)]
    if engine == "polars":
        ldf = pl.DataFrame({"k": lk, "lv": lv})
        rdf = pl.DataFrame({"k": rk, "rv": rv})
    else:
        ldf = pd.DataFrame({"k": lk, "lv": lv})
        rdf = pd.DataFrame({"k": rk, "rv": rv})

for r in range(9):
    t0 = time.perf_counter_ns()
    if workload == "filter_sum":
        if engine == "polars":
            s = df.filter(pl.col("val") > 250.0)["val"].sum()
        else:
            s = float(df[df["val"] > 250.0]["val"].sum())
        chk = int(s * 10.0 + 0.5)
    elif workload == "groupby":
        if engine == "polars":
            g = df.group_by("grp").agg([pl.col("val").sum().alias("v_sum"), pl.len().alias("cnt")])
            chk = int(g["v_sum"].sum() * 10.0 + 0.5) + int(g["cnt"].sum()) + g.height
        else:
            g = df.groupby("grp", as_index=False).agg(v_sum=("val", "sum"), cnt=("val", "count"))
            chk = int(float(g["v_sum"].sum()) * 10.0 + 0.5) + int(g["cnt"].sum()) + len(g)
    elif workload == "join":
        if engine == "polars":
            j = ldf.join(rdf, on="k", how="inner")
            chk = int(j["lv"].sum()) + int(j["rv"].sum()) + j.height
        else:
            j = ldf.merge(rdf, on="k", how="inner")
            chk = int(j["lv"].sum()) + int(j["rv"].sum()) + len(j)
    elif workload == "sql_filter_groupby":
        if engine == "polars":
            g = df.filter(pl.col("val") > 250.0).group_by("grp").agg([pl.col("val").sum().alias("v_sum"), pl.len().alias("cnt")])
            chk = int(g["v_sum"].sum() * 10.0 + 0.5) + int(g["cnt"].sum()) + g.height
        else:
            f = df[df["val"] > 250.0]
            g = f.groupby("grp", as_index=False).agg(v_sum=("val", "sum"), cnt=("val", "count"))
            chk = int(float(g["v_sum"].sum()) * 10.0 + 0.5) + int(g["cnt"].sum()) + len(g)
    t1 = time.perf_counter_ns()
    if r >= 2:
        print(f"SAMPLE|{engine}_{workload}|{n}|{r - 2}|{t1 - t0}|{chk}")
"""

def run_cmd(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT)
    return p.returncode, p.stdout, p.stderr

def parse_rss(stderr):
    m = re.search(r"^\s*(\d+)\s+maximum resident set size\b", stderr, re.MULTILINE)
    return int(m.group(1)) if m else None

def p95(vals):
    s = sorted(vals)
    return s[min(len(s) - 1, int(round(0.95 * (len(s) - 1))))]

def parse_samples(out):
    samples = []
    chk = None
    for line in out.splitlines():
        if line.startswith("SAMPLE|"):
            parts = line.split("|")
            samples.append(int(parts[4]) / 1e6)
            chk = int(parts[5])
    return samples, chk

def summarize(engine, workload, rows, samples, rss, chk):
    return {
        "engine": engine,
        "workload": workload,
        "rows": rows,
        "min_ms": round(min(samples), 3),
        "median_ms": round(statistics.median(samples), 3),
        "p95_ms": round(p95(samples), 3),
        "max_ms": round(max(samples), 3),
        "os_peak_rss_bytes": rss,
        "os_peak_rss_mb": round(rss / (1024 * 1024), 2) if rss else None,
        "checksum": chk,
    }

def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    bin_p = "/tmp/atlas_e2_13_rc"
    ct0 = time.perf_counter()
    rc, _, err = run_cmd(["noxc", "build", "--release", "-o", bin_p, BENCH_NOX])
    compile_s = round(time.perf_counter() - ct0, 3)
    if rc != 0:
        print(f"COMPILE ERROR: {err}", file=sys.stderr)
        sys.exit(1)

    import polars as pl
    import pandas as pd

    workloads = [
        ("filter_sum", 200000, "filter_sum_legacy", "filter_sum_columnar"),
        ("groupby", 100000, "groupby_legacy", "groupby_columnar"),
        ("join", 25000, "join_legacy", "join_columnar"),
        ("sql_filter_groupby", 100000, None, "sql_filter_groupby"),
    ]

    rows_out = []
    comparisons = []
    try:
        for wname, nrows, leg_mode, col_mode in workloads:
            by_eng = {}
            if leg_mode:
                rc, out, err = run_cmd(["/usr/bin/time", "-l", bin_p, leg_mode, str(nrows)])
                if rc != 0:
                    raise RuntimeError(f"{leg_mode} failed: {err}\n{out}")
                s, chk = parse_samples(out)
                res = summarize("atlas_legacy", wname, nrows, s, parse_rss(err), chk)
                rows_out.append(res)
                by_eng["atlas_legacy"] = res

            rc, out, err = run_cmd(["/usr/bin/time", "-l", bin_p, col_mode, str(nrows)])
            if rc != 0:
                raise RuntimeError(f"{col_mode} failed: {err}\n{out}")
            s, chk = parse_samples(out)
            res = summarize("atlas_columnar", wname, nrows, s, parse_rss(err), chk)
            rows_out.append(res)
            by_eng["atlas_columnar"] = res

            for peng in ("polars", "pandas"):
                rc, out, err = run_cmd(["/usr/bin/time", "-l", sys.executable, "-c", PEER_SCRIPT, peng, wname, str(nrows)])
                if rc != 0:
                    raise RuntimeError(f"{peng} {wname} failed: {err}\n{out}")
                s, chk = parse_samples(out)
                res = summarize(peng, wname, nrows, s, parse_rss(err), chk)
                rows_out.append(res)
                by_eng[peng] = res

            # Parity check
            ref_chk = by_eng["atlas_columnar"]["checksum"]
            for ek, er in by_eng.items():
                if er["checksum"] != ref_chk:
                    raise RuntimeError(f"CHECKSUM MISMATCH on {wname} ({ek}={er['checksum']} vs columnar={ref_chk})")

            col_med = max(by_eng["atlas_columnar"]["median_ms"], 1e-6)
            comp = {
                "workload": wname,
                "rows": nrows,
                "checksum": ref_chk,
                "atlas_columnar_ms": by_eng["atlas_columnar"]["median_ms"],
                "polars_ms": by_eng["polars"]["median_ms"],
                "pandas_ms": by_eng["pandas"]["median_ms"],
                "vs_legacy_speedup": round(by_eng["atlas_legacy"]["median_ms"] / col_med, 2) if "atlas_legacy" in by_eng else None,
                "vs_polars_ratio": round(col_med / max(by_eng["polars"]["median_ms"], 1e-6), 2),
                "vs_pandas_ratio": round(col_med / max(by_eng["pandas"]["median_ms"], 1e-6), 2),
            }
            comparisons.append(comp)
    finally:
        if os.path.exists(bin_p):
            os.remove(bin_p)

    _, noxc_v, _ = run_cmd(["noxc", "version"])
    payload = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "noxc_version": noxc_v.strip(),
        "polars_version": pl.__version__,
        "pandas_version": pd.__version__,
        "polars_max_threads": 1,
        "atlas_compile_release_sec": compile_s,
        "os": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "protocol": "2 warmups + 7 measured runs, median/p95/min/max, external /usr/bin/time -l peak RSS, exact checksum parity",
        "results": rows_out,
        "comparisons": comparisons,
    }

    j_path = os.path.join(RESULTS_DIR, "e2_13_peer_matrix.json")
    c_path = os.path.join(RESULTS_DIR, "e2_13_peer_matrix.csv")
    s_path = os.path.join(RESULTS_DIR, "e2_13_peer_matrix.sha256")
    with open(j_path, "w") as f:
        json.dump(payload, f, indent=2)
    with open(c_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
        w.writeheader()
        w.writerows(rows_out)

    lines = []
    for p in (j_path, c_path):
        h = hashlib.sha256(open(p, "rb").read()).hexdigest()
        lines.append(f"{h}  {os.path.basename(p)}\n")
    with open(s_path, "w") as f:
        f.writelines(lines)

    print(f"E2.13 PEER MATRIX COMPLETE (compile={compile_s}s, polars={pl.__version__}, pandas={pd.__version__}):")
    for c in comparisons:
        print(
            f"  {c['workload']} ({c['rows']}): atlas_col={c['atlas_columnar_ms']} ms, "
            f"polars={c['polars_ms']} ms ({c['vs_polars_ratio']}x col/polars), "
            f"pandas={c['pandas_ms']} ms ({c['vs_pandas_ratio']}x col/pandas), "
            f"vs_legacy={c['vs_legacy_speedup']}x"
        )

if __name__ == "__main__":
    main()
