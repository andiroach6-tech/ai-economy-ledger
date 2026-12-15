# Schema notes

The machine-readable schemas are in `schema/`. This page explains the parts a developer cannot infer from the field names.

## Zones and lanes

| Zone | Lanes | Meaning |
| --- | --- | --- |
| `core` | lab, hyperscaler, chips, neocloud | The circular-financing loop itself |
| `money` | financier, bank | Capital that funds the loop without being in it |
| `physical` | energy, datacenter, build, hardware | The build-out that the loop's commitments pay for |
| `supply` (planned) | foundry, memory, equipment, packaging | The manufacturers the loop's commitments flow upstream to |
| `security` | security | Listed security vendors, tracked to test whether AI-enabled intrusion makes defensive spending non-discretionary (macro track `security`). Outside the loop; never summed with it |

`tier` is `full` for the tracked universe and any company with cash-flow figures; `context` for counterparties added only because a flow names them.

## Edge direction

`from` is the party supplying capital or paying; `to` receives. For a lease the tenant/payer is `from`. `what_flows_back` is the return leg (chips bought, cloud spend, lease payments, equity) — this is where circularity shows.

## Demand double-count fields (on edges)

Fill on any flow that provisions capacity against a buyer's demand; leave null on purely financial flows.

- `demand_anchor` — node id of the end buyer whose demand the commitment finally rests on. Null when no filing or release names one; say so in `conversion_note`; never inferred.
- `claim_layer` — where the supplier sits: `chips`, `memory`, `foundry`, `cloud`, `neocloud`, `datacenter`, `power`.
- `capacity_gw` — gigawatts as the source states them; never converted from dollars.
- `firmness` — how binding the buyer's side is, in the source's own terms.
- `conversion_note` — what a filing shows the buyer has actually taken, dated (warrant tranches vested, revenue against RPO, delay credits, termination rights).

Add only like units within one layer; never derive a single double-count ratio.

`filed_by` records whose filing the flow appears in: `buyer`, `seller`, `both` or `guarantor`. Null until read.

## Obligations (planned; `data/obligations.json`)

One row per disclosed obligation per company per as-of date, ordered from most to least recognized:

| Category | What it is | On balance sheet |
| --- | --- | --- |
| `debt` | Notes, bonds, term loans, revolvers drawn | Yes |
| `finance_lease` | Finance-lease liabilities | Yes |
| `operating_lease` | Operating-lease liabilities for commenced leases | Yes |
| `lease_not_commenced` | Signed leases not yet started | No |
| `purchase_commitment` | Non-cancelable purchase obligations | No |
| `guarantee` | Maximum exposure under guarantees, backstops, residual-value and repurchase obligations | No (contingent) |
| `outside_table` | Amounts the company estimates but excludes from its commitments table (no fixed minimum) | No |
| `announced` | Press-release or secondary figures with no filed counterpart yet | No |

`rests_on` links the obligation to the edge it is secured by or sized to; `recourse` is `full`, `limited`, `none` or `unstated` in the document's own terms. A range (e.g. "$125–150B") is two rows, `_low` and `_high`, never a midpoint. `filing_quote` holds the sentence the figure came from. Within one company, categories may be summed; across companies, nothing is summed.

## Ownership fields (for the who-owns-whom map)

On equity, warrant, convertible and acquisition edges: `stake_pct` (percent of the owned company, as the source states it — never computed from amount ÷ valuation), `stake_basis` (`disclosed` in a filing; `if_converted` per the filing's own if-converted figure; `if_paid_in_full` where a stake is contingent on a commitment being funded; `reported` where only a company release or the press states it), `stake_as_of`, and `stake_quote` (the sentence, verbatim). A holder with both a held and an if-converted figure gets both on the same row only if the filing states both; otherwise two rows are not created — the second figure stays out.

On nodes: `valuation_usd_m`, `valuation_basis` (`market_close`, `ipo_price`, `reported_round`, `tender_offer`), `valuation_as_of`, `valuation_source`. These are the one place the ledger carries a market figure rather than a filed one: for public companies the value is price × shares from a named market-data source on a stated date, refreshed by the weekly run; for private companies it is the latest priced round or IPO as the company or the press reported it. The ownership map sizes circles by this field and labels the basis; the stakes, which are the claim, come from filings.

## Rate-exposure fields (planned)

On nodes: `debt_fixed_usd_m`, `debt_floating_usd_m`, `floating_share_pct`, `wtd_avg_rate_pct`, `interest_expense_usd_m`, `interest_coverage`, `maturities_usd_m` (the filing's own buckets), `undrawn_facilities_usd_m`, `rate_hedges_note`, and `rate_sensitivity_100bp_usd_m` = `debt_floating_usd_m × 0.01` (the one derived figure; computed only when the floating figure is filed).

On loan, bond, project-finance and lease edges: `rate_basis`, `reference_rate`, `spread_bp`, `coupon_pct`, `step_ups`, `maturity_date`, `oid`, `rating_trigger`.

## Risk tags (planned)

`risks` is an array on nodes, edges and obligations, from a closed list, each tag justified by a field on the same row: `rate`, `refinancing`, `counterparty`, `demand`, `power`, `policy`, `disclosure`, `valuation`. Stacking is reported as the list of tags with their supporting fields, never as a score.

## Series and fabs (planned)

`series`: `{id, series, date, value, unit, source_url, note}` — reference rates and spreads (FRED), deal pricing as deals print, supply capacity and prices. `fabs`: one row per manufacturing site per capacity date, capacity kept in the source's unit, never converted.
