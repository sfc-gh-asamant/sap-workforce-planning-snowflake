"""Step 7: run the Next.js app on Snowpark Container Services.

  python scripts/07_deploy_app.py --repo-only   # create image repo, print its URL (used by app/build_and_push.sh)
  python scripts/07_deploy_app.py               # create compute pool + service, print the app URL

Runnable from a Workspace once the image has been pushed (app/build_and_push.sh).
"""
import argparse
import time

from common import (DATABASE, SCHEMA, WAREHOUSE, SEMANTIC_VIEW, IMAGE_REPO, IMAGE_NAME,
                    IMAGE_TAG, COMPUTE_POOL, SERVICE, connect)

parser = argparse.ArgumentParser()
parser.add_argument("--repo-only", action="store_true")
args, _ = parser.parse_known_args()  # tolerate notebook/kernel argv

conn = connect()
cur = conn.cursor()

cur.execute(f"CREATE IMAGE REPOSITORY IF NOT EXISTS {DATABASE}.{SCHEMA}.{IMAGE_REPO}")
cur.execute(f"SHOW IMAGE REPOSITORIES LIKE '{IMAGE_REPO}' IN SCHEMA {DATABASE}.{SCHEMA}")
cols = [c[0] for c in cur.description]
repo_url = dict(zip(cols, cur.fetchone()))["repository_url"]
if args.repo_only:
    print(repo_url)
    raise SystemExit(0)

images = cur.execute(f"SHOW IMAGES IN IMAGE REPOSITORY {DATABASE}.{SCHEMA}.{IMAGE_REPO}").fetchall()
cols = [c[0] for c in cur.description]
if not any(dict(zip(cols, r)).get("image_name") == IMAGE_NAME and
           dict(zip(cols, r)).get("tags") == IMAGE_TAG for r in images):
    print(f"Image {IMAGE_NAME}:{IMAGE_TAG} not in {repo_url} yet.\n"
          "Push it once from a machine with Docker:  bash app/build_and_push.sh\n"
          "then re-run this step.")
    conn.close()
    raise SystemExit(0)

cur.execute(f"""CREATE COMPUTE POOL IF NOT EXISTS {COMPUTE_POOL}
    MIN_NODES = 1 MAX_NODES = 1 INSTANCE_FAMILY = CPU_X64_XS
    AUTO_RESUME = TRUE AUTO_SUSPEND_SECS = 3600""")

image_path = "/" + repo_url.split("/", 1)[1] + f"/{IMAGE_NAME}:{IMAGE_TAG}"
spec = f"""
spec:
  containers:
    - name: app
      image: {image_path}
      env:
        SNOWFLAKE_WAREHOUSE: {WAREHOUSE}
        SNOWFLAKE_DATABASE: {DATABASE}
        SNOWFLAKE_SCHEMA: {SCHEMA}
        SNOWFLAKE_SEMANTIC_VIEW: {DATABASE}.{SCHEMA}.{SEMANTIC_VIEW}
      readinessProbe:
        port: 8080
        path: /
      resources:
        requests: {{cpu: 0.5, memory: 1G}}
        limits: {{cpu: 1, memory: 2G}}
  endpoints:
    - name: web
      port: 8080
      public: true
"""

exists = cur.execute(f"SHOW SERVICES LIKE '{SERVICE}' IN SCHEMA {DATABASE}.{SCHEMA}").fetchall()
if exists:
    print(f"Updating service {SERVICE} ...")
    cur.execute(f"ALTER SERVICE {DATABASE}.{SCHEMA}.{SERVICE} FROM SPECIFICATION $${spec}$$")
else:
    print(f"Creating service {SERVICE} on {COMPUTE_POOL} ...")
    cur.execute(f"""CREATE SERVICE {DATABASE}.{SCHEMA}.{SERVICE}
        IN COMPUTE POOL {COMPUTE_POOL}
        QUERY_WAREHOUSE = {WAREHOUSE}
        FROM SPECIFICATION $${spec}$$""")

# Wait for the public endpoint (provisioning takes a few minutes the first time)
url = None
for _ in range(60):
    rows = cur.execute(f"SHOW ENDPOINTS IN SERVICE {DATABASE}.{SCHEMA}.{SERVICE}").fetchall()
    cols = [c[0] for c in cur.description]
    ep = dict(zip(cols, rows[0])) if rows else {}
    url = ep.get("ingress_url", "")
    if url and "progress" not in url.lower():
        break
    time.sleep(10)

status = cur.execute(f"SELECT SYSTEM$GET_SERVICE_STATUS('{DATABASE}.{SCHEMA}.{SERVICE}')").fetchone()[0]
print(f"Service status: {status}")
print(f"App URL: https://{url}" if url else "Endpoint still provisioning; re-run this script in a minute.")
conn.close()
