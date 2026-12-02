#!/usr/bin/env python3
import csv, json, os, platform, re, statistics, subprocess, sys
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BENCH_NOX = os.path.join(ROOT, "benchmarks", "expansion_ii", "bench_e2_6_spill.nox")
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

def measure(bin_p, mode, rows):
    rc, out, err = run_cmd(["/usr/bin/time", "-l", bin_p, mode, str(rows)])
    if rc != 0:
        print(f"RUN ERROR ({mode}, {rows}): {err}\n{out}", file=sys.stderr)
        sys.exit(1)
    samples = []
    in_b = 0
    bgt = 0
    peak_tracked = 0
    spill_b = 0
    spill_f = 0
    chk = None
    for line in out.splitlines():
        if line.startswith(f"SAMPLE|{mode}|{rows}|"):
            parts = line.split("|")
            # SAMPLE|mode|rows|iter|ns|in_bytes|budget_bytes|peak_tracked|spill_bytes|spill_files|checksum
            samples.append(int(parts[4]) / 1e6)
            in_b = int(parts[5])
            bgt = int(parts[6])
            peak_tracked = max(peak_tracked, int(parts[7]))
            spill_b = max(spill_b, int(parts[8]))
            spill_f = max(spill_f, int(parts[9]))
            chk = int(parts[10])
    return {
        "mode": mode,
        "rows": rows,
        "logical_in_bytes": in_b,
        "budget_bytes": bgt,
        "input_to_budget_ratio": round(in_b / bgt, 2) if bgt > 0 else 0.0,
        "min_ms": round(min(samples), 3),
        "median_ms": round(statistics.median(samples), 3),
        "p95_ms": round(p95(samples), 3),
        "max_ms": round(max(samples), 3),
        "peak_tracked_bytes": peak_tracked,
        "os_peak_rss_bytes": parse_rss(err),
        "spill_bytes": spill_b,
        "spill_files": spill_f,
        "checksum": chk,
    }

def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    bin_p = "/tmp/atlas_e2_6_spill_rel"
    rc, _, err = run_cmd(["noxc", "build", "--release", "-o", bin_p, BENCH_NOX])
    if rc != 0:
        print(f"COMPILE ERROR: {err}", file=sys.stderr)
        sys.exit(1)

    rows_out = []
    pairs = [
        ("sort_inmem", "sort_spill", 30000),
        ("gb_inmem", "gb_spill", 30000),
        ("gb_skew_inmem", "gb_skew_spill", 30000),
        ("join_inmem", "join_spill", 20000),
    ]
    try:
        for m_in, m_sp, n in pairs:
            r_in = measure(bin_p, m_in, n)
            r_sp = measure(bin_p, m_sp, n)
            assert r_in["checksum"] == r_sp["checksum"], (
                f"checksum mismatch {m_in} vs {m_sp}: {r_in['checksum']} vs {r_sp['checksum']}"
            )
            assert r_sp["spill_bytes"] > 0 and r_sp["spill_files"] > 0, (
                f"expected spill_bytes/files > 0 for {m_sp}, got {r_sp}"
            )
            assert r_sp["input_to_budget_ratio"] >= 2.0, (
                f"expected input/budget >= 2.0 for {m_sp}, got {r_sp}"
            )
            rows_out.extend([r_in, r_sp])
    finally:
        if os.path.exists(bin_p):
            os.remove(bin_p)

    ver = run_cmd(["noxc", "version"])[1].strip()
    payload = {
        "benchmark": "e2_6_out_of_core_spill",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "noxc_version": ver,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "results": rows_out,
    }

    j_path = os.path.join(RESULTS_DIR, "e2_6_spill.json")
    with open(j_path, "w") as f:
        json.dump(payload, f, indent=2)

    c_path = os.path.join(RESULTS_DIR, "e2_6_spill.csv")
    fields = list(rows_out[0].keys())
    with open(c_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows_out:
            w.writerow(r)

    print(json.dumps(payload, indent=2))

if __name__ == "__main__":
    main()
