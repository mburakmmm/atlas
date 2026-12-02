#!/usr/bin/env python3
"""
Differential SQL oracle comparing Atlas SQLContext against BOTH SQLite (stdlib sqlite3)
and DuckDB across 12 analytical SQL queries (WHERE 3VL, CASE, COALESCE, IN/NOT IN w/ NULL,
BETWEEN/LIKE, GROUP BY/HAVING/aggregates, empty-table COUNT(*), INNER/LEFT JOIN,
WITH CTE, derived subquery, UNION/UNION ALL, and ROW_NUMBER() OVER).
"""
import json, math, os, sqlite3, subprocess, sys
import duckdb

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

USERS_ROWS = [
    (1, "Alice", "Eng", 95000.0, 30),
    (2, "Bob", "Eng", 82000.0, 24),
    (3, "Charlie", "Mkt", None, 29),
    (4, "Diana", "Eng", 110000.0, 35),
    (5, "Evan", "Mkt", 65000.0, None),
    (6, "Fiona", "Sales", 72000.0, 28),
]

ORDERS_ROWS = [
    (101, 1, 500.0),
    (102, 1, 250.0),
    (103, 4, 900.0),
    (104, 6, 120.0),
]

QUERIES = [
    ("q01_where_3vl", "SELECT id, name FROM users WHERE dept = 'Eng' AND salary > 85000 ORDER BY id ASC"),
    ("q02_case_coalesce", "SELECT id, COALESCE(salary, 0.0) AS sal, CASE WHEN salary >= 95000.0 THEN 'high' ELSE 'std' END AS tier FROM users ORDER BY id ASC"),
    ("q03_not_in_null", "SELECT id FROM users WHERE id NOT IN (1, NULL) ORDER BY id ASC"),
    ("q04_between_like", "SELECT id, name FROM users WHERE salary BETWEEN 70000.0 AND 100000.0 AND name LIKE 'A%' ORDER BY id ASC"),
    ("q05_groupby_having", "SELECT dept, COUNT(*) AS cnt, COUNT(salary) AS cnt_sal, SUM(salary) AS sum_sal, AVG(salary) AS avg_sal, MIN(salary) AS min_sal, MAX(salary) AS max_sal FROM users GROUP BY dept HAVING COUNT(*) >= 2 ORDER BY dept ASC"),
    ("q06_empty_ungrouped_agg", "SELECT COUNT(*) AS cnt, SUM(salary) AS tot FROM users WHERE id < 0"),
    ("q07_inner_join", "SELECT o.oid, u.name, o.amount FROM users u INNER JOIN orders o ON u.id = o.user_id ORDER BY o.oid ASC"),
    ("q08_left_join", "SELECT u.id, u.name, o.oid FROM users u LEFT JOIN orders o ON u.id = o.user_id ORDER BY u.id ASC, o.oid ASC"),
    ("q09_cte_with", "WITH eng AS (SELECT id, name, salary FROM users WHERE dept = 'Eng') SELECT id, name FROM eng WHERE salary >= 95000.0 ORDER BY id ASC"),
    ("q10_derived_subq", "SELECT sub.dept, sub.cnt FROM (SELECT dept, COUNT(*) AS cnt FROM users GROUP BY dept) sub ORDER BY sub.dept ASC"),
    ("q11_union", "SELECT name FROM users WHERE dept = 'Sales' UNION SELECT name FROM users WHERE id = 1 ORDER BY name ASC"),
    ("q12_window_rownum", "SELECT id, dept, ROW_NUMBER() OVER (PARTITION BY dept ORDER BY salary DESC) AS rn FROM users WHERE salary IS NOT NULL ORDER BY id ASC"),
]

