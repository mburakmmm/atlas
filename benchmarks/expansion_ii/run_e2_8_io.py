#!/usr/bin/env python3
import csv, json, os, platform, re, statistics, subprocess, sys
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BENCH_NOX = os.path.join(ROOT, "benchmarks", "expansion_ii", "bench_e2_8_io.nox")
RESULTS_DIR = os.path.join(ROOT, "benchmarks", "expansion_ii", "results")

def run_cmd(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT)
    return p.returncode, p.stdout, p.stderr

def parse_rss(stderr):
    m = re.search(r"^\s*(\d+)\s+maximum resident set size\b", stderr, re.MULTILINE)
    return int(m.group(1)) if m else None

def p95(vals):
    s = sorted(vals)
    return s[min(len(s) - 1, int(round(0.95 * (len(s) - 1))))]

def measure(bin_p, cli_mode, rows):
    rc, out, err = run_cmd(["/usr/bin/time", "-l", bin_p, cli_mode, str(rows)])
    if rc != 0:
        print(f"RUN ERROR ({cli_mode}, {rows}): {err}\n{out}", file=sys.stderr)
        sys.exit(1)
    samples = []
    tag = None
    chk = None
    bcount = 0
    for line in out.splitlines():
        if line.startswith("SAMPLE|"):
            parts = line.split("|")
            tag = parts[1]
            samples.append(int(parts[4]) / 1e6)
            chk = int(parts[5])
            if len(parts) > 6:
                bcount = int(parts[6])
    med_ms = statistics.median(samples)
    mb_s = round((bcount / (1024.0 * 1024.0)) / (med_ms / 1000.0), 2) if (bcount > 0 and med_ms > 0) else None
    return {
        "mode": tag or cli_mode,
        "rows": rows,
        "bytes": bcount,
        "throughput_mb_s": mb_s,
        "min_ms": round(min(samples), 3),
        "median_ms": round(med_ms, 3),
        "p95_ms": round(p95(samples), 3),
        "max_ms": round(max(samples), 3),
        "os_peak_rss_bytes": parse_rss(err),
        "checksum": chk,
    }

def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    bin_p = "/tmp/atlas_e2_8_io_rel"
    rc, _, err = run_cmd(["noxc", "build", "--release", "-o", bin_p, BENCH_NOX])
    if rc != 0:
        print(f"COMPILE ERROR: {err}", file=sys.stderr)
        sys.exit(1)

    cases = [
        ("csv_legacy", 50000),
        ("csv_batch", 50000),
        ("csv_batch", 200000),
        ("csv_proj2", 200000),
        ("ndjson_batch", 100000),
        ("csv_sink", 200000),
    ]
    rows_out = []
    try:
        for cli_m, n in cases:
            rows_out.append(measure(bin_p, cli_m, n))
    finally:
        if os.path.exists(bin_p):
            os.remove(bin_p)

    ver = run_cmd(["noxc", "version"])[1].strip()
    payload = {
        "benchmark": "e2_8_dataset_io_db",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "noxc_version": ver,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "results": rows_out,
    }

    jpath = os.path.join(RESULTS_DIR, "e2_8_io.json")
    with open(jpath, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    cpath = os.path.join(RESULTS_DIR, "e2_8_io.csv")
    with open(cpath, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["mode", "rows", "bytes", "throughput_mb_s", "min_ms", "median_ms", "p95_ms", "max_ms", "os_peak_rss_bytes", "checksum"],
        )
        w.writeheader()
        w.writerows(rows_out)

    print(json.dumps(payload, indent=2))

if __name__ == "__main__":
    main()
