# SAP Workforce Planning on Snowflake

An end-to-end, reproducible demo of **AI-powered strategic workforce planning** on Snowflake:
synthetic SAP HCM data, a **semantic view** for Cortex Analyst, a **Cortex Agent**, and a local
**Next.js app** (chat + dashboard). A single command builds everything in an empty account.

> All data is synthetic. "Acme MedTech" is a fictional ~47K-employee US medical device company.

```
SAP-style tables (21)  ──►  Semantic view  ──►  Cortex Agent (Snowflake Intelligence)
  PA / HRP / HRCM /         WORKFORCE_         WORKFORCE_PLANNING_AGENT
  BPC / HCM / market        PLANNING_SV   └──►  Next.js app (Cortex Analyst REST + SQL)
```

## What's inside

| Path | What |
|---|---|
| `setup.sh` | One-shot local setup: infra → data → semantic view → agent → verify |
| `setup.ipynb` | Same pipeline as a notebook, run inside a **Snowflake Workspace** (plus tests + app deploy) |
| `scripts/01_create_infra.py` | Warehouse, database, schema |
| `scripts/02_generate_data.py` | Deterministic synthetic data generator (21 tables, ~1.6M rows, ~10s) |
| `scripts/02b_load_prebuilt.py` | Alternative: load the parquet snapshot from `data/` |
| `scripts/03_deploy_semantic_view.py` | Creates the semantic view from `semantic_model/workforce_planning.yaml` |
| `scripts/04_create_agent.py` | Creates the Cortex Agent (Analyst + chart tools) |
| `scripts/05_verify.py` | Row counts + object checks |
| `scripts/06_test_agent.py` | Functional tests: Cortex Analyst answers key questions; agent answers a scenario |
| `scripts/07_deploy_app.py` | Creates image repo, compute pool, and SPCS service; prints the app URL |
| `scripts/upload_to_workspace.py` | Creates a private Workspace and uploads this repo into it |
| `app/build_and_push.sh` | Builds the app image (linux/amd64) and pushes it to the Snowflake image repo |
| `scripts/teardown.py` | Drops the database and warehouse (asks to confirm) |
| `semantic_model/` | Semantic model YAML template (21 tables, 12 relationships, 10 verified queries) |
| `app/` | Next.js 15 + Tailwind + Recharts app: NL chat via Cortex Analyst, KPI dashboard |
| `docs/overview.html` | Presentation / walkthrough of the demo (open in a browser) |
| `docs/data_dictionary.html`, `docs/data_reference.txt` | Table and column reference |

## Data model

| Domain | Tables |
|---|---|
| Core HR (PA infotypes) | `PA0000` actions, `PA0001` org assignment, `PA0002` personal, `PA0006` address, `PA0008` basic pay, `PA0014` recurring pay, `PA0041` dates |
| Org management | `HRP1000` objects, `HRP1001` relationships |
| Recruiting | `HRCM_REQUISITION`, `HRCM_CANDIDATE`, `HRCM_APPLICATION`, `REQ_BUDGET_ALLOCATION` |
| Planning (BW/BPC) | `BPC_HEADCOUNT_PLAN`, `BPC_COST_PLAN` |
| Skills | `HCM_QUALIFICATIONS`, `HCM_EMPLOYEE_QUALS`, `HCM_TRAINING` |
| ML-derived | `ATTRITION_RISK` |
| External / Marketplace-style | `LOCATION_COST_INDEX` (15 metros), `MARKET_BENCHMARKS` (12 families × 6 levels × 15 locations) |

Realism: event-based history 2020–2026, seasonal hiring, tenure-correlated attrition, comp bands
by level, 850 open / 200 pending / 120 on-hold / 180 cancelled reqs with live candidate pipelines
and budget-reallocation flags.

## Quickstart

**Prereqs:** Python 3.9+, a Snowflake connection in `~/.snowflake/connections.toml`, a role that
can create a database + warehouse (default `ACCOUNTADMIN`), and Cortex Analyst / Agents available
in your region (or cross-region inference enabled).

