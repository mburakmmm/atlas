#!/usr/bin/env python3
import csv, json, os, platform, re, statistics, subprocess, sys, time
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BENCH_NOX = os.path.join(ROOT, "benchmarks", "expansion_ii", "bench_e2_3_relational.nox")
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

def measure(bin_p, mode, tag, default_rows):
    rc, out, err, w_ns = run_cmd(["/usr/bin/time", "-l", bin_p, mode])
    if rc != 0:
        print(f"RUN ERROR ({mode}): {err}", file=sys.stderr)
        sys.exit(1)
    samples = []
    lbytes = None
    chk = None
    for line in out.splitlines():
        if line.startswith(f"SAMPLE|{tag}|"):
            parts = line.split("|")
            samples.append(int(parts[3]) / 1e6)
            if len(parts) == 6:
                lbytes = int(parts[4])
                chk = int(parts[5])
            else:
                chk = int(parts[4])
    return {
        "mode": mode,
        "tag": tag,
        "rows": default_rows,
        "min_ms": round(min(samples), 3),
        "median_ms": round(statistics.median(samples), 3),
        "p95_ms": round(p95(samples), 3),
        "max_ms": round(max(samples), 3),
        "logical_bytes": lbytes,
        "peak_rss_bytes": parse_rss(err),
        "wall_total_ms": round(w_ns / 1e6, 3),
        "checksum": chk,
    }

def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    bin_p = "/tmp/atlas_e2_3_relational_rel"
    rc, _, err, c_ns = run_cmd(["noxc", "build", "--release", "-o", bin_p, BENCH_NOX])
    if rc != 0:
        print(f"COMPILE ERROR: {err}", file=sys.stderr)
        sys.exit(1)
    rc, _, err, _ = run_cmd([bin_p, "check"])
    if rc != 0:
        print(f"CHECK ERROR: {err}", file=sys.stderr)
        sys.exit(1)

    rows = [
        measure(bin_p, "legacy_gb", "legacy_gb_100k", 100000),
        measure(bin_p, "col_gb", "col_gb_100k", 100000),
        measure(bin_p, "legacy_join", "legacy_join_25k", 25000),
        measure(bin_p, "col_join", "col_join_25k", 25000),
        measure(bin_p, "col_skew_1m", "col_skew_gb_1m", 1000000),
    ]
    if os.path.exists(bin_p):
        os.remove(bin_p)

    assert rows[0]["checksum"] == rows[1]["checksum"], "GroupBy checksum mismatch!"
    assert rows[2]["checksum"] == rows[3]["checksum"], "Join checksum mismatch!"

    rep = {
        "schema_version": "1.0",
        "phase": "E2.3",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "compile_ms_release": round(c_ns / 1e6, 3),
        "machine": platform.machine(),
        "os": platform.platform(),
        "groupby_100k_speedup_median": round(rows[0]["median_ms"] / rows[1]["median_ms"], 2),
        "groupby_100k_rss_ratio": round(rows[1]["peak_rss_bytes"] / rows[0]["peak_rss_bytes"], 3),
        "join_25k_speedup_median": round(rows[2]["median_ms"] / rows[3]["median_ms"], 2),
        "join_25k_rss_ratio": round(rows[3]["peak_rss_bytes"] / rows[2]["peak_rss_bytes"], 3),
        "skew_1m_median_ms": rows[4]["median_ms"],
        "results": rows,
    }
    with open(os.path.join(RESULTS_DIR, "e2_3_relational.json"), "w") as f:
        json.dump(rep, f, indent=2)
    with open(os.path.join(RESULTS_DIR, "e2_3_relational.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(json.dumps(rep, indent=2))

if __name__ == "__main__":
    main()
