"""Step 6: functional tests - Cortex Analyst answers key questions and the agent responds.

Runs locally (connections.toml) or inside a Snowflake Workspace (active session).
"""
import json
import sys

from common import DATABASE, SCHEMA, SEMANTIC_VIEW, AGENT, connect, rest_post

ANALYST_QUESTIONS = [
    "What is our current headcount by division?",
    "How many open requisitions are there by role criticality?",
    "Compare Fremont and Dallas on cost of living and median engineering salary",
    "Which job families face the worst talent shortages?",
]
AGENT_QUESTION = "What would happen if we moved our Fremont engineering workforce to Dallas?"

conn = connect()
cur = conn.cursor()
failures = 0


def report(ok, label, detail=""):
    global failures
    failures += not ok
    print(f"  {'PASS' if ok else 'FAIL'}  {label}" + (f"  -> {detail}" if detail else ""))


print("Cortex Analyst (semantic view):")
for q in ANALYST_QUESTIONS:
    try:
        r = rest_post(conn, "/api/v2/cortex/analyst/message", {
            "messages": [{"role": "user", "content": [{"type": "text", "text": q}]}],
            "semantic_view": f"{DATABASE}.{SCHEMA}.{SEMANTIC_VIEW}",
        })
        r.raise_for_status()
        blocks = r.json()["message"]["content"]
        sql = next((b["statement"] for b in blocks if b["type"] == "sql"), None)
        if not sql:
            report(False, q, "no SQL returned")
            continue
        rows = cur.execute(sql).fetchall()
        report(len(rows) > 0, q, f"{len(rows)} rows")
    except Exception as e:  # noqa: BLE001
        report(False, q, str(e)[:200])

print("Cortex Agent:")
try:
    r = rest_post(conn, f"/api/v2/databases/{DATABASE}/schemas/{SCHEMA}/agents/{AGENT}:run", {
        "messages": [{"role": "user", "content": [{"type": "text", "text": AGENT_QUESTION}]}],
        "stream": False,
    })
    r.raise_for_status()
    body = r.json()
    content = body.get("content") or body.get("message", {}).get("content", [])
    text = " ".join(c.get("text", "") for c in content if c.get("type") == "text").strip()
    used_tool = any(c.get("type") in ("tool_use", "tool_result") for c in content)
    report(bool(text) and used_tool, AGENT_QUESTION, text[:160].replace("\n", " ") or json.dumps(body)[:200])
except Exception as e:  # noqa: BLE001
    report(False, AGENT_QUESTION, str(e)[:200])

conn.close()
print(f"\n{'ALL TESTS PASSED' if not failures else f'{failures} FAILED'}")
sys.exit(1 if failures else 0)