```bash
git clone <this repo> && cd sap-workforce-planning-snowflake
python3 -m pip install -r requirements.txt
cp config.env.example config.env      # set SNOWFLAKE_CONNECTION_NAME, names, company
bash setup.sh                          # generate data and build everything
```

Then open **Snowsight → AI & ML → Snowflake Intelligence / Agents → Workforce Planning Assistant**.

### Pre-built data (optional)

Instead of generating, load the exact snapshot from the GitHub Release:

```bash
# download data.zip from the latest Release, then:
unzip data.zip -d data/
bash setup.sh --prebuilt
```

The generator is seeded, so both paths produce the same data. To rebuild the snapshot yourself,
run `python3 scripts/02_generate_data.py --parquet`.

## Run it all inside Snowflake (Workspace + SPCS)

Everything except the one-time image build runs in a Snowflake Workspace:

```bash
cp config.env.example config.env          # set names; SNOWFLAKE_CONNECTION_NAME is only used for upload/push
python3 scripts/upload_to_workspace.py    # creates USER$.PUBLIC.SAP_WORKFORCE_PLANNING and uploads the repo
bash app/build_and_push.sh                # one time, needs Docker + Snowflake CLI (`snow`)
```

Then in Snowsight go to **Projects → Workspaces → SAP_WORKFORCE_PLANNING**, open `setup.ipynb`,
connect to a notebook service, and choose **Run all**. The notebook builds the data, semantic
view and agent, runs the verification and functional tests, then deploys the app to Snowpark
Container Services and prints its URL. Users sign in with their Snowflake account; inside SPCS
the app uses the service's OAuth token, so no PAT is needed.

You can also run it headlessly, e.g. from a task or CI:

```sql
EXECUTE CODE BUNDLE FROM 'snow://workspace/USER$.PUBLIC.SAP_WORKFORCE_PLANNING/versions/live'
  ENTRYPOINT = 'setup.ipynb'
  WITH SPECIFICATION $$
bundle:
  type: custom
  compute_type: compute_pool
  language: python
  compute_options:
    compute_pool: SYSTEM_COMPUTE_POOL_CPU
    query_warehouse: COMPUTE_WH
    runtime_version: 'V2.9-CPU-PY3.12'
$$;
```

## Run the app locally

```bash
cd app
cp .env.example .env.local    # account, user, PAT, warehouse/db/schema
npm install
npm run dev                   # http://localhost:3000
```

Auth uses a **Programmatic Access Token** (Snowsight → your profile → Settings → Authentication).
The PAT's role needs USAGE on the warehouse/database/schema, SELECT on the tables, and access to
the semantic view.

## Questions to try

- What is our current headcount by division?
- *What would happen if we moved our Fremont engineering workforce to Dallas?*
- *What are the key drivers of workforce cost?*
- *If we opened a new site in Denver, how would it compare to current locations?*
- Which critical open roles are at risk of going unfilled, and what budget can be reallocated?
- Which job families and locations face the worst talent shortages?
- What are the top flight-risk factors for high-risk employees?

## Customizing

- **Names:** edit `config.env` (`WP_DATABASE`, `WP_SCHEMA`, `WP_WAREHOUSE`, `WP_ROLE`,
  `WP_COMPANY_NAME`). Keep `WP_COMPANY_NAME` free of single quotes; it is inserted into the YAML.
- **Semantic model:** edit `semantic_model/workforce_planning.yaml` (`{{DATABASE}}`-style
  placeholders are filled in at deploy time), then re-run `python3 scripts/03_deploy_semantic_view.py`.
- **Agent instructions/tools:** edit `scripts/04_create_agent.py` and re-run it.
- **Scale/realism:** constants at the top of `scripts/02_generate_data.py`.

## Teardown

```bash
python3 scripts/teardown.py
```

## Notes

- Sample figures shown in `docs/overview.html` come from the original demo build and may not
  match the regenerated location/market tables exactly.
- SAP open-ended validity dates are stored as `9999-12-31` in `ENDDA`.
