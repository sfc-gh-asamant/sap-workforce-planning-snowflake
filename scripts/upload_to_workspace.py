"""Upload this repo into a Snowflake Workspace (private, under USER$).

  python scripts/upload_to_workspace.py [WORKSPACE_NAME]

Uses SNOWFLAKE_CONNECTION_NAME from config.env. Skips git-ignored/build files.
"""
import sys
from pathlib import Path

import snowflake.connector

from common import ROOT, CONN_NAME

WS = sys.argv[1] if len(sys.argv) > 1 else "SAP_WORKFORCE_PLANNING"
FQN = f"USER$.PUBLIC.{WS}"
SKIP_DIRS = {".git", "node_modules", ".next", "__pycache__", "data"}
SKIP_FILES = {".DS_Store", "snowflake.log", "tsconfig.tsbuildinfo", "next-env.d.ts", ".env.local"}

conn = snowflake.connector.connect(connection_name=CONN_NAME)
cur = conn.cursor()
cur.execute(f"CREATE WORKSPACE IF NOT EXISTS {FQN}")
try:
    cur.execute(f"ALTER WORKSPACE {FQN} ADD LIVE VERSION FROM LAST")
except snowflake.connector.errors.ProgrammingError as e:
    if "live version" not in str(e).lower():
        raise  # an existing live version is fine

files = [p for p in ROOT.rglob("*") if p.is_file()
         and not SKIP_DIRS.intersection(p.relative_to(ROOT).parts) and p.name not in SKIP_FILES]
for p in files:
    rel_dir = p.parent.relative_to(ROOT).as_posix()
    dest = f"snow://workspace/{FQN}/versions/head/" + (f"{rel_dir}/" if rel_dir != "." else "")
    cur.execute(f"PUT 'file://{p.as_posix()}' '{dest}' AUTO_COMPRESS=FALSE OVERWRITE=TRUE")
    print(f"  {p.relative_to(ROOT)}")
conn.close()
print(f"Uploaded {len(files)} files to {FQN}. Open Snowsight > Projects > Workspaces > {WS}, then run setup.ipynb.")