NOX_SQL_DRIVER = '''
import atlas
from atlas import (
    DType, dtype_int64, dtype_float64, dtype_utf8,
    FrameField, FrameSchema, Series, RelTable, Table,
    series_ints, series_opt_ints, series_floats, series_opt_floats, series_strs,
    SQLContext, table_to_json
)
import nox.os

out_path: str = nox.os.arg(1)
ctx: SQLContext = SQLContext()

u_rt: RelTable = RelTable(
    FrameSchema([
        FrameField("id", dtype_int64(), False),
        FrameField("name", dtype_utf8(), False),
        FrameField("dept", dtype_utf8(), False),
        FrameField("salary", dtype_float64(), True),
        FrameField("age", dtype_int64(), True)
    ]),
    [
        series_ints("id", [1, 2, 3, 4, 5, 6]),
        series_strs("name", ["Alice", "Bob", "Charlie", "Diana", "Evan", "Fiona"]),
        series_strs("dept", ["Eng", "Eng", "Mkt", "Eng", "Mkt", "Sales"]),
        series_opt_floats("salary", [95000.0, 82000.0, 0.0, 110000.0, 65000.0, 72000.0], [True, True, False, True, True, True]),
        series_opt_ints("age", [30, 24, 29, 35, 0, 28], [True, True, True, True, False, True], dtype_int64())
    ],
    6
)
o_rt: RelTable = RelTable(
    FrameSchema([
        FrameField("oid", dtype_int64(), False),
        FrameField("user_id", dtype_int64(), False),
        FrameField("amount", dtype_float64(), False)
    ]),
    [
        series_ints("oid", [101, 102, 103, 104]),
        series_ints("user_id", [1, 1, 4, 6]),
        series_floats("amount", [500.0, 250.0, 900.0, 120.0])
    ],
    4
)
ctx.register_rel("users", u_rt)
ctx.register_rel("orders", o_rt)

queries: list[list[str]] = [
    ["q01_where_3vl", "SELECT id, name FROM users WHERE dept = 'Eng' AND salary > 85000 ORDER BY id ASC"],
    ["q02_case_coalesce", "SELECT id, COALESCE(salary, 0.0) AS sal, CASE WHEN salary >= 95000.0 THEN 'high' ELSE 'std' END AS tier FROM users ORDER BY id ASC"],
    ["q03_not_in_null", "SELECT id FROM users WHERE id NOT IN (1, NULL) ORDER BY id ASC"],
    ["q04_between_like", "SELECT id, name FROM users WHERE salary BETWEEN 70000.0 AND 100000.0 AND name LIKE 'A%' ORDER BY id ASC"],
    ["q05_groupby_having", "SELECT dept, COUNT(*) AS cnt, COUNT(salary) AS cnt_sal, SUM(salary) AS sum_sal, AVG(salary) AS avg_sal, MIN(salary) AS min_sal, MAX(salary) AS max_sal FROM users GROUP BY dept HAVING COUNT(*) >= 2 ORDER BY dept ASC"],
    ["q06_empty_ungrouped_agg", "SELECT COUNT(*) AS cnt, SUM(salary) AS tot FROM users WHERE id < 0"],
    ["q07_inner_join", "SELECT o.oid, u.name, o.amount FROM users u INNER JOIN orders o ON u.id = o.user_id ORDER BY o.oid ASC"],
    ["q08_left_join", "SELECT u.id, u.name, o.oid FROM users u LEFT JOIN orders o ON u.id = o.user_id ORDER BY u.id ASC, o.oid ASC"],
    ["q09_cte_with", "WITH eng AS (SELECT id, name, salary FROM users WHERE dept = 'Eng') SELECT id, name FROM eng WHERE salary >= 95000.0 ORDER BY id ASC"],
    ["q10_derived_subq", "SELECT sub.dept, sub.cnt FROM (SELECT dept, COUNT(*) AS cnt FROM users GROUP BY dept) sub ORDER BY sub.dept ASC"],
    ["q11_union", "SELECT name FROM users WHERE dept = 'Sales' UNION SELECT name FROM users WHERE id = 1 ORDER BY name ASC"],
    ["q12_window_rownum", "SELECT id, dept, ROW_NUMBER() OVER (PARTITION BY dept ORDER BY salary DESC) AS rn FROM users WHERE salary IS NOT NULL ORDER BY id ASC"]
]

import nox.fs
parts: list[str] = ["{"]
i: int = 0
while i < len(queries):
    nm: str = queries[i][0]
    sql: str = queries[i][1]
    t: Table = ctx.execute(sql).to_table()
    js: str = table_to_json(t)
    if i > 0:
        parts.append(",")
    parts.append("\\"" + nm + "\\":" + js)
    i = i + 1
parts.append("}")
import nox.strings
nox.fs.write_string(out_path, nox.strings.join(parts, ""))
print("ATLAS_SQL_ORACLE_OK")
'''

