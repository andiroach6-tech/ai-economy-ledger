#!/usr/bin/env python3
"""Pull each ledger company's recent filings and reported figures from SEC EDGAR.

Reads   data/edgar/companies.json   (ledger id -> SEC CIK; edit it to add a company)
        data/nodes.json, data/log.json
Writes  data/edgar/filings.json     recent filings, newest first
        data/edgar/facts.json       figures as each company tagged them (XBRL), never adjusted
        data/edgar/crosscheck.json  ledger figure vs. EDGAR figure where the two are the same measure
        data/edgar/investment_gains.json  gains on equity investments booked in income, beside pre-tax income, by period

EDGAR is free and needs no key. The SEC asks that requests say who is asking: set the
EDGAR_USER_AGENT environment variable to a name and an email address. Nothing here changes
nodes.json or any other ledger file. Usage: python scripts/edgar.py
"""
import json, os, sys, time, datetime, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f'{ROOT}/data/edgar'
UA = os.environ.get('EDGAR_USER_AGENT') or 'AI Economy Ledger (https://github.com/andiroach6-tech/ai-economy-ledger)'
WINDOW_DAYS = 120
KEEP_PERIODS = 8
FORMS = {'8-K', '8-K/A', '10-Q', '10-Q/A', '10-K', '10-K/A', 'NT 10-Q', 'NT 10-K', 'S-1', 'S-1/A', 'S-3ASR',
         '424B4', '424B5', '6-K', '20-F', '40-F', '10-12B', 'DEF 14A'}
ITEMS = {'1.01': 'Material agreement', '1.02': 'Agreement terminated', '2.01': 'Acquisition or disposal completed',
         '2.02': 'Results', '2.03': 'New debt or obligation', '2.04': 'Obligation accelerated',
         '2.05': 'Exit or restructuring costs', '2.06': 'Impairment', '3.02': 'Unregistered equity sale',
         '4.01': 'Auditor change', '4.02': 'Earlier statements not to be relied on', '5.02': 'Officers or directors',
         '5.07': 'Shareholder vote', '7.01': 'Regulation FD disclosure', '8.01': 'Other events', '9.01': 'Exhibits'}
# ledger field -> the tags a company may have used for it, first match wins
CONCEPTS = {
    'revenue': ['RevenueFromContractWithCustomerExcludingAssessedTax', 'Revenues', 'RevenuesNetOfInterestExpense'],
    'operating_income': ['OperatingIncomeLoss'],
    'net_income': ['NetIncomeLoss', 'ProfitLoss'],
    'cash_from_operations': ['NetCashProvidedByUsedInOperatingActivities'],
    'capex': ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets'],
    'cash_from_investing_total': ['NetCashProvidedByUsedInInvestingActivities'],
    'cash_from_financing_total': ['NetCashProvidedByUsedInFinancingActivities'],
    'debt_issued': ['ProceedsFromIssuanceOfLongTermDebt', 'ProceedsFromIssuanceOfDebt'],
    'debt_repaid': ['RepaymentsOfLongTermDebt', 'RepaymentsOfDebt'],
    'buybacks': ['PaymentsForRepurchaseOfCommonStock'],
    'dividends': ['PaymentsOfDividends', 'PaymentsOfDividendsCommonStock'],
    'cash': ['CashAndCashEquivalentsAtCarryingValue'],
    'long_term_debt': ['LongTermDebtNoncurrent', 'LongTermDebt'],
    'remaining_performance_obligation': ['RevenueRemainingPerformanceObligation'],
    'purchase_obligation': ['PurchaseObligation', 'UnrecordedUnconditionalPurchaseObligationBalanceSheetAmount'],
    'finance_lease_additions': ['RightOfUseAssetObtainedInExchangeForFinanceLeaseLiability'],
    'guarantee_maximum': ['GuaranteeObligationsMaximumExposure'],
}
# only these ledger fields mean the same thing as the tag, so only these are cross-checked
CHECK = ['revenue', 'operating_income', 'net_income', 'cash_from_operations', 'capex',
         'cash_from_investing_total', 'cash_from_financing_total', 'dividends']

