"""Summarize finite probe records without assuming descriptor field semantics."""
import collections,json,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/campfire-update'
pid=int(sys.argv[1]);sources=list(OUT.glob(f'native-probe-v2-{pid}-*.jsonl'))
if len(sources)!=1:raise ValueError('Expected one log')
rows=[]
for line in sources[0].read_text().splitlines():
    try:rows.append(json.loads(line))
    except json.JSONDecodeError:continue
samples=[r for r in rows if 'sample' in r]
clients={bytes.fromhex(r['actor_bytes'])[0x60:0x64].hex():r['sample'] for r in samples if r.get('kind',0)==0}
instant=[]
for row in samples:
    if row.get('kind')!=1:continue
    data=bytes.fromhex(row['descriptor']);actor=bytes.fromhex(row['actor_bytes'])
    instant.append({'sample':row['sample'],'actor':row['actor'],'entity_id_bytes':actor[0x60:0x64].hex(),
        'matching_client_sample':clients.get(actor[0x60:0x64].hex()),
        'field_d8_pointer':hex(struct.unpack_from('<Q',data,0xd8)[0]),
        'field_278_pointer':hex(struct.unpack_from('<Q',data,0x278)[0]),
        'field_4e4_u32':hex(struct.unpack_from('<I',data,0x4e4)[0]),
        'stack':row['stack']})
report={'pid':pid,'source':sources[0].name,'events':[r for r in rows if 'event' in r],
        'counts':dict(collections.Counter(str(r.get('kind',0)) for r in samples)),
        'instant':instant,'limits':['Descriptor+8 is not proven to be a gimmick-table ordinal; do not map it as one.',
        'CaptureStackBackTrace crosses a dynamic hook trampoline and has not produced a verified native caller stack.',
        'All captured parameters belong to game-created objects, not validated new Mod objects.']}
(OUT/f'probe-v2-summary-{pid}.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps({'pid':pid,'counts':report['counts'],'matched_entities':sum(r['matching_client_sample'] is not None for r in instant)}))
