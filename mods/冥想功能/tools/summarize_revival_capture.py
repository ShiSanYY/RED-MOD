"""Summarize recorded JSONL; never label a node as an animation by inference."""
import argparse
import json
from pathlib import Path


def summarize(path):
    lines=path.read_text(encoding='utf-8').splitlines()
    rows=[];partial=0
    for index,line in enumerate(lines):
        try:rows.append(json.loads(line))
        except json.JSONDecodeError:
            if index!=len(lines)-1:raise
            partial+=1
    header=next(r for r in rows if r.get('kind')=='header')
    samples=[r for r in rows if 't' in r]
    valid=[r for r in samples if not r.get('error') and r.get('stable')]
    runs=[];last=None;last_index=-2;charts={}
    for index,row in enumerate(samples):
        if row.get('error') or not row.get('stable'):continue
        key=(row['actor'],tuple((c['chart'],c['node_pointer']) for c in row['channels']))
        for channel in row['channels']:
            charts.setdefault(str(channel['channel']),{})[channel['chart']]=True
        if key!=last or index!=last_index+1:
            runs.append({'from_t':row['t'],'to_t':row['t'],'samples':1,'actor':row['actor'],
                'channels':[{'channel':c['channel'],'chart':c['chart'],
                    'node_pointer':c['node_pointer'],'node_first_32_bytes':c['node_bytes'][:64]} for c in row['channels']]})
        else:
            runs[-1]['to_t']=row['t'];runs[-1]['samples']+=1
        last=key;last_index=index
    errors={}
    for r in samples:
        if r.get('error'):errors[r['error']]=errors.get(r['error'],0)+1
    return {'source':str(path),'scope':'Chart/node runs; visual revival stage labels require user confirmation',
        'started_utc':header['utc'],'samples':len(samples),'valid_stable':len(valid),
        'unstable':sum(not r.get('stable',False) for r in samples if not r.get('error')),
        'errors':errors,'incomplete_last_lines':partial,'last_sample_t':samples[-1]['t'] if samples else None,
        'charts':{k:list(v) for k,v in charts.items()},'runs':runs}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('capture',type=Path)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    report=summarize(args.capture)
    args.output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='runs'},indent=2))
    print('chart/node runs:',len(report['runs']))
