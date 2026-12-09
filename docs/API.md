# API

The ledger is served as static, read-only JSON and CSV straight from this repository. There is no server to run.

## Endpoints

Once GitHub Pages is enabled on this repository (Settings → Pages → Source: *Deploy from a branch* → `main`, folder `/ (root)`), every file is available at a stable URL:

```
https://andiroach6-tech.github.io/ai-economy-ledger/data/nodes.json
https://andiroach6-tech.github.io/ai-economy-ledger/data/edges.json
https://andiroach6-tech.github.io/ai-economy-ledger/data/macro.json
https://andiroach6-tech.github.io/ai-economy-ledger/data/log.json
https://andiroach6-tech.github.io/ai-economy-ledger/exports/edges.csv
https://andiroach6-tech.github.io/ai-economy-ledger/exports/sources.csv
https://andiroach6-tech.github.io/ai-economy-ledger/schema/edges.schema.json
```

The same files are also readable at `https://raw.githubusercontent.com/andiroach6-tech/ai-economy-ledger/main/data/edges.json` without Pages, but raw URLs are rate-limited and not meant for production use.

## Versioning

Every weekly run is one commit. A consumer who needs a fixed snapshot can pin a commit hash in the URL (`.../ai-economy-ledger/<commit>/data/edges.json` on raw.githubusercontent.com) or use a release tag; releases will be tagged `YYYY-MM-DD` after each weekly run.

## Filtering

The static endpoints return whole datasets. Filtering happens client-side:

```js
const edges = await (await fetch("https://<user>.github.io/ai-economy-ledger/data/edges.json")).json();
const anthropicClaims = edges.filter(e => e.demand_anchor === "anthropic");
```

A query API (server-side filters, joins across datasets) is planned on Supabase if demand warrants it; the schema in `schema/` is written so that each dataset maps to one table.

## Caching

Files change at most weekly (Friday mornings, Chicago). Consumers should cache for 24 hours and check `data/log.json` for the latest run.
