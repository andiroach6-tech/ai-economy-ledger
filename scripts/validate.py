#!/usr/bin/env python3
"""Validate every data file against its schema and check cross-references.
Usage: python scripts/validate.py   (exit code 1 on any failure)
"""
import json, sys, os
from jsonschema import Draft202012Validator
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASETS = ['nodes', 'edges', 'macro', 'log', 'obligations', 'series', 'fabs']
errors = []
data = {}
for name in DATASETS:
    schema = json.load(open(f'{ROOT}/schema/{name}.schema.json'))
    rows = json.load(open(f'{ROOT}/data/{name}.json'))
    data[name] = rows
    v = Draft202012Validator(schema)
    for e in sorted(v.iter_errors(rows), key=lambda e: list(e.path)):
        errors.append(f'{name}: {list(e.path)}: {e.message[:200]}')
    ids = [r.get('id') for r in rows]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup: errors.append(f'{name}: duplicate ids {sorted(dup)}')
node_ids = {r['id'] for r in data['nodes']}
for r in data['edges']:
    for side in ('from', 'to'):
        if r.get(side) not in node_ids: errors.append(f"edges {r['id']}: {side}={r.get(side)} is not a node id")
    if r.get('demand_anchor') and r['demand_anchor'] not in node_ids: errors.append(f"edges {r['id']}: demand_anchor not a node id")
for name in ('nodes', 'edges'):
    for r in data[name]:
        s = r.get('sources_json')
        if s:
            try:
                parsed = json.loads(s)
                for src in parsed:
                    if src.get('source_type') not in ('primary', 'secondary'): errors.append(f"{name} {r['id']}: source_type {src.get('source_type')}")
            except Exception as ex: errors.append(f"{name} {r['id']}: sources_json unparsable ({ex})")
edge_ids = {r['id'] for r in data['edges']}
for r in data['obligations']:
    if r['company'] not in node_ids: errors.append(f"obligations {r['id']}: company not a node id")
    if r.get('rests_on') and r['rests_on'] not in edge_ids: errors.append(f"obligations {r['id']}: rests_on not an edge id")
for r in data['fabs']:
    if r['owner'] not in node_ids: errors.append(f"fabs {r['id']}: owner not a node id")
if errors:
    print('\n'.join(errors)); print(f'\n{len(errors)} problem(s)'); sys.exit(1)
print('OK: ' + ', '.join(f'{k} {len(v)}' for k, v in data.items()))
