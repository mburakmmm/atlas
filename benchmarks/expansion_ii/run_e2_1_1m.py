#!/usr/bin/env python3
"""
Atlas Expansion II E2.1 — 1,000,000-row Legacy Table vs Columnar DataFrame/Series Benchmark
Measures compilation, build time, sum runtime (7 measured runs after 2 warmups),
logical bytes, and external OS Peak RSS (/usr/bin/time -l) on Apple M4 / macOS arm64.
"""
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
BENCH_NOX = os.path.join(ROOT, "benchmarks", "expansion_ii", "bench_e2_1_1m.nox")
RESULTS_DIR = os.path.join(ROOT, "benchmarks", "expansion_ii", "results")


def run_cmd(cmd):
    t0 = time.monotonic_ns()
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT)
    dt_ns = time.monotonic_ns() - t0
    return p.returncode, p.stdout, p.stderr, dt_ns


def parse_macos_rss_bytes(stderr_text):
    m = re.search(r"^\s*(\d+)\s+maximum resident set size\b", stderr_text, re.MULTILINE)
    return int(m.group(1)) if m else None


def percentile_p95(vals):
    s = sorted(vals)
    idx = min(len(s) - 1, int(round(0.95 * (len(s) - 1))))
    return s[idx]


def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    bin_path = "/tmp/atlas_e2_1_1m_rel"
    rc, _, err, c_ns = run_cmd(["noxc", "build", "--release", "-o", bin_path, BENCH_NOX])
    if rc != 0:
        print(f"COMPILE ERROR: {err}", file=sys.stderr)
        sys.exit(1)

    rc, chk_out, err, _ = run_cmd([bin_path, "check"])
    if rc != 0:
        print(f"CHECK ERROR: {err}", file=sys.stderr)
        sys.exit(1)

    rows = []
    # Logical bytes for 1,000,000 x (int64 id, int64 val_i, float64 val_f) = 24,000,000 bytes (+ bitmap overhead in Series)
    raw_logical_payload = 1000000 * 24

    for mode in ["table", "columnar"]:
        rc, out, err, wall_ns = run_cmd(["/usr/bin/time", "-l", bin_path, mode, "7"])
        if rc != 0:
            print(f"RUN ERROR ({mode}): {err}", file=sys.stderr)
            sys.exit(1)
        sum_ms = []
        build_ms = None
        df_logical = raw_logical_payload
        chk = None
        for line in out.splitlines():
            if line.startswith("SAMPLE|table_1m|"):
                _, _, _, dt_s, b_s, c_s = line.split("|")
                sum_ms.append(int(dt_s) / 1e6)
                build_ms = round(int(b_s) / 1e6, 3)
                chk = int(c_s)
            elif line.startswith("SAMPLE|columnar_1m|"):
                _, _, _, dt_s, b_s, lb_s, c_s = line.split("|")
                sum_ms.append(int(dt_s) / 1e6)
                build_ms = round(int(b_s) / 1e6, 3)
                df_logical = int(lb_s)
                chk = int(c_s)

        rss = parse_macos_rss_bytes(err)
        rows.append({
            "mode": mode,
            "rows": 1000000,
            "build_ms": build_ms,
            "sum_min_ms": round(min(sum_ms), 4),
            "sum_median_ms": round(statistics.median(sum_ms), 4),
            "sum_p95_ms": round(percentile_p95(sum_ms), 4),
            "sum_max_ms": round(max(sum_ms), 4),
            "logical_bytes": df_logical,
            "peak_rss_bytes": rss,
            "rss_amplification_vs_24mb_raw": round(rss / raw_logical_payload, 3) if rss else None,
            "wall_total_ms": round(wall_ns / 1e6, 3),
            "checksum": chk,
        })

    if os.path.exists(bin_path):
        os.remove(bin_path)

    if rows[0]["checksum"] != rows[1]["checksum"]:
        print(f"CHECKSUM MISMATCH: table={rows[0]['checksum']} columnar={rows[1]['checksum']}", file=sys.stderr)
        sys.exit(1)

    tbl, col = rows[0], rows[1]
    summary = {
        "speedup_sum_median": round(tbl["sum_median_ms"] / col["sum_median_ms"], 2) if col["sum_median_ms"] > 0 else None,
        "speedup_build": round(tbl["build_ms"] / col["build_ms"], 2) if col["build_ms"] > 0 else None,
        "rss_ratio_col_vs_table": round(col["peak_rss_bytes"] / tbl["peak_rss_bytes"], 3),
    }

    report = {
        "schema_version": "1.0",
        "phase": "E2.1",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "compile_ms_release": round(c_ns / 1e6, 3),
        "machine": platform.machine(),
        "os": platform.platform(),
        "summary": summary,
        "results": rows,
    }
    json_p = os.path.join(RESULTS_DIR, "e2_1_1m_comparison.json")
    csv_p = os.path.join(RESULTS_DIR, "e2_1_1m_comparison.csv")
    with open(json_p, "w") as f:
        json.dump(report, f, indent=2)
    with open(csv_p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
