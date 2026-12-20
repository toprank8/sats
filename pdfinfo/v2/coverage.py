"""Build expected draw inventory from a reconciled official calendar CSV.
Input columns: circuit,year,tournament_id. Optional per-draw applicability: MDS,QS,MDD,QD (yes/no/unknown). No network requests; filenames are candidates, not verified endpoints.
"""
import csv
import json
import sys

DRAW_TYPES = ('MDS', 'QS', 'MDD', 'QD')

def inventory(rows):
    seen = set()
    for row in rows:
        circuit = row['circuit'].strip().upper()
        year = int(row['year'])
        tid = row['tournament_id'].strip()
        if not tid.isdigit() or circuit not in ('ATP','CHALLENGER','WTA','WTA125'):
            raise ValueError(f'Unsupported calendar entry: {row}')
        for draw in DRAW_TYPES:
            key = (circuit, year, tid, draw)
            if key in seen:
                raise ValueError(f'Duplicate calendar entry: {key}')
            seen.add(key)
            applicability = (row.get(draw) or 'unknown').strip().lower()
            if applicability not in ('yes','no','unknown'):
                raise ValueError(f'Invalid applicability: {key}')
            base = f'https://wtafiles.wtatennis.com/pdf/draws/{year}/{tid}/' if circuit.startswith('WTA') else f'https://www.protennislive.com/posting/{year}/{tid}/'
            filename = draw if circuit.startswith('WTA') else draw.lower()
            yield dict(circuit=circuit,year=year,tournament_id=tid,draw=draw,applicability=applicability,candidate_url=base+filename+'.pdf',status='not_applicable_pending_evidence' if applicability=='no' else 'pending',sha256=None,incident_count=None)

if __name__ == '__main__':
    with open(sys.argv[1], encoding='utf-8-sig', newline='') as source:
        for item in inventory(csv.DictReader(source)):
            print(json.dumps(item, ensure_ascii=False))
