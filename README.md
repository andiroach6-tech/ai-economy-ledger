# AI Economy Ledger

A weekly, source-cited ledger of the AI economy: the companies, their cash-flow statements, and the dollar relationships between them (equity, compute and cloud commitments, chip orders, loans, leases, guarantees, SPVs, power contracts). It reads the statement of cash flows rather than the earnings headline, and maps where money and risk actually sit, because the companies are so integrated that no single set of financial statements shows what is going on.

Maintained by [The Complex Rebel](https://thecomplexrebel.substack.com) (Andi Roach). Updated weekly, Friday mornings (Chicago). Data licensed CC BY 4.0; code MIT — see `LICENSE-NOTICE.md`.

## What is in it

| File | What it holds | Rows |
| --- | --- | --- |
| `data/nodes.json` | One row per company: zone, lane, latest quarter, cash-flow figures as reported (USD millions), guidance, concentration, highlights, confidence, sources | 62 |
| `data/edges.json` | One row per disclosed dollar relationship between two companies, with the return leg (`what_flows_back`), circularity note, demand double-count fields, confidence, sources | 162 |
| `data/macro.json` | Context facts with primary sources: PJM, FERC, central banks, rating agencies | 31 |
| `data/log.json` | One row per update | 6 |
| `data/obligations.json` | One row per disclosed obligation per company (debt, leases, leases not yet commenced, purchase commitments, guarantees, outside-table estimates, announcements) — **planned, empty until backfilled** | 0 |
| `data/series.json` | Dated observations: reference rates, spreads, deal pricing, supply capacity — **planned** | 0 |
| `data/fabs.json` | One row per semiconductor manufacturing site — **planned** | 0 |

`exports/` holds the same data as CSV, plus `sources.csv` with every cited source as its own row. `schema/` holds a JSON Schema per dataset; `docs/SCHEMA.md` explains the fields and the planned extensions.

## Rules of evidence

The standard is *verifiably right on the record*.

1. **Primary first.** The company's earnings release, 8-K exhibit, 10-Q/10-K/S-1/424B4, shareholder letter or deal announcement. Secondary sources (Reuters, Bloomberg, FT, WSJ, The Information) fill gaps and are tagged `secondary`.
2. **Never guess or back into a number.** Unknown stays `null` with a note. A wrong figure is worse than a missing one.
3. **Record figures as reported**, with the company's own definitions (its free-cash-flow definition, whether finance-lease-financed equipment sits outside capex).
4. **Date everything.** Deals change status; cancelled deals are marked `terminated`, never deleted. Earlier terms are kept in `amount_note`, newest first.
5. **Confidence:** `high` = read from a primary source; `medium` = reputable secondary, or primary not fully read; `low` = single secondary or conflicting reports.
6. **Never sum across companies.** The same dollar of demand appears as a lab's commitment, a vehicle's debt, a chip vendor's backstop and a hyperscaler's sale. That recurrence is what the ledger shows; it is not a total.

## Vocabulary

These are the maintainer's terms of art and are used precisely:

- **Circular financing** — the cross-investment loop among chipmakers, hyperscalers and model labs, where the supplier funds the customer that buys its product.
- **Load transfer / carrier-not-origin** — risk moved off the balance sheet that originated the demand onto a party that carries it (an SPV, a neocloud, a lender).
- **Displacement vs. metabolization** — risk moved vs. risk resolved.
- **Unmetabolized instability** — exposure that has been moved repeatedly and resolved nowhere.
- **"Real Isn't Realized"** — obligations that are real (suppliers are building and borrowing against them) but not realized as liabilities in any filing.

## Live views

`lenses/index.html` is a page that reads the data files in this repository at load and draws two views: a **disclosure matrix** (every buyer–seller flow as a cell, colored by how many sides have filed it) and a **dollar path** (one anchor buyer's demand followed through the layers, with the return leg drawn). With GitHub Pages enabled it is served at <https://andiroach6-tech.github.io/ai-economy-ledger/lenses/> and updates whenever the data files change.

`map/index.html` is the **money-flow map** ("who pays whom"): the ledger's three zones as columns, its lanes stacked inside each, and one line per edge row from the party that pays or supplies capital to the party that receives it, colored by what the money is for (chips, compute, cloud and power; equity, warrants and convertibles; debt, leases, guarantees and JVs), sized by amount, fainter where the flow is not in a filing and dashed where it is unverified or terminated. Hover a line for the headline, amount, status and source; click a company to isolate its flows. Served at <https://andiroach6-tech.github.io/ai-economy-ledger/map/>. Nothing on the map is placed by hand, so it redraws from the data files on every update.

`ownership/index.html` is the **who-owns-whom map**: one panel per owned company, circles sized by valuation, and each owner's circle placed so that the overlap area equals the stake a filing states — solid where held, hatched where conditional (the filing's own if-converted or if-fully-vested figure), and marked ≈ where the stake is computed from two filed share counts (shares held per a 13F, proxy or prospectus ÷ shares outstanding per the issuer's cover page, with both figures on the row). No stake is derived from an investment amount divided by a valuation, so relationships with no stated percentage — Nvidia's and Amazon's shares of OpenAI among them — are listed as not stated rather than estimated. Valuations are the one market figure in the ledger: market capitalizations from a market-data source after the close on the date in the header (secondary), and for private companies the round the company itself announced; they size the circles and are labeled as such. Served at <https://andiroach6-tech.github.io/ai-economy-ledger/ownership/>. Below the panels, a table says **when a change in value reaches each owner's earnings**: whether the owner marks the stake at every quarter-end, only when a funding round prices it, or not at all (equity method); the owner's next quarter-end and report date; what the stake is worth at the value shown; and what a 10% move in a listed company would add to or take from the owner's latest quarterly pre-tax income. The treatment of each stake is recorded in `data/ownership_booking.json` with its basis (the owner's filing, or the accounting rule where the note has not been read). It is a sensitivity, not a forecast: what an owner actually books depends on the price at its own quarter-end and on its earlier carrying value, which is rarely disclosed stake by stake.

`exposure/index.html` reads the same files and shows **exposure cards**: one row per company with seven figures computed from official filings only, and no score — years of operating cash flow already committed (debt + leases not yet commenced + non-cancelable purchase commitments, over annualized operating cash flow), committed ÷ cash on hand, share of obligations off the balance sheet, guarantees at their contractual maximum, largest single counterparty, debt due within two years ÷ cash, and backlog in quarters of revenue. Columns sort; a row opens into its card with the filing sentence and link behind each number. A blank cell is a finding (the company files nothing, or the ledger has not yet read that note), and companies with no filings show what their counterparties have filed against them, within the largest single claim layer only. Served at <https://andiroach6-tech.github.io/ai-economy-ledger/exposure/>. The page's own notes list the method's weak steps: operating cash flow is annualized from the latest reported period, customer prepayments are not stripped out of it, and the near-term debt column fills only where a maturity schedule has been read (Nvidia, as of this writing).

`filings/index.html` shows **what the ledger's companies have filed with the SEC**, pulled from EDGAR once a day: every 8-K, 10-Q, 10-K, registration statement and foreign-filer report from the last 120 days, newest first, with a mark on anything filed since the ledger's last update; and **Ledger vs EDGAR**, which sets the ledger's figures beside the figures each company tagged in its own filing and says where they match, differ, or cannot be compared (cash-flow lines in a 10-Q are tagged year to date, and nothing is subtracted to force a comparison). Served at [`https://andiroach6-tech.github.io/ai-economy-ledger/filings/`](https://andiroach6-tech.github.io/ai-economy-ledger/filings/).

The pull is `scripts/edgar.py`, run daily by the `edgar` workflow (`.github/workflows/edgar.yml`), which commits `data/edgar/filings.json`, `facts.json` and `crosscheck.json` when something changed. The same pull writes `investment_gains.json`: for each period a company tagged, the gains on equity investments it booked in income beside its pre-tax income, which the exposure cards show as **paper gains ÷ pre-tax income** (`data/edgar/gain_tags.json` records the one company whose default tag is replaced, and why). It reads EDGAR's free public feeds (no key), never edits the ledger's own data files, and stores figures as tagged, with the tag name, period and filing beside each. `data/edgar/companies.json` maps each ledger company to its SEC number; add a row there to cover a new company. The SEC asks that requests name a contact: set the repository variable `EDGAR_USER_AGENT` (Settings, Secrets and variables, Actions, Variables) to a name and an email address.

Every live view has a **Download image** button (bottom right). It saves the page as it is drawn at that moment, with whatever filters, selections and open rows are set, as a PNG at the chart's full width. The button is `shared/save-image.js`, which uses a bundled copy of html-to-image (MIT, `shared/html-to-image.js`).

## Using the data

```python
import json
edges = json.load(open("data/edges.json"))
anthropic_claims = [e for e in edges if e.get("demand_anchor") == "anthropic"]
```

Every row carries `sources_json` (a JSON string of `{url, source_type, supports}`) so each figure can be traced. Please cite: *AI Economy Ledger, The Complex Rebel (Andi Roach), version &lt;date&gt;, &lt;repository URL&gt;*. A `CITATION.cff` is included.

## Validation

```
pip install -r requirements.txt
python scripts/validate.py   # schema + cross-reference checks; exits 1 on any problem
python scripts/export.py     # regenerates exports/
```

A GitHub Action runs both on every push.

## Known limitations

- `edges.id` follows a `from-to-type` convention; where one pair has two instruments they share a row, with the earlier terms in `amount_note`. A surrogate key is planned.
- `sources_json` is a JSON string, kept for dashboard compatibility; `exports/sources.csv` carries it parsed.
- `edges.filed_by` (whose filing a flow appears in) is null until each row is read for it; the lenses page falls back to `disclosed_in_filing`.
- `nodes.purchase_commitments_or_offbalance` mixes categories and is superseded by `data/obligations.json` once that is backfilled.
- Private counterparties (SPVs, JVs, project companies) often disclose a facility's existence but not its terms; those cells are `null` on purpose.

## Changelog

See `CHANGELOG.md` (generated from `data/log.json`).
