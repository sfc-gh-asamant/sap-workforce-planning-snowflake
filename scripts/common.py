"""Shared config + Snowflake connection for all setup scripts."""
import os
import re
from pathlib import Path

import snowflake.connector

ROOT = Path(__file__).resolve().parent.parent
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*$")


def _load_env_file():
    env_file = ROOT / "config.env"
    if not env_file.exists():
        return
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        os.environ.setdefault(key.strip(), val.strip())


_load_env_file()


def _ident(name, default):
    val = os.getenv(name, default)
    if not _IDENT.match(val):
        raise ValueError(f"{name}={val!r} is not a valid unquoted Snowflake identifier")
    return val.upper()


CONN_NAME = os.getenv("SNOWFLAKE_CONNECTION_NAME", "default")
ROLE = _ident("WP_ROLE", "ACCOUNTADMIN")
WAREHOUSE = _ident("WP_WAREHOUSE", "WORKFORCE_PLANNING_WH")
DATABASE = _ident("WP_DATABASE", "WORKFORCE_PLANNING")
SCHEMA = _ident("WP_SCHEMA", "DEMO")
COMPANY = os.getenv("WP_COMPANY_NAME", "Acme MedTech")
SEMANTIC_VIEW = "WORKFORCE_PLANNING_SV"
AGENT = "WORKFORCE_PLANNING_AGENT"

# SPCS app
IMAGE_REPO = "APP_IMAGES"
IMAGE_NAME = "workforce-planning-app"
IMAGE_TAG = os.getenv("WP_IMAGE_TAG", "latest")
COMPUTE_POOL = _ident("WP_COMPUTE_POOL", "WORKFORCE_PLANNING_POOL")
SERVICE = "WORKFORCE_PLANNING_APP"


def _active_session():
    """The Snowpark session when running inside a Snowflake Workspace/Notebook, else None."""
    try:
        from snowflake.snowpark.context import get_active_session
        return get_active_session()
    except Exception:  # noqa: BLE001 - not in Snowflake, or snowpark not installed
        return None


def connect(use_context=True):
    session = _active_session()
    if session is not None:
        conn = session.connection
        conn.close = lambda: None  # never close the workspace's own session
    else:
        conn = snowflake.connector.connect(connection_name=CONN_NAME)
    cur = conn.cursor()
    cur.execute(f"USE ROLE {ROLE}")
    if use_context:
        cur.execute(f"USE WAREHOUSE {WAREHOUSE}")
        cur.execute(f"USE SCHEMA {DATABASE}.{SCHEMA}")
    cur.close()
    return conn


def load_frames(conn, tables):
    """Replace each table with the given DataFrame (list of (name, df))."""
    from snowflake.connector.pandas_tools import write_pandas

    cur = conn.cursor()
    for name, df in tables:
        if df.empty:
            print(f"   SKIP {name} (empty)")
            continue
        cur.execute(f"DROP TABLE IF EXISTS {name}")
        _, _, nrows, _ = write_pandas(conn, df, name, auto_create_table=True,
                                      quote_identifiers=False, use_logical_type=True)
        print(f"   OK  {name:25s} {nrows:>10,} rows")
    cur.close()


def rest_post(conn, path, body, stream=False):
    """POST to a Snowflake REST API (e.g. /api/v2/cortex/analyst/message) with the session token."""
    import requests

    # underscores in account names break TLS hostname checks; Snowflake accepts hyphens
    host = conn.host.replace("_", "-").lower()
    return requests.post(
        f"https://{host}{path}",
        json=body,
        headers={"Authorization": f'Snowflake Token="{conn.rest.token}"',
                 "Content-Type": "application/json", "Accept": "application/json"},
        stream=stream, timeout=180,
    )


def render(text):
    """Fill {{DATABASE}} / {{SCHEMA}} / {{COMPANY}} style placeholders."""
    for key, val in {
        "DATABASE": DATABASE, "SCHEMA": SCHEMA, "WAREHOUSE": WAREHOUSE,
        "COMPANY": COMPANY, "SEMANTIC_VIEW": SEMANTIC_VIEW, "AGENT": AGENT,
    }.items():
        text = text.replace("{{" + key + "}}", val)
    return text
