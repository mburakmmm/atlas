#!/usr/bin/env python3
import csv, json, os, platform, re, statistics, subprocess, sys, time
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BENCH_NOX = os.path.join(ROOT, "benchmarks", "expansion_ii", "bench_e2_2_eager.nox")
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

def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    bin_p = "/tmp/atlas_e2_2_eager_rel"
    rc, _, err, c_ns = run_cmd(["noxc", "build", "--release", "-o", bin_p, BENCH_NOX])
    if rc != 0:
        print(f"COMPILE ERROR: {err}", file=sys.stderr)
        sys.exit(1)
    rc, _, err, _ = run_cmd([bin_p, "check"])
    if rc != 0:
        print(f"CHECK ERROR: {err}", file=sys.stderr)
        sys.exit(1)

    rows = []
    for mode in ["legacy", "expr"]:
        rc, out, err, w_ns = run_cmd(["/usr/bin/time", "-l", bin_p, mode])
        if rc != 0:
            print(f"RUN ERROR ({mode}): {err}", file=sys.stderr)
            sys.exit(1)
        samples = []
        lbytes = 4800000
        chk = None
        for line in out.splitlines():
            if line.startswith("SAMPLE|legacy_200k|"):
                _, _, _, ns, c = line.split("|")
                samples.append(int(ns) / 1e6)
                chk = int(c)
            elif line.startswith("SAMPLE|expr_200k|"):
                _, _, _, ns, lb, c = line.split("|")
                samples.append(int(ns) / 1e6)
                lbytes = int(lb)
                chk = int(c)
        rss = parse_rss(err)
        rows.append({
            "mode": mode,
            "rows": 200000,
            "min_ms": round(min(samples), 3),
            "median_ms": round(statistics.median(samples), 3),
            "p95_ms": round(p95(samples), 3),
            "max_ms": round(max(samples), 3),
            "logical_bytes": lbytes,
            "peak_rss_bytes": rss,
            "wall_total_ms": round(w_ns / 1e6, 3),
            "checksum": chk,
        })

    if os.path.exists(bin_p):
        os.remove(bin_p)
    assert rows[0]["checksum"] == rows[1]["checksum"]
    rep = {
        "schema_version": "1.0",
        "phase": "E2.2",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "compile_ms_release": round(c_ns / 1e6, 3),
        "machine": platform.machine(),
        "os": platform.platform(),
        "speedup_median": round(rows[0]["median_ms"] / rows[1]["median_ms"], 2),
        "rss_ratio_expr_vs_legacy": round(rows[1]["peak_rss_bytes"] / rows[0]["peak_rss_bytes"], 3),
        "results": rows,
    }
    with open(os.path.join(RESULTS_DIR, "e2_2_eager_200k.json"), "w") as f:
        json.dump(rep, f, indent=2)
    with open(os.path.join(RESULTS_DIR, "e2_2_eager_200k.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(json.dumps(rep, indent=2))

if __name__ == "__main__":
    main()
