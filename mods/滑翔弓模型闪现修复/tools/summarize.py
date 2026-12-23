import json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
path=Path(sys.argv[1]) if len(sys.argv)>1 else sorted((root/'research').glob('*.jsonl'))[-1]
previous=None; changes=[]; errors=0; samples=0; last=0; gaps=[]; previous_t=None
with path.open(encoding='utf8') as f:
    for line in f:
        try: row=json.loads(line)
        except json.JSONDecodeError: continue
        if 't' not in row: continue
        samples+=1; last=row['t']
        if previous_t is not None:gaps.append(last-previous_t)
        previous_t=last
        if 'error' in row: errors+=1; continue
        state={'actions':row.get('actions'), 'equipment':row.get('equipment_keys_unverified'),
            'bows':[m for m in row.get('models',[]) if any(s in m['part'].lower() for s in ('bow','quiver','arrow'))]}
        if state!=previous:
            changes.append({'t':last,**state}); previous=state
report={'source':str(path),'samples':samples,'errors':errors,'last_t':last,'max_sample_gap':max(gaps,default=0),'changes':changes}
out=path.with_suffix('.summary.json');out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({k:v for k,v in report.items() if k!='changes'}))
for r in changes[-50:]:
    print(json.dumps({'t':r['t'],'actions':r['actions'],'bow_states':[[m['part'],m.get('enabled'),m.get('opacity'),m.get('socket')] for m in r['bows']]},ensure_ascii=True))