def get(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Encoding': 'identity'})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            if e.code == 403: raise RuntimeError('refused by the SEC (403)')   # a refusal is about who is asking; retrying does not help
            if attempt == 2: raise
            time.sleep(2 + 3 * attempt)
        except Exception:
            if attempt == 2: raise
            time.sleep(2 + 3 * attempt)
        finally:
            time.sleep(0.15)   # the SEC's limit is 10 requests a second; stay well under it

def days(a, b):
    return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days

def filings_for(co, sub, cutoff, last_update):
    r = sub['filings']['recent']; out = []
    for i, form in enumerate(r['form']):
        filed = r['filingDate'][i]
        if form not in FORMS or filed < cutoff: continue
        acc = r['accessionNumber'][i]; doc = r['primaryDocument'][i]
        folder = f"https://www.sec.gov/Archives/edgar/data/{co['cik']}/{acc.replace('-', '')}/"
        items = [x for x in (r['items'][i] or '').split(',') if x]
        out.append({'id': co['id'], 'company': co['company'], 'form': form, 'filed': filed,
                    'period': r['reportDate'][i] or None, 'items': items,
                    'what': ', '.join(ITEMS.get(x, 'Item ' + x) for x in items if x != '9.01') or (r['primaryDocDescription'][i] or form),
                    'results': '2.02' in items, 'accession': acc,
                    'url': folder + doc if doc else folder, 'folder': folder,
                    'since_ledger_update': bool(last_update and filed > last_update)})
    return out

def facts_for(co, cf):
    """Latest periods of each tagged figure, exactly as filed. Cash-flow tags in a 10-Q are
    year-to-date, so each fact keeps its start and end dates; nothing is subtracted or annualized."""
    out = {}
    if not cf: return out
    for field, tags in CONCEPTS.items():
        for ns in ('us-gaap', 'ifrs-full'):
            pool = cf.get('facts', {}).get(ns, {})
            tag = next((t for t in tags if t in pool), None)
            if not tag: continue
            units = pool[tag].get('units', {})
            unit = 'USD' if 'USD' in units else next(iter(units), None)
            if not unit: continue
            best = {}
            for f in units[unit]:
                key = (f.get('start'), f['end'])
                if key not in best or f['filed'] > best[key]['filed']: best[key] = f   # latest filing of that period wins
            rows = sorted(best.values(), key=lambda f: (f['end'], f.get('start') or ''), reverse=True)
            ends = []
            for f in rows:
                if f['end'] not in ends: ends.append(f['end'])
            keep = set(ends[:KEEP_PERIODS])
            out[field] = {'tag': f'{ns}:{tag}', 'label': pool[tag].get('label'), 'unit': unit,
                          'facts': [{'value': f['val'], 'start': f.get('start'), 'end': f['end'], 'form': f['form'],
                                     'filed': f['filed'], 'accession': f['accn']} for f in rows if f['end'] in keep]}
            break
    return out

def crosscheck(co, node, facts):
    rows = []
    pe = node.get('period_end')
    for field in CHECK:
        lv = node.get(field)
        if lv is None or not pe: continue
        row = {'id': co['id'], 'company': co['company'], 'field': field, 'period_end': pe,
               'quarter': node.get('fiscal_quarter_label'), 'ledger_usd_m': lv, 'edgar_usd_m': None,
               'tag': None, 'form': None, 'filed': None, 'accession': None}
        c = facts.get(field)
        if (node.get('native_currency') or 'USD') != 'USD' or (c and c['unit'] != 'USD'):
            row.update(status='not_comparable', note='Reported in another currency; the ledger holds a converted figure.')
        elif not c:
            row.update(status='no_tag', note='The company has not tagged this figure under a standard name.')
        else:
            row['tag'] = c['tag']
            at = [f for f in c['facts'] if f['end'] == pe]
            q = [f for f in at if f['start'] and 80 <= days(f['start'], f['end']) <= 100]
            if q:
                f = q[0]; ev = f['value'] / 1e6
                # ledger rows hold payments (capex, dividends) as positive numbers, as the tags do
                ok = abs(abs(ev) - abs(lv)) <= max(1.0, 0.001 * abs(lv)) and (ev * lv >= 0 or field in ('capex', 'dividends'))
                row.update(edgar_usd_m=round(ev, 3), form=f['form'], filed=f['filed'], accession=f['accession'],
                           status='match' if ok else 'differs',
                           note=None if ok else 'Check the definition before treating this as an error: the release and the tagged statement can differ.')
            elif at:
                f = max(at, key=lambda f: days(f['start'], f['end']) if f['start'] else 0)
                row.update(form=f['form'], filed=f['filed'], accession=f['accession'], status='no_single_quarter',
                           note=f"EDGAR has this period only as a longer span ({f['start']} to {f['end']}: {f['value']/1e6:,.0f}); the quarter is not tagged on its own and is not derived here.")
            else:
                last = c['facts'][0]['end'] if c['facts'] else None
                row.update(status='not_filed_yet', note=f"No tagged figure for the period ending {pe} yet (latest tagged period ends {last}). Figures from an earnings release appear here once the 10-Q or 10-K is filed.")
        rows.append(row)
    return rows

# ---- Paper gains: gains on equity investments that a company booked in income, against its pre-tax income ----
PRETAX = ['IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest',
          'IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments']
GAIN_ORDER = [('EquitySecuritiesFvNiGainLoss', 'gains and losses on equity securities'),
              ('GainLossOnInvestments', 'gains and losses on investments'),
              ('EquitySecuritiesFvNiUnrealizedGainLoss', 'unrealized gains and losses on equity securities')]
MARKUPS = 'EquitySecuritiesWithoutReadilyDeterminableFairValueUpwardPriceAdjustmentAnnualAmount'
ALSO = {'unrealized_usd_m': 'EquitySecuritiesFvNiUnrealizedGainLoss',
        'markdowns_private_usd_m': 'EquitySecuritiesWithoutReadilyDeterminableFairValueDownwardPriceAdjustmentAnnualAmount',
        'impairments_private_usd_m': 'EquitySecuritiesWithoutReadilyDeterminableFairValueImpairmentLossAnnualAmount',
        'equity_method_usd_m': 'IncomeLossFromEquityMethodInvestments'}
STOCKS = {'private_stakes_carrying_usd_m': 'EquitySecuritiesWithoutReadilyDeterminableFairValueAmount',
          'private_stakes_cumulative_markups_usd_m': 'EquitySecuritiesWithoutReadilyDeterminableFairValueUpwardPriceAdjustmentCumulativeAmount',
          'listed_stakes_fair_value_usd_m': 'EquitySecuritiesFvNi'}
GAINS_SINCE_DAYS = 800

def span(start, end):
    d = days(start, end)
    return 'quarter' if 80 <= d <= 100 else 'year' if 350 <= d <= 380 else 'year_to_date'

def gains_for(co, cf, override, cutoff):
    """One row per period the company tagged: the gain figure, pre-tax income for the same period from
    the same kind of filing, and the share. Both figures are as tagged; the share is their quotient and
    is left blank when pre-tax income is zero or negative. Fourth quarters are not tagged alone and are
    not derived, so a fiscal year appears as a year."""
    pool = (cf or {}).get('facts', {}).get('us-gaap', {})
    def series(tag):   # {(start, end): fact} for durations, {end: fact} for balances; latest filing wins
        out = {}
        for f in pool.get(tag, {}).get('units', {}).get('USD', []):
            k = (f['start'], f['end']) if f.get('start') else f['end']
            if k not in out or f['filed'] > out[k]['filed']: out[k] = f
        return out
    pre = {}
    for tag in PRETAX:
        for k, f in series(tag).items():
            if isinstance(k, tuple) and (k not in pre or f['filed'] > pre[k][1]['filed']): pre[k] = (tag, f)
    order = list(GAIN_ORDER)
    if override: order = [(override['use'], override.get('basis') or 'as configured')] + [o for o in order if o[0] != override['use']]
    gains = [(tag, basis, series(tag)) for tag, basis in order]
    markups = series(MARKUPS); also = {k: series(v) for k, v in ALSO.items()}; stocks = {k: series(v) for k, v in STOCKS.items()}
    rows = []
    for (start, end), (ptag, pf) in pre.items():
        if end < cutoff: continue
        pick = next(((tag, basis, s[(start, end)]) for tag, basis, s in gains if (start, end) in s), None)
        mk = markups.get((start, end))
        if not pick and not mk: continue          # the company tagged no investment gain for this period
        pretax = pf['val']
        row = {'id': co['id'], 'company': co['company'], 'start': start, 'end': end, 'span': span(start, end),
               'fiscal_period': (pf.get('fp') or '') + (' FY' + str(pf['fy']) if pf.get('fy') else ''),
               'pretax_usd_m': round(pretax / 1e6, 3), 'pretax_tag': 'us-gaap:' + ptag,
               'gains_usd_m': None, 'gains_tag': None, 'gains_basis': None, 'share_pct': None,
               'markups_private_usd_m': round(mk['val'] / 1e6, 3) if mk else None,
               'form': pf['form'], 'filed': pf['filed'], 'accession': pf['accn'],
               'url': f"https://www.sec.gov/Archives/edgar/data/{co['cik']}/{pf['accn'].replace('-', '')}/"}
        if pick:
            tag, basis, gf = pick
            row.update(gains_usd_m=round(gf['val'] / 1e6, 3), gains_tag='us-gaap:' + tag, gains_basis=basis)
            if pretax > 0: row['share_pct'] = round(100 * gf['val'] / pretax, 1)
        for k, s in also.items():
            if (start, end) in s: row[k] = round(s[(start, end)]['val'] / 1e6, 3)
        for k, s in stocks.items():
            if end in s: row[k] = round(s[end]['val'] / 1e6, 3)
        if override and pick and pick[0] == override['use']: row['note'] = override.get('why')
        rows.append(row)
    rows.sort(key=lambda r: (r['end'], r['start']), reverse=True)
    quarters = sorted(((k, v) for k, v in pre.items() if span(*k) == 'quarter'), key=lambda kv: kv[0][1], reverse=True)
    latest = None
    if quarters:
        (start, end), (ptag, pf) = quarters[0]
        latest = {'start': start, 'end': end, 'pretax_usd_m': round(pf['val'] / 1e6, 3), 'tag': 'us-gaap:' + ptag,
                  'form': pf['form'], 'filed': pf['filed'], 'accession': pf['accn']}
    return rows, latest

def write(name, payload):
    """Rewrite a file only when its content changed, so a quiet day makes no commit."""
    path = f'{OUT}/{name}'
    try:
        old = json.load(open(path)); old.pop('generated_at', None)
        new = dict(payload); new.pop('generated_at', None)
        if old == new: return False
    except Exception:
        pass
    with open(path, 'w') as f:
        json.dump(payload, f, indent=1, ensure_ascii=False); f.write('\n')
    return True

def main():
    companies = json.load(open(f'{OUT}/companies.json'))
    nodes = {r['id']: r for r in json.load(open(f'{ROOT}/data/nodes.json'))}
    log = json.load(open(f'{ROOT}/data/log.json'))
    last_update = max((r['date'] for r in log), default=None)
    now = datetime.datetime.now(datetime.timezone.utc)
    cutoff = (now.date() - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    filings, facts, checks, errors, gains, pretax_latest = [], {}, [], [], [], {}
    try: overrides = json.load(open(f'{OUT}/gain_tags.json'))
    except Exception: overrides = {}
    gains_cutoff = (now.date() - datetime.timedelta(days=GAINS_SINCE_DAYS)).isoformat()
    for co in companies:
        cik10 = f"{int(co['cik']):010d}"
        try:
            sub = get(f'https://data.sec.gov/submissions/CIK{cik10}.json')
            if not sub: raise RuntimeError('no submissions feed')
            filings += filings_for(co, sub, cutoff, last_update)
            cf = get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik10}.json')
            f = facts_for(co, cf)
            facts[co['id']] = {'company': co['company'], 'cik': co['cik'], 'sec_name': sub.get('name'), 'figures': f}
            if co['id'] in nodes: checks += crosscheck(co, nodes[co['id']], f)
            g_rows, g_latest = gains_for(co, cf, overrides.get(co['id']), gains_cutoff)
            gains += g_rows
            if g_latest: pretax_latest[co['id']] = g_latest
            print(f"{co['id']}: ok ({len(f)} figures)")
        except Exception as e:
            errors.append({'id': co['id'], 'error': str(e)[:200]}); print(f"{co['id']}: FAILED {e}", file=sys.stderr)
            if len(errors) == 3 and not facts and all('403' in x['error'] for x in errors):
                print('The SEC is refusing these requests. It asks every caller to name a contact: set the repository variable '
                      'EDGAR_USER_AGENT to a name and an email address (Settings > Secrets and variables > Actions > Variables), '
                      'for example "The Complex Rebel you@example.com", then run this again. Nothing was written.', file=sys.stderr)
                sys.exit(1)
    if len(errors) == len(companies):
        print('EDGAR could not be reached for any company; nothing written.', file=sys.stderr); sys.exit(1)
    filings.sort(key=lambda r: (r['filed'], r['company']), reverse=True)
    stamp = now.strftime('%Y-%m-%dT%H:%M:%SZ')
    note = 'Pulled from SEC EDGAR (data.sec.gov). Figures are as each company tagged them; nothing is adjusted, summed or derived.'
    changed = [
        write('filings.json', {'generated_at': stamp, 'source': note, 'window_days': WINDOW_DAYS, 'ledger_last_update': last_update, 'errors': errors, 'filings': filings}),
        write('facts.json', {'generated_at': stamp, 'source': note, 'companies': facts}),
        write('crosscheck.json', {'generated_at': stamp, 'source': note, 'ledger_last_update': last_update, 'rows': checks}),
        write('investment_gains.json', {'generated_at': stamp, 'source': note + ' share_pct is gains_usd_m divided by pretax_usd_m for the same period, blank when pre-tax income is not positive.', 'latest_quarter_pretax': pretax_latest, 'rows': gains}),
    ]
    print(f"{len(filings)} filings, {len(checks)} cross-checks, {len(gains)} investment-gain rows, {len(errors)} companies failed; files changed: {sum(changed)}")

if __name__ == '__main__':
    main()
