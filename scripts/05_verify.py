"""Step 5: verify row counts, semantic view, and agent exist and resolve."""
import sys

from common import DATABASE, SCHEMA, SEMANTIC_VIEW, AGENT, connect

EXPECTED = {  # minimum rows per table
    "PA0000": 100000, "PA0001": 60000, "PA0002": 60000, "PA0006": 60000, "PA0008": 60000,
    "PA0014": 30000, "PA0041": 60000, "HRP1000": 1000, "HRP1001": 60000,
    "HRCM_REQUISITION": 10000, "HRCM_CANDIDATE": 100000, "HRCM_APPLICATION": 100000,
    "REQ_BUDGET_ALLOCATION": 10000, "BPC_HEADCOUNT_PLAN": 100, "BPC_COST_PLAN": 100,
    "HCM_QUALIFICATIONS": 30, "HCM_EMPLOYEE_QUALS": 100000, "HCM_TRAINING": 100000,
    "ATTRITION_RISK": 10000, "LOCATION_COST_INDEX": 15, "MARKET_BENCHMARKS": 1080,
}

conn = connect()
cur = conn.cursor()
failed = False

for table, minimum in EXPECTED.items():
    try:
        n = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        ok = n >= minimum
    except Exception as e:  # noqa: BLE001
        n, ok = str(e).splitlines()[0], False
    failed |= not ok
    print(f"  {'OK ' if ok else 'BAD'} {table:25s} {n}")

for kind, name in (("SEMANTIC VIEWS", SEMANTIC_VIEW), ("AGENTS", AGENT)):
    found = cur.execute(f"SHOW {kind} LIKE '{name}' IN SCHEMA {DATABASE}.{SCHEMA}").fetchall()
    failed |= not found
    print(f"  {'OK ' if found else 'BAD'} {kind.lower()[:-1]:25s} {name}")

# End-to-end: the semantic view resolves and returns rows
try:
    cur.execute(f"""
        SELECT * FROM SEMANTIC_VIEW({DATABASE}.{SCHEMA}.{SEMANTIC_VIEW}
            DIMENSIONS LOCATION_COST_INDEX.LOCATION_NAME, LOCATION_COST_INDEX.METRO_AREA) LIMIT 3""")
    print(f"  OK  semantic view query       {cur.fetchall()}")
except Exception as e:  # noqa: BLE001
    failed = True
    print(f"  BAD semantic view query       {str(e).splitlines()[0]}")

conn.close()
sys.exit(1 if failed else 0)
