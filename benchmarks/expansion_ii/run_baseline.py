#!/usr/bin/env python3
"""
Atlas Expansion II — Baseline Benchmark & External OS RSS Runner (E2.0.5)
Dev/oracle harness only; product has 0 Python dependencies.
Protocol (ATLAS_EXPANSION_AGENTS.md §17):
- Separate compilation time from runtime execution time.
- Warmup >= 2, Measured iterations >= 7 (in baseline_suite.nox monotonic_ns).
- Measure external OS Peak RSS using `/usr/bin/time -l` (macOS bytes).
- Compute min / median / p95 / max, record peer availability ("unavailable" if missing),
  emit raw CSV/JSON reports + SHA256 manifest + frozen checksum fixtures.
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
BENCH_NOX = os.path.join(ROOT, "benchmarks", "expansion_ii", "baseline_suite.nox")
RESULTS_DIR = os.path.join(ROOT, "benchmarks", "expansion_ii", "results")
FIXTURES_DIR = os.path.join(ROOT, "tests", "expansion_ii", "fixtures")


def run_cmd(cmd):
    t0 = time.monotonic_ns()
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT)
    dt_ns = time.monotonic_ns() - t0
    return p.returncode, p.stdout, p.stderr, dt_ns


def parse_macos_rss_bytes(stderr_text):
    m = re.search(r"^\s*(\d+)\s+maximum resident set size\b", stderr_text, re.MULTILINE)
    if m:
        return int(m.group(1))
    return None


def percentile_p95(vals):
    s = sorted(vals)
    idx = min(len(s) - 1, int(round(0.95 * (len(s) - 1))))
    return s[idx]


def collect_env():
    def out(cmd):
        try:
            return subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT).strip()
        except Exception:
            return "unavailable"

    peers = {}
    for pkg in ["pandas", "polars", "pyarrow", "numpy"]:
        try:
            m = __import__(pkg)
            peers[pkg] = getattr(m, "__version__", "installed")
        except Exception:
            peers[pkg] = "unavailable"

    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "git_head": out(["git", "rev-parse", "HEAD"]),
        "noxc_version": out(["noxc", "version"]),
        "os": platform.platform(),
        "machine": platform.machine(),
        "cpu": out(["sysctl", "-n", "machdep.cpu.brand_string"]),
        "logical_cpus": out(["sysctl", "-n", "hw.ncpu"]),
        "ram_bytes": out(["sysctl", "-n", "hw.memsize"]),
        "python_harness_version": platform.python_version(),
        "peers": peers,
    }


def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    os.makedirs(FIXTURES_DIR, exist_ok=True)

    env = collect_env()
    compile_targets = [
        ("llvm_release", ["noxc", "build", "--release", "-o", "/tmp/atlas_base_rel", BENCH_NOX], "/tmp/atlas_base_rel"),
        ("llvm_default", ["noxc", "build", "-o", "/tmp/atlas_base_dbg", BENCH_NOX], "/tmp/atlas_base_dbg"),
        ("qbe", ["noxc", "build", "--backend", "qbe", "-o", "/tmp/atlas_base_qbe", BENCH_NOX], "/tmp/atlas_base_qbe"),
    ]

    compile_metrics = {}
    for label, cmd, bin_path in compile_targets:
        rc, stdout, stderr, dt_ns = run_cmd(cmd)
        if rc != 0:
            print(f"COMPILE ERROR ({label}): {stderr}", file=sys.stderr)
            sys.exit(1)
        compile_metrics[label] = {
            "compile_ms": round(dt_ns / 1e6, 3),
            "binary_bytes": os.path.getsize(bin_path),
        }

    # 1. Generate frozen verification fixtures from release binary
    rc, out, err, _ = run_cmd(["/tmp/atlas_base_rel", "check"])
    if rc != 0:
        print(f"CHECK ERROR: {err}", file=sys.stderr)
        sys.exit(1)
    fixtures = {}
    for line in out.splitlines():
        if line.startswith("FIXTURE_CHECKSUM|"):
            _, name, val = line.split("|")
            fixtures[name] = int(val)

    # Also verify QBE checksum parity
    rc_q, out_q, err_q, _ = run_cmd(["/tmp/atlas_base_qbe", "check"])
    if rc_q != 0:
        print(f"QBE CHECK ERROR: {err_q}", file=sys.stderr)
        sys.exit(1)
    qbe_fixtures = {}
    for line in out_q.splitlines():
        if line.startswith("FIXTURE_CHECKSUM|"):
            _, name, val = line.split("|")
            qbe_fixtures[name] = int(val)
    if qbe_fixtures != fixtures:
        print(f"QBE PARITY MISMATCH: llvm={fixtures} qbe={qbe_fixtures}", file=sys.stderr)
        sys.exit(1)

    fixture_payload = {
        "version": "1.2.0",
        "git_head": env["git_head"],
        "noxc_version": env["noxc_version"],
        "checksums_llvm_qbe_verified": fixtures,
    }
    with open(os.path.join(FIXTURES_DIR, "baseline_checksums.json"), "w") as f:
        json.dump(fixture_payload, f, indent=2)

    # 2. Measure workloads (warmed monotonic loops + external /usr/bin/time -l OS Peak RSS)
    workloads = [
        ("numeric", 7, 100000, 3200000, "100k rows x 4 cols (i64,str,i64,f64)"),
        ("parallel", 7, 100000, 3200000, "100k rows parallel filter+groupby"),
        ("groupby", 7, 50000, 1600000, "50k rows, 10 groups, 5 aggs"),
        ("window", 7, 50000, 1600000, "50k rows, 10 parts, 4 windows"),
        ("csv", 7, 25000, 625000, "25k rows CSV parse+dump"),
        ("json", 7, 20000, 1200000, "20k rows pos_* tape JSON parse+dump"),
    ]

    records = []
    for mode, iters, rows, est_logical_bytes, desc in workloads:
        rc, out, err, wall_ns = run_cmd(["/usr/bin/time", "-l", "/tmp/atlas_base_rel", mode, str(iters)])
        if rc != 0:
            print(f"WORKLOAD ERROR ({mode}): {err}", file=sys.stderr)
            sys.exit(1)
        samples_ns = []
        checksum = None
        wname = None
        for line in out.splitlines():
            if line.startswith("SAMPLE|"):
                _, wn, _idx, ns_s, chk_s = line.split("|")
                wname = wn
                samples_ns.append(int(ns_s))
                checksum = int(chk_s)
        rss_bytes = parse_macos_rss_bytes(err)
        samples_ms = [s / 1e6 for s in samples_ns]
        records.append({
            "workload": wname or mode,
            "description": desc,
            "backend": "llvm --release",
            "warmup_runs": 2,
            "measured_runs": len(samples_ms),
            "rows": rows,
            "logical_bytes_est": est_logical_bytes,
            "peak_rss_bytes": rss_bytes,
            "rss_amplification_vs_logical": round(rss_bytes / est_logical_bytes, 2) if rss_bytes else None,
            "min_ms": round(min(samples_ms), 3),
            "median_ms": round(statistics.median(samples_ms), 3),
            "p95_ms": round(percentile_p95(samples_ms), 3),
            "max_ms": round(max(samples_ms), 3),
            "wall_total_ms": round(wall_ns / 1e6, 3),
            "checksum": checksum,
            "pandas_ms": "unavailable",
            "polars_ms": "unavailable",
        })

    # Cold standalone RSS test for 100k Table
    rc, out, err, _ = run_cmd(["/usr/bin/time", "-l", "/tmp/atlas_base_rel", "rss_100k"])
    if rc == 0:
        for line in out.splitlines():
            if line.startswith("COLD_RSS_100K|"):
                _, ns_s, chk_s = line.split("|")
                rss_bytes = parse_macos_rss_bytes(err)
                records.append({
                    "workload": "cold_table_build_100k",
                    "description": "Cold process: allocate 100k Table + numeric + groupby",
                    "backend": "llvm --release",
                    "warmup_runs": 0,
                    "measured_runs": 1,
                    "rows": 100000,
                    "logical_bytes_est": 3200000,
                    "peak_rss_bytes": rss_bytes,
                    "rss_amplification_vs_logical": round(rss_bytes / 3200000, 2) if rss_bytes else None,
                    "min_ms": round(int(ns_s) / 1e6, 3),
                    "median_ms": round(int(ns_s) / 1e6, 3),
                    "p95_ms": round(int(ns_s) / 1e6, 3),
                    "max_ms": round(int(ns_s) / 1e6, 3),
                    "wall_total_ms": round(int(ns_s) / 1e6, 3),
                    "checksum": int(chk_s),
                    "pandas_ms": "unavailable",
                    "polars_ms": "unavailable",
                })

    for _, _, bin_path in compile_targets:
        if os.path.exists(bin_path):
            os.remove(bin_path)

    report = {
        "schema_version": "1.0",
        "atlas_version": "1.2.0",
        "environment": env,
        "compile_metrics": compile_metrics,
        "workloads": records,
    }
    json_path = os.path.join(RESULTS_DIR, "baseline-v1.2.0.json")
    with open(json_path, "w") as f:
        json.dump(report, f, indent=2)

    csv_path = os.path.join(RESULTS_DIR, "baseline-v1.2.0.csv")
    fieldnames = list(records[0].keys())
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(records)

    manifest_path = os.path.join(RESULTS_DIR, "MANIFEST.sha256")
    with open(manifest_path, "w") as f:
        for p in [json_path, csv_path]:
            h = hashlib.sha256(open(p, "rb").read()).hexdigest()
            f.write(f"{h}  {os.path.basename(p)}\n")

    print(f"Wrote {json_path}, {csv_path}, {manifest_path}")


if __name__ == "__main__":
    main()
