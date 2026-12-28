"""Step 1: create warehouse, database, schema."""
from common import connect, DATABASE, SCHEMA, WAREHOUSE

conn = connect(use_context=False)
cur = conn.cursor()
for sql in [
    f"CREATE WAREHOUSE IF NOT EXISTS {WAREHOUSE} WAREHOUSE_SIZE = XSMALL "
    "AUTO_SUSPEND = 60 AUTO_RESUME = TRUE INITIALLY_SUSPENDED = TRUE",
    f"CREATE DATABASE IF NOT EXISTS {DATABASE} COMMENT = 'Synthetic SAP workforce planning demo'",
    f"CREATE SCHEMA IF NOT EXISTS {DATABASE}.{SCHEMA}",
    f"CREATE STAGE IF NOT EXISTS {DATABASE}.{SCHEMA}.SETUP_STAGE",
]:
    print(f"> {sql.split(' COMMENT')[0][:90]}")
    cur.execute(sql)
conn.close()
print(f"Infra ready: {DATABASE}.{SCHEMA} on {WAREHOUSE}")
