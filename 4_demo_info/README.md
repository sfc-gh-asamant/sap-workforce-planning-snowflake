# Demo guide

## The story

An HR / workforce planning team runs on SAP HCM. They want answers like *"what if we moved
engineering out of the Bay Area?"* without waiting on analysts. The demo shows Snowflake
turning raw SAP-style tables into a governed semantic layer, then an AI agent that answers
strategic questions in plain English.

Open `overview.html` in a browser for the full walkthrough: concepts, the data model, and the
questions it answers.

## Three questions that land well

1. **Relocation:** *"What would happen if we moved our Fremont engineering workforce to Dallas?"*
   Combines internal comp data with market benchmarks and cost of living.
2. **Cost drivers:** *"What are the key drivers of workforce cost?"*
3. **New site:** *"If we opened a new site in Denver, how would it compare to current locations?"*

More to try:
- Which critical open roles are at risk of going unfilled, and what budget can be reallocated?
- Which job families and locations face the worst talent shortages?
- What are the top flight-risk factors for high-risk employees?
- How many open requisitions are there by role criticality?

## Where to show it

| Surface | Object |
|---|---|
| Snowflake Intelligence / Agents | `SAP_WORKFORCE_PLANNING.DEMO.WORKFORCE_PLANNING_AGENT` |
| Cortex Analyst playground | semantic view `SAP_WORKFORCE_PLANNING.DEMO.WORKFORCE_PLANNING_SV` |
| Local app (optional) | `3_optional_app/` |

## Files here

| File | What |
|---|---|
| `overview.html` | Presentation-style walkthrough (5 tabs) |
| `data_dictionary.html` | Table-by-table reference with SAP field meanings |
| `data_reference.txt` | Plain-text column reference |

## Caveats

- All data is synthetic. "Acme MedTech" is fictional.
- `LOCATION_COST_INDEX` and `MARKET_BENCHMARKS` are synthetic stand-ins for Marketplace data.
- Some sample figures in `overview.html` come from an earlier build and may differ slightly.
