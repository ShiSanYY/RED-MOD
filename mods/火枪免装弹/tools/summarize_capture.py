"""Summarize stable upper-body playback runs; uncertain samples break runs."""
import argparse
import json
from pathlib import Path
import struct
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser();p.add_argument('path',type=Path);a=p.parse_args()
    source=a.path.resolve()
    if not source.is_relative_to(ROOT/'research/runtime_observations'):raise ValueError('Expected local capture')
    rows=[json.loads(line) for line in source.read_text(encoding='utf-8').splitlines()]
    runs=[];last=None
    for row in rows:
        if 't' not in row:continue
        if not row.get('association_stable'):
            last=None;continue
        channel=row['playback']['channels'][0]
        nodes=[n for n in channel.get('query_chain',[]) if n.get('embedded_request',{}).get('resource_name',{}).get('hash_matches')]
        if not nodes:last=None;continue
        node=nodes[-1];request=node['embedded_request'];name=request['resource_name']['text']
        chart=row['chart']['channels'][0]
        candidate=struct.unpack_from('<I',bytes.fromhex(chart['context_bytes']),0x54)[0]
        key=(name,request['record_id'],chart['chart'],candidate)
        if key!=last:
            if runs and last is not None:runs[-1]['next_change_t']=row['t']
            runs.append({'name':name,'record_id':request['record_id'],'chart':chart['chart'],
                'context_u32_54_candidate':candidate,'first_t':row['t'],'last_t':row['t'],'samples':1,
                'clip_duration_candidate':node.get('query_fields',{}).get('0xf0')})
        else:
            runs[-1]['last_t']=row['t'];runs[-1]['samples']+=1
        last=key
    reloads=[r for r in runs if '_msk_' in r['name'] and '_reload_' in r['name']]
    report={'source':str(source),'samples':len(rows)-1,'stable':sum(bool(r.get('association_stable')) for r in rows),
        'scope':'Run bounds sampled at ~100ms. Context +0x54 is correlation only; not certified state ID.',
        'runs':runs,'reload_runs':reloads}
    source.with_suffix('.analysis.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'reload_runs':reloads,'stable':report['stable']},indent=2))

if __name__=='__main__':main()
