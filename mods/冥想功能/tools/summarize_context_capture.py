"""Describe candidate-field variation without assigning animation semantics."""
import argparse
import json
from pathlib import Path


def summarize(path):
    rows=[json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
    samples=[r for r in rows if 't' in r]
    report={'source':str(path),'samples':len(samples),'stable_samples':sum(bool(r.get('stable')) for r in samples),
            'scope':'Observed variation only; movement requires user confirmation','channels':[]}
    for index in (0,1):
        records=[(r['t'],c) for r in samples if r.get('stable') and not r.get('error') for c in r['channels'] if c['channel']==index]
        buffers=[bytes.fromhex(c['context_bytes']) for _,c in records]
        runs=[]
        for t,c in records:
            key=(c['chart'],c['context_pointer'],c['state_lookup_key_candidate'])
            if not runs or key!=runs[-1]['key']:runs.append({'key':key,'start':t,'end':t,'samples':1})
            else:runs[-1]['end']=t;runs[-1]['samples']+=1
        report['channels'].append({'channel':index,'runs':runs,
            'distinct_context_snapshots':len(set(buffers)),
            'varying_byte_offsets':[hex(i) for i in range(256) if len({b[i] for b in buffers})>1]})
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('capture',type=Path)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    report=summarize(args.capture)
    args.output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