def norm_val(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return round(float(v), 6)
    return str(v)

def norm_rows(cols, rows):
    return [{c: norm_val(r[i]) for i, c in enumerate(cols)} for r in rows]

def main():
    import tempfile
    with tempfile.TemporaryDirectory(prefix="atlas_sql_oracle_") as tmp:
        out_json = os.path.join(tmp, "atlas_sql.json")
        drv = os.path.join(ROOT, "_tmp_sql_oracle_drv.nox")
        try:
            with open(drv, "w", encoding="utf-8") as f:
                f.write(NOX_SQL_DRIVER)
            p = subprocess.run(
                ["noxc", "run", drv, "--", out_json],
                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
            )
            if p.returncode != 0 or "ATLAS_SQL_ORACLE_OK" not in p.stdout:
                print("Atlas SQL driver failed:", p.stdout, p.stderr, file=sys.stderr)
                sys.exit(1)
        finally:
            if os.path.exists(drv):
                os.remove(drv)

        with open(out_json, "r", encoding="utf-8") as jf:
            atlas_res = json.load(jf)

    # SQLite setup
    sq = sqlite3.connect(":memory:")
    sq.execute("CREATE TABLE users (id INTEGER, name TEXT, dept TEXT, salary REAL, age INTEGER)")
    sq.executemany("INSERT INTO users VALUES (?, ?, ?, ?, ?)", USERS_ROWS)
    sq.execute("CREATE TABLE orders (oid INTEGER, user_id INTEGER, amount REAL)")
    sq.executemany("INSERT INTO orders VALUES (?, ?, ?)", ORDERS_ROWS)

    # DuckDB setup
    dk = duckdb.connect()
    dk.execute("CREATE TABLE users (id BIGINT, name VARCHAR, dept VARCHAR, salary DOUBLE, age BIGINT)")
    dk.executemany("INSERT INTO users VALUES (?, ?, ?, ?, ?)", USERS_ROWS)
    dk.execute("CREATE TABLE orders (oid BIGINT, user_id BIGINT, amount DOUBLE)")
    dk.executemany("INSERT INTO orders VALUES (?, ?, ?)", ORDERS_ROWS)

    for qname, sql in QUERIES:
        # Atlas normalized
        a_rows = [{k: norm_val(v) for k, v in row.items()} for row in atlas_res[qname]]

        # SQLite
        cur_s = sq.execute(sql)
        s_cols = [d[0] for d in cur_s.description]
        s_rows = norm_rows(s_cols, cur_s.fetchall())

        # DuckDB (with NULLS LAST for q08 LEFT JOIN consistency with Atlas default nulls_first=False)
        dk_sql = sql.replace("ORDER BY u.id ASC, o.oid ASC", "ORDER BY u.id ASC NULLS LAST, o.oid ASC NULLS LAST")
        cur_d = dk.execute(dk_sql)
        d_cols = [d[0] for d in cur_d.description]
        d_rows = norm_rows(d_cols, cur_d.fetchall())

        assert a_rows == s_rows, f"{qname} mismatch vs SQLite:\nAtlas:  {a_rows}\nSQLite: {s_rows}"
        assert a_rows == d_rows, f"{qname} mismatch vs DuckDB:\nAtlas:  {a_rows}\nDuckDB: {d_rows}"

    sq.close()
    dk.close()
    print(f"SQLITE & DUCKDB {duckdb.__version__} <-> ATLAS SQL DIFFERENTIAL ORACLE ({len(QUERIES)} QUERIES) PASSED!")

if __name__ == "__main__":
    main()
