#!/usr/bin/env bash
# One-shot setup: infra -> data -> semantic view -> agent -> verify
#   ./setup.sh             generate data with the synthetic generator (~3-5 min)
#   ./setup.sh --prebuilt  load the parquet snapshot from data/ instead
set -euo pipefail
cd "$(dirname "$0")"

PY="${PYTHON:-python3}"
[[ -f config.env ]] || { echo "Missing config.env. Run: cp config.env.example config.env"; exit 1; }

"$PY" -c "import snowflake.connector, pandas, numpy, pyarrow" 2>/dev/null \
  || { echo "Install deps first: $PY -m pip install -r requirements.txt"; exit 1; }

echo "== 1/5 Infra";          "$PY" scripts/01_create_infra.py
if [[ "${1:-}" == "--prebuilt" ]]; then
  echo "== 2/5 Load pre-built data"; "$PY" scripts/02b_load_prebuilt.py
else
  echo "== 2/5 Generate data";       "$PY" scripts/02_generate_data.py
fi
echo "== 3/5 Semantic view";  "$PY" scripts/03_deploy_semantic_view.py
echo "== 4/5 Agent";          "$PY" scripts/04_create_agent.py
echo "== 5/5 Verify";         "$PY" scripts/05_verify.py
echo "Done. Next: see README > 'Run the app'."
