"""Step 3: create the semantic view from semantic_model/workforce_planning.yaml."""
from common import ROOT, DATABASE, SCHEMA, SEMANTIC_VIEW, connect, render

yaml_text = render((ROOT / "semantic_model" / "workforce_planning.yaml").read_text())
conn = connect()
cur = conn.cursor()

# Bind parameters: the YAML is ~33KB, too big to inline safely
for verify_only in (True, False):
    cur.execute("CALL SYSTEM$CREATE_SEMANTIC_VIEW_FROM_YAML(%s, %s, %s)",
                (f"{DATABASE}.{SCHEMA}", yaml_text, verify_only))
    print(("Validated: " if verify_only else "Created:   ") + str(cur.fetchone()[0]))

conn.close()
print(f"Semantic view: {DATABASE}.{SCHEMA}.{SEMANTIC_VIEW}")
