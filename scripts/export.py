#!/usr/bin/env python3
"""Write exports/<dataset>.csv and exports/sources.csv (sources_json parsed one row per source).
Usage: python scripts/export.py
"""
import json, csv, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASETS = ['nodes', 'edges', 'macro', 'log', 'obligations', 'series', 'fabs']
os.makedirs(f'{ROOT}/exports', exist_ok=True)
sources = []
for name in DATASETS:
    rows = json.load(open(f'{ROOT}/data/{name}.json'))
    cols = []
    for r in rows:
        for k in r:
            if k not in cols: cols.append(k)
    with open(f'{ROOT}/exports/{name}.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v) for k, v in r.items()})
    for r in rows:
        s = r.get('sources_json')
        if s:
            try:
                for src in json.loads(s):
                    sources.append({'dataset': name, 'row_id': r['id'], 'url': src.get('url'), 'source_type': src.get('source_type'), 'supports': src.get('supports')})
            except Exception: pass
with open(f'{ROOT}/exports/sources.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['dataset', 'row_id', 'url', 'source_type', 'supports']); w.writeheader(); w.writerows(sources)
print('exported', ', '.join(DATASETS), f'+ {len(sources)} source rows')
