# AGENTS.md: setup instructions for AI coding agents

This repo builds a Snowflake demo: synthetic SAP HCM workforce data (21 tables), a semantic
view for Cortex Analyst, and a Cortex Agent. Follow these steps exactly.

## Facts you need

- Target objects (hardcoded in `2_setup_scripts/setup.sql`):
  - database/schema `SAP_WORKFORCE_PLANNING.DEMO`
  - warehouse `WORKFORCE_PLANNING_WH`
  - semantic view `WORKFORCE_PLANNING_SV`
  - agent `WORKFORCE_PLANNING_AGENT`
  - stage `SETUP_STAGE`
  - procedure `GENERATE_WORKFORCE_DATA(INT, STRING)`
- Role: `ACCOUNTADMIN`, or any role that can create a database and warehouse. If you use
  another role, change the `USE ROLE` line in Section 0.
- Requires Cortex Analyst and Cortex Agents in the account's region, or cross-region
  inference enabled.
- Every statement is idempotent (`IF NOT EXISTS` / `OR REPLACE`), so re-running is safe.
- Do not commit `3_optional_app/.env.local` or anything matching `4_demo_info/PRIVATE_*`.

## Path A: run inside a Snowflake Workspace (what humans do)

1. Put the repo in a workspace (Snowsight → Projects → Workspaces → From Git repository, or
   upload the folder). Creating a git-backed workspace is UI-only.
2. In `2_setup_scripts/setup.sql`, set `WORKSPACE_FQN` to the workspace, e.g.
   `USER$.PUBLIC."sap-workforce-planning-snowflake"`. If the repo sits in a subfolder, set
   `REPO_FOLDER` (with a trailing slash).
3. Run the whole file. Section 1 copies the parquet files from the workspace to `@SETUP_STAGE`
   with `COPY FILES`, because `COPY INTO` cannot read `snow://workspace/` paths directly.

## Path B: run from a CLI or connector, with no workspace

`setup.sql` reads files from a workspace in two statements. Upload the files to the stage
yourself instead, and skip those two statements.

1. Run Section 0 of `setup.sql`: everything from `USE ROLE` through `CREATE FILE FORMAT`.
2. Upload the files, from the repo root:
   ```sql
   PUT file://1_example_data/*.parquet @SAP_WORKFORCE_PLANNING.DEMO.SETUP_STAGE/data/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
   PUT file://2_setup_scripts/generate_workforce_data.py @SAP_WORKFORCE_PLANNING.DEMO.SETUP_STAGE/code/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
   ```
3. Run the rest of `setup.sql` **except** the `SET COPY_DATA_CMD`, `EXECUTE IMMEDIATE $COPY_DATA_CMD`,
   `SET COPY_CODE_CMD` and `EXECUTE IMMEDIATE $COPY_CODE_CMD` statements. The
   `SET WORKSPACE_FQN` / `SET REPO_FOLDER` lines at the top are harmless either way.
4. Splitting tip: the file has `$$`-quoted blocks, which include the agent spec and a scripting
   loop. Use a client that understands `$$`, such as `snow sql -f`, Python
   `conn.execute_string()` or a Snowsight worksheet. Don't naively split on `;`.

## Verify (run these, expect these)

```sql
SELECT COUNT(*) FROM SAP_WORKFORCE_PLANNING.DEMO.PA0000;              -- 189728
SELECT COUNT(*) FROM SAP_WORKFORCE_PLANNING.DEMO.MARKET_BENCHMARKS;   -- 1080
SELECT COUNT(*) FROM SAP_WORKFORCE_PLANNING.INFORMATION_SCHEMA.TABLES
 WHERE TABLE_SCHEMA = 'DEMO' AND TABLE_TYPE = 'BASE TABLE';          -- 21
SHOW SEMANTIC VIEWS LIKE 'WORKFORCE_PLANNING_SV' IN SCHEMA SAP_WORKFORCE_PLANNING.DEMO;  -- 1 row
SHOW AGENTS LIKE 'WORKFORCE_PLANNING_AGENT' IN SCHEMA SAP_WORKFORCE_PLANNING.DEMO;       -- 1 row
```

Functional check: ask the agent, or Cortex Analyst against the semantic view, *"Compare Fremont
and Dallas on cost of living and median engineering salary"*. Expect a cost-of-living index of
192 for Fremont vs 102 for Dallas, and an engineering P50 of roughly $208K vs $149K.

## Optional pieces

- **New data:** `CALL SAP_WORKFORCE_PLANNING.DEMO.GENERATE_WORKFORCE_DATA(<seed>, 'Acme MedTech');`
  This overwrites all 21 tables (2–3 minutes). Seed 42 reproduces `1_example_data/` exactly.
- **Regenerate the parquet locally:** `python 2_setup_scripts/generate_workforce_data.py --parquet 1_example_data`
  (needs pandas, numpy, pyarrow).
- **App:** see `3_optional_app/README.md`. It needs Node 20+, `npm install`, and a `.env.local`
  with account, user and PAT. `npm run dev` serves on :3000. API routes: `/api/headcount`,
  `/api/attrition`, `/api/compensation`, `/api/recruiting`, and `POST /api/chat {"question": "..."}`.

## Known gotchas

- An account identifier with `_` must become `-` in REST hostnames, or TLS fails. The app
  already handles this.
- `SEMANTIC_VIEW(...)` queries can't mix `FACTS` and `DIMENSIONS`.
- Cleanup: `DROP DATABASE SAP_WORKFORCE_PLANNING; DROP WAREHOUSE WORKFORCE_PLANNING_WH;`
