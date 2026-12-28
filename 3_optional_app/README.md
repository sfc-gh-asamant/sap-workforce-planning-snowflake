# Optional app: Workforce Planning Explorer

A local Next.js app with a KPI dashboard and an AI chat panel. The chat sends questions to
Cortex Analyst over the semantic view and charts the results.

Run `2_setup_scripts/setup.sql` first.

```bash
cd 3_optional_app
cp .env.example .env.local   # account, user, PAT
npm install
npm run dev                  # http://localhost:3000
```

**PAT:** Snowsight → your profile → Settings → Authentication → Generate new token. The token's
role needs USAGE on `WORKFORCE_PLANNING_WH` and on `SAP_WORKFORCE_PLANNING.DEMO`, SELECT on its
tables, and access to the semantic view `WORKFORCE_PLANNING_SV`.

Stack: Next.js 15, TypeScript, Tailwind v4, Recharts, snowflake-sdk.
