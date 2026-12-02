#!/usr/bin/env python3
import csv, json, os, platform, re, statistics, subprocess, sys
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BENCH_NOX = os.path.join(ROOT, "benchmarks", "expansion_ii", "bench_e2_9_arrow.nox")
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
    bin_p = "/tmp/atlas_e2_9_arrow_rel"
    rc, _, err = run_cmd(["noxc", "build", "--release", "-o", bin_p, BENCH_NOX])
    if rc != 0:
        print(f"COMPILE ERROR: {err}", file=sys.stderr)
        sys.exit(1)
    try:
        rows_list = [50000, 100000]
        modes = [
            "arrow_file_encode",
            "arrow_file_decode",
            "arrow_stream_encode",
            "arrow_stream_decode",
        ]
        results = []
        for nrows in rows_list:
            for m in modes:
                results.append(measure(bin_p, m, nrows))

        meta = {
            "phase": "E2.9",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "backend": "llvm --release",
            "results": results,
        }
        json_p = os.path.join(RESULTS_DIR, "e2_9_arrow.json")
        csv_p = os.path.join(RESULTS_DIR, "e2_9_arrow.csv")
        with open(json_p, "w", encoding="utf-8") as jf:
            json.dump(meta, jf, indent=2)
        with open(csv_p, "w", newline="", encoding="utf-8") as cf:
            w = csv.DictWriter(cf, fieldnames=list(results[0].keys()))
            w.writeheader()
            w.writerows(results)
        print(f"Wrote {json_p} and {csv_p}")
    finally:
        if os.path.exists(bin_p):
            os.remove(bin_p)

if __name__ == "__main__":
    main()
