"""Step 3: create the semantic view from semantic_model/workforce_planning.yaml."""
from common import ROOT, DATABASE, SCHEMA, SEMANTIC_VIEW, connect, render

yaml_text = render((ROOT / "semantic_model" / "workforce_planning.yaml").read_text())
# $$-quoting avoids bind parameters, whose placeholder style differs between the
# Python connector (%s) and a Workspace's Snowpark session (?)
assert "$$" not in yaml_text, "YAML must not contain '$$'"

conn = connect()
cur = conn.cursor()
for verify_only in ("TRUE", "FALSE"):
    cur.execute(f"CALL SYSTEM$CREATE_SEMANTIC_VIEW_FROM_YAML('{DATABASE}.{SCHEMA}', $${yaml_text}$$, {verify_only})")
    print(("Validated: " if verify_only == "TRUE" else "Created:   ") + str(cur.fetchone()[0]))

conn.close()
print(f"Semantic view: {DATABASE}.{SCHEMA}.{SEMANTIC_VIEW}")
