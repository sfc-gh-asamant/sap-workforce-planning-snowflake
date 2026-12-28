"""Step 4: create the Cortex Agent on top of the semantic view."""
from common import DATABASE, SCHEMA, SEMANTIC_VIEW, AGENT, WAREHOUSE, COMPANY, connect

spec = f"""
models:
  orchestration: auto
instructions:
  response: >
    You are a strategic workforce planning analyst for {COMPANY}. Answer concisely, lead
    with the number or recommendation, and show a small table when comparing groups.
    All data is synthetic demo data modeled on SAP HCM.
  orchestration: >
    Use the workforce_analyst tool for any question about headcount, compensation,
    attrition, recruiting, requisition budgets, skills, training, headcount/cost plans,
    location cost of living, or market salary benchmarks. For relocation or new-site
    scenarios, compare LOCATION_COST_INDEX and MARKET_BENCHMARKS across the locations involved.
  sample_questions:
    - question: "What is our current headcount by division?"
    - question: "What would happen if we moved our Fremont engineering workforce to Dallas?"
    - question: "What are the key drivers of workforce cost?"
    - question: "If we opened a new site in Denver, how would it compare to current locations?"
    - question: "Which critical open roles are at risk of going unfilled?"
tools:
  - tool_spec:
      type: cortex_analyst_text_to_sql
      name: workforce_analyst
      description: >
        Text-to-SQL over SAP HCM workforce data (PA infotypes, org management, recruiting,
        BPC plans, skills, attrition risk) plus location cost index and market salary benchmarks.
  - tool_spec:
      type: data_to_chart
      name: data_to_chart
      description: Generates charts from query results
tool_resources:
  workforce_analyst:
    semantic_view: {DATABASE}.{SCHEMA}.{SEMANTIC_VIEW}
    execution_environment:
      type: warehouse
      warehouse: {WAREHOUSE}
"""

conn = connect()
cur = conn.cursor()
cur.execute(
    f"CREATE OR REPLACE AGENT {DATABASE}.{SCHEMA}.{AGENT} "
    f"COMMENT = 'Workforce planning agent (synthetic SAP HCM data)' "
    f"PROFILE = '{{\"display_name\": \"Workforce Planning Assistant\", \"color\": \"blue\"}}' "
    f"FROM SPECIFICATION $${spec}$$"
)
print(cur.fetchone()[0])
conn.close()
print(f"Agent: {DATABASE}.{SCHEMA}.{AGENT}  (open in Snowsight > AI & ML > Agents)")
