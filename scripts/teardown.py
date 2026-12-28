"""Drop everything setup.sh created (database + warehouse). Asks for confirmation."""
from common import DATABASE, WAREHOUSE, connect

if input(f"Drop DATABASE {DATABASE} and WAREHOUSE {WAREHOUSE}? Type the database name: ").strip().upper() != DATABASE:
    raise SystemExit("Aborted.")
conn = connect(use_context=False)
cur = conn.cursor()
cur.execute(f"DROP DATABASE IF EXISTS {DATABASE}")
cur.execute(f"DROP WAREHOUSE IF EXISTS {WAREHOUSE}")
conn.close()
print("Removed.")
