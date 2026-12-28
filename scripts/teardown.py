"""Drop everything setup created (service, compute pool, database, warehouse). Asks for confirmation."""
from common import DATABASE, WAREHOUSE, COMPUTE_POOL, connect

if input(f"Drop DATABASE {DATABASE}, COMPUTE POOL {COMPUTE_POOL} and WAREHOUSE {WAREHOUSE}? "
         "Type the database name: ").strip().upper() != DATABASE:
    raise SystemExit("Aborted.")
conn = connect(use_context=False)
cur = conn.cursor()
cur.execute(f"DROP DATABASE IF EXISTS {DATABASE}")  # also drops the service and image repo
cur.execute(f"ALTER COMPUTE POOL IF EXISTS {COMPUTE_POOL} STOP ALL")
cur.execute(f"DROP COMPUTE POOL IF EXISTS {COMPUTE_POOL}")
cur.execute(f"DROP WAREHOUSE IF EXISTS {WAREHOUSE}")
conn.close()
print("Removed.")
