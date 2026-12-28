"""Step 2 (alternative): load the pre-built parquet snapshot from data/ instead of generating.

Download data.zip from the repo's GitHub Release and unzip into data/ first, or produce it
yourself with:  python scripts/02_generate_data.py --parquet
"""
import sys

import pandas as pd

from common import ROOT, DATABASE, SCHEMA, connect, load_frames

files = sorted((ROOT / "data").glob("*.parquet"))
if not files:
    sys.exit("No data/*.parquet found. See README > 'Pre-built data'.")

tables = [(f.stem.upper(), pd.read_parquet(f)) for f in files]
print(f"Loading {len(tables)} tables to {DATABASE}.{SCHEMA} ...")
conn = connect()
load_frames(conn, tables)
conn.close()
print("COMPLETE")
