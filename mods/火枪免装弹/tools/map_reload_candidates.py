"""Map validated animation names to raw index occurrences, not patch locations."""
import hashlib
import json
from pathlib import Path
import re
import struct
from inspect_tables import discover

ROOT=Path(__file__).resolve().parents[1]

def analyze(path):
    data=path.read_bytes()
    tables=discover(data)
    animation_tables=[t for t in tables if t['entries'] and all(e['text'].endswith('.paa') for e in t['entries'])]
    if len(animation_tables)!=1:raise ValueError('Expected one validated animation table')
    table=animation_tables[0]
    state_limit=min(t['offset'] for t in tables)
    result={'path':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(data).hexdigest(),
            'header_count':struct.unpack_from('<I',data)[0],'animation_table_offset':hex(table['offset']),
            'animation_count':table['count'],'state_region_end_candidate':hex(state_limit),'reload_entries':[]}
    for entry in table['entries']:
        if 'reload' not in entry['text']:continue
        idx=entry['index']
        hits=[m.start() for m in re.finditer(re.escape(struct.pack('<H',idx)),data[:state_limit])]
        result['reload_entries'].append({'index':idx,'name':entry['text'],'name_offset':hex(entry['offset']),
            'firearm_candidate':bool(re.search(r'_(msk|shotgun)_',entry['text'])),
            'raw_u16_occurrences':[{'offset':hex(h),'surrounding_bytes':data[max(0,h-16):h+24].hex()} for h in hits],
            'warning':'Numeric matches may be unrelated fields; they are not verified animation references or patch targets.'})
    return result

def main():
    files=list((ROOT/'research/extracted').rglob('sub_pistol_*.paac'))
    if len(files)!=2:raise ValueError('Both body-channel charts required')
    report={'status':'Static evidence only; no patch generated','charts':[analyze(p) for p in sorted(files)]}
    path=ROOT/'research/reload_candidates.json'
    path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    for chart in report['charts']:
        print(chart['path'],'animations',chart['animation_count'],'header count',chart['header_count'])
        for e in chart['reload_entries']:print(e['index'],e['name'],'raw matches',len(e['raw_u16_occurrences']))

if __name__=='__main__':main()
