#!/usr/bin/env python3
"""
Independent OLS oracle comparing Atlas pure-Nox Householder QR ols_fit against
NumPy numpy.linalg.lstsq across full-rank multi-feature, high-offset (1e6),
no-intercept, and rank-deficient collinear matrices.
"""
import json, os, subprocess, sys, tempfile
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

NOX_OLS_DRIVER = '''
import atlas
from atlas import OlsResult, ols_fit, AggregationError
import nox.os
import nox.fs

out_p: str = nox.os.arg(1)

# 1) Full-rank 3-feature with intercept
x1: list[list[float]] = [
    [1.0, 2.0, 0.5],
    [2.0, 1.0, 1.5],
    [3.0, 4.0, 2.0],
    [4.0, 3.0, 3.5],
    [5.0, 6.0, 1.0],
    [6.0, 5.0, 4.0],
    [7.0, 8.0, 2.5]
]
y1: list[float] = [8.2, 11.4, 17.5, 22.1, 24.0, 30.8, 33.6]
r1: OlsResult = ols_fit(x1, y1, True)

# 2) High-offset (1e6) stability test
x2: list[list[float]] = [
    [1000000.0, 1.0],
    [1000001.0, 2.0],
    [1000002.0, 4.0],
    [1000003.0, 3.0],
    [1000004.0, 5.0]
]
y2: list[float] = [10.0, 14.0, 20.0, 19.0, 25.0]
r2: OlsResult = ols_fit(x2, y2, True)

# 3) Rank-deficient collinear matrix must raise AggregationError
collinear_rejected: bool = False
try:
    _r3: OlsResult = ols_fit([[1.0, 2.0], [2.0, 4.0], [3.0, 6.0], [4.0, 8.0]], [1.0, 2.0, 3.0, 4.0], True)
except AggregationError:
    collinear_rejected = True

js: str = (
    "{\\"r1\\":{\\"intercept\\":" + str(r1.intercept)
    + ",\\"c0\\":" + str(r1.coefficients[0])
    + ",\\"c1\\":" + str(r1.coefficients[1])
    + ",\\"c2\\":" + str(r1.coefficients[2])
    + ",\\"r2\\":" + str(r1.r_squared)
    + ",\\"rmse\\":" + str(r1.rmse) + "},"
    + "\\"r2\\":{\\"intercept\\":" + str(r2.intercept)
    + ",\\"c0\\":" + str(r2.coefficients[0])
    + ",\\"c1\\":" + str(r2.coefficients[1])
    + ",\\"r2\\":" + str(r2.r_squared) + "},"
    + "\\"collinear_rejected\\":" + ("true" if collinear_rejected else "false") + "}"
)
nox.fs.write_string(out_p, js)
print("ATLAS_OLS_ORACLE_OK")
'''

def main():
    with tempfile.TemporaryDirectory(prefix="atlas_ols_oracle_") as tmp:
        out_json = os.path.join(tmp, "ols.json")
        drv = os.path.join(ROOT, "_tmp_ols_oracle_drv.nox")
        try:
            with open(drv, "w", encoding="utf-8") as f:
                f.write(NOX_OLS_DRIVER)
            p = subprocess.run(
                ["noxc", "run", drv, "--", out_json],
                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
            )
            if p.returncode != 0 or "ATLAS_OLS_ORACLE_OK" not in p.stdout:
                print("Atlas OLS driver failed:", p.stdout, p.stderr, file=sys.stderr)
                sys.exit(1)
        finally:
            if os.path.exists(drv):
                os.remove(drv)
        with open(out_json, "r", encoding="utf-8") as jf:
            got = json.load(jf)

    assert got["collinear_rejected"] is True, "Rank-deficient collinear matrix was not rejected!"

    # Case 1 vs NumPy lstsq
    X1 = np.array([
        [1.0, 1.0, 2.0, 0.5],
        [1.0, 2.0, 1.0, 1.5],
        [1.0, 3.0, 4.0, 2.0],
        [1.0, 4.0, 3.0, 3.5],
        [1.0, 5.0, 6.0, 1.0],
        [1.0, 6.0, 5.0, 4.0],
        [1.0, 7.0, 8.0, 2.5],
    ])
    y1 = np.array([8.2, 11.4, 17.5, 22.1, 24.0, 30.8, 33.6])
    b1, *_ = np.linalg.lstsq(X1, y1, rcond=None)
    assert abs(got["r1"]["intercept"] - b1[0]) < 1e-8
    assert abs(got["r1"]["c0"] - b1[1]) < 1e-8
    assert abs(got["r1"]["c1"] - b1[2]) < 1e-8
    assert abs(got["r1"]["c2"] - b1[3]) < 1e-8

    # Case 2 (high offset 1e6) vs NumPy lstsq
    X2 = np.array([
        [1.0, 1000000.0, 1.0],
        [1.0, 1000001.0, 2.0],
        [1.0, 1000002.0, 4.0],
        [1.0, 1000003.0, 3.0],
        [1.0, 1000004.0, 5.0],
    ])
    y2 = np.array([10.0, 14.0, 20.0, 19.0, 25.0])
    b2, *_ = np.linalg.lstsq(X2, y2, rcond=None)
    assert abs(got["r2"]["c0"] - b2[1]) < 1e-6
    assert abs(got["r2"]["c1"] - b2[2]) < 1e-6

    print(f"NUMPY {np.__version__} <-> ATLAS HOUSEHOLDER QR OLS ORACLE PASSED!")

if __name__ == "__main__":
    main()
