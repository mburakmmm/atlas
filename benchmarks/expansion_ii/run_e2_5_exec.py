#!/usr/bin/env python3
import csv, json, os, platform, re, statistics, subprocess, sys, time
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BENCH_NOX = os.path.join(ROOT, "benchmarks", "expansion_ii", "bench_e2_5_exec.nox")
RESULTS_DIR = os.path.join(ROOT, "benchmarks", "expansion_ii", "results")

def run_cmd(cmd):
    t0 = time.monotonic_ns()
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT)
    return p.returncode, p.stdout, p.stderr, time.monotonic_ns() - t0

def parse_rss(stderr):
    m = re.search(r"^\s*(\d+)\s+maximum resident set size\b", stderr, re.MULTILINE)
    return int(m.group(1)) if m else None

def p95(vals):
    s = sorted(vals)
    return s[min(len(s) - 1, int(round(0.95 * (len(s) - 1))))]

def measure(bin_p, mode, rows, workers):
    rc, out, err, w_ns = run_cmd(["/usr/bin/time", "-l", bin_p, mode, str(rows), str(workers)])
    if rc != 0:
        print(f"RUN ERROR ({mode}, {rows}, {workers}): {err}\n{out}", file=sys.stderr)
        sys.exit(1)
    samples = []
    clone_ns_vals = []
    clone_bytes = 0
    peak_tracked = 0
    batches = 0
    actual_w = workers
    chk = None
    for line in out.splitlines():
        if line.startswith(f"SAMPLE|{mode}|{rows}|"):
            parts = line.split("|")
            # SAMPLE|mode|rows|actual_w|iter|ns|peak_tracked|clone_ns|clone_bytes|batches|chk
            actual_w = int(parts[3])
            samples.append(int(parts[5]) / 1e6)
            peak_tracked = max(peak_tracked, int(parts[6]))
            clone_ns_vals.append(int(parts[7]))
            clone_bytes = int(parts[8])
            batches = int(parts[9])
            chk = int(parts[10])
    med_ms = statistics.median(samples)
    med_clone_ms = statistics.median(clone_ns_vals) / 1e6
    return {
        "mode": mode,
        "rows": rows,
        "requested_workers": workers,
        "actual_workers": actual_w,
        "min_ms": round(min(samples), 3),
        "median_ms": round(med_ms, 3),
        "p95_ms": round(p95(samples), 3),
        "max_ms": round(max(samples), 3),
        "clone_median_ms": round(med_clone_ms, 3),
        "clone_overhead_pct": round((med_clone_ms / med_ms) * 100.0, 2) if med_ms > 0 else 0.0,
        "clone_bytes": clone_bytes,
        "peak_tracked_bytes": peak_tracked,
        "os_peak_rss_bytes": parse_rss(err),
        "batches_processed": batches,
        "wall_total_ms": round(w_ns / 1e6, 3),
        "checksum": chk,
    }

def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    bin_p = "/tmp/atlas_e2_5_exec_rel"
    rc, _, err, c_ns = run_cmd(["noxc", "build", "--release", "-o", bin_p, BENCH_NOX])
    if rc != 0:
        print(f"COMPILE ERROR: {err}", file=sys.stderr)
        sys.exit(1)

    rows_out = []
    # 1) 500k streaming sink vs in-memory collect
    s_500 = measure(bin_p, "stream_sink", 500000, 1)
    m_500 = measure(bin_p, "inmem_collect", 500000, 1)
    assert s_500["checksum"] == m_500["checksum"], f"500k checksum mismatch {s_500['checksum']} vs {m_500['checksum']}"
    rows_out.extend([s_500, m_500])

    # 2) Parallel Filter+Project & GroupBy scaling calibration at 50k, 200k, 500k across 1w, 2w, 4w
    for op in ["par_fp", "par_gb"]:
        for n in [50000, 200000, 500000]:
            chks = []
            for w in [1, 2, 4]:
                r = measure(bin_p, op, n, w)
                rows_out.append(r)
                chks.append(r["checksum"])
            assert len(set(chks)) == 1, f"checksum mismatch for {op} n={n}: {chks}"

    if os.path.exists(bin_p):
        os.remove(bin_p)

    # Derive speedups vs 1w for each (op, n)
    speedups = {}
    for op in ["par_fp", "par_gb"]:
        for n in [50000, 200000, 500000]:
            m1 = [x["median_ms"] for x in rows_out if x["mode"] == op and x["rows"] == n and x["requested_workers"] == 1][0]
            m2 = [x["median_ms"] for x in rows_out if x["mode"] == op and x["rows"] == n and x["requested_workers"] == 2][0]
            m4 = [x["median_ms"] for x in rows_out if x["mode"] == op and x["rows"] == n and x["requested_workers"] == 4][0]
            speedups[f"{op}_{n}"] = {
                "1w_ms": m1,
                "2w_ms": m2,
                "4w_ms": m4,
                "speedup_2w": round(m1 / m2, 3),
                "speedup_4w": round(m1 / m4, 3),
            }

    rep = {
        "schema_version": "1.0",
        "phase": "E2.5",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "compile_ms_release": round(c_ns / 1e6, 3),
        "machine": platform.machine(),
        "os": platform.platform(),
        "stream_vs_inmem_500k": {
            "stream_peak_tracked_bytes": s_500["peak_tracked_bytes"],
            "inmem_peak_tracked_bytes": m_500["peak_tracked_bytes"],
            "stream_os_peak_rss_bytes": s_500["os_peak_rss_bytes"],
            "inmem_os_peak_rss_bytes": m_500["os_peak_rss_bytes"],
            "tracked_mem_ratio_stream_vs_inmem": round(s_500["peak_tracked_bytes"] / m_500["peak_tracked_bytes"], 4),
        },
        "parallel_scaling": speedups,
        "results": rows_out,
    }
    with open(os.path.join(RESULTS_DIR, "e2_5_exec.json"), "w") as f:
        json.dump(rep, f, indent=2)
    with open(os.path.join(RESULTS_DIR, "e2_5_exec.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
        w.writeheader()
        w.writerows(rows_out)
    print(json.dumps(rep, indent=2))

if __name__ == "__main__":
    main()
