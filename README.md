# SAP Workforce Planning on Snowflake

AI-powered strategic workforce planning on Snowflake: synthetic SAP HCM data, a **semantic
view** for Cortex Analyst, and a **Cortex Agent** you can chat with in Snowflake Intelligence.
Setup is one SQL file you run in a Snowflake Workspace.

> All data is synthetic. "Acme MedTech" is a fictional ~47K-employee US medical device company.

## Folders

| Folder | What's inside |
|---|---|
| [`1_example_data/`](1_example_data) | The data: 21 parquet files, one per table (~1.6M rows) |
| [`2_setup_scripts/`](2_setup_scripts) | `setup.sql` (run this) and the Python data generator it uses |
| [`3_optional_app/`](3_optional_app) | Optional local Next.js app: dashboard plus AI chat |
| [`4_demo_info/`](4_demo_info) | Demo overview (HTML), data dictionary, and the demo guide |

## Quickstart (about 5 minutes)

1. **Get the files into a Snowflake Workspace.** In Snowsight go to **Projects → Workspaces**,
   then either create one **From Git repository** with this repo's URL, or create a workspace and
   **Upload Folder** with this folder.
2. Open **`2_setup_scripts/setup.sql`**. At the top, set `WORKSPACE_FQN` to your workspace, e.g.
   `USER$.PUBLIC."sap-workforce-planning-snowflake"`.
3. **Run all.** The script creates the warehouse, database, tables, semantic view and agent.
4. Open **AI & ML → Snowflake Intelligence** and pick **Workforce Planning Assistant**. Try:
   *"What would happen if we moved our Fremont engineering workforce to Dallas?"*

Everything lands in `SAP_WORKFORCE_PLANNING.DEMO`, on warehouse `WORKFORCE_PLANNING_WH`.

> **Using an AI coding agent (Cortex Code, Claude, Cursor, …)?** Point it at
> [`AGENTS.md`](AGENTS.md). It has exact steps, a no-workspace CLI path, and verification checks.

## What `setup.sql` does

| Section | Creates |
|---|---|
| 0. Environment | Warehouse, database, schema, stage |
| 1. Example data | Copies `1_example_data/` to a stage and loads all 21 tables |
| 2. Semantic view | `WORKFORCE_PLANNING_SV`: 21 tables, 12 relationships, 10 verified queries |
| 3. Agent | `WORKFORCE_PLANNING_AGENT`: Cortex Analyst and chart tools |
| 4. Generate new data (optional) | `GENERATE_WORKFORCE_DATA(seed, company)` Python procedure |
| 5. Checks | Row counts, a semantic view query, agent check, and commented-out cleanup |

## Data model

| Domain | Tables |
|---|---|
| Core HR (PA infotypes) | `PA0000` actions, `PA0001` org assignment, `PA0002` personal, `PA0006` address, `PA0008` pay, `PA0014` recurring pay, `PA0041` dates |
| Org management | `HRP1000` objects, `HRP1001` relationships |
| Recruiting | `HRCM_REQUISITION`, `HRCM_CANDIDATE`, `HRCM_APPLICATION`, `REQ_BUDGET_ALLOCATION` |
| Planning (BW/BPC) | `BPC_HEADCOUNT_PLAN`, `BPC_COST_PLAN` |
| Skills | `HCM_QUALIFICATIONS`, `HCM_EMPLOYEE_QUALS`, `HCM_TRAINING` |
| ML-derived | `ATTRITION_RISK` |
| Market data | `LOCATION_COST_INDEX` (15 metros), `MARKET_BENCHMARKS` (12 job families × 6 levels × 15 locations) |

## Cleanup

```sql
DROP DATABASE IF EXISTS SAP_WORKFORCE_PLANNING;
DROP WAREHOUSE IF EXISTS WORKFORCE_PLANNING_WH;
```
