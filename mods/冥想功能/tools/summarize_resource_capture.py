"""Summarize observed resource associations; not proof of active blend weight."""
import argparse
import json
from pathlib import Path

def summarize(path):
    rows=[json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
    runs=[];valid=0;errors=0
    for row in rows:
        if 't' not in row:continue
        if not row.get('stable') or row.get('error'):errors+=1;continue
        valid+=1
        key=[{'channel':c['channel'],'chart':c['chart'],'index':c['validated_table_index'],
            'paths':sorted({p['path'] for e in c['entries'] for p in e.get('path_index_candidates',[]) if 'path' in p})} for c in row['channels']]
        if runs and runs[-1]['channels']==key:
            runs[-1]['end']=row['t'];runs[-1]['samples']+=1
        else:runs.append({'start':row['t'],'end':row['t'],'samples':1,'channels':key})
    return {'source':str(path),'stable_samples':valid,'rejected_samples':errors,'runs':runs}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('capture',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();report=summarize(args.capture)
    args.output.write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
