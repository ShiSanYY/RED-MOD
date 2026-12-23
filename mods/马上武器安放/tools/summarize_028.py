from pathlib import Path
import json,collections,struct
M=Path(__file__).resolve().parents[1];O=M/'research/fade-failure-0.2.8'
samples=json.loads((O/'TEMPORAL-SAMPLES.json').read_text());groups=collections.defaultdict(list)
for s in samples:
 if len(s['clips'])==2:groups[(s['clips'][0]['resource'],s['clips'][1]['resource'],s['clips'][0]['request'])].append(s)
reports=[]
for key,group in groups.items():
 if key[0]!='0x540e0ebf780' or key[1]!='0x540e0ebfa00':continue
 reports.append({'request':key[2],'samples':len(group),'sequence':[[s['frame'],s['tick']-group[0]['tick'],round(s['clips'][0]['current'],4),round(s['clips'][1]['current'],4),round(s['weights']['0x54'],4),round(s['weights']['0x5c'],4)] for s in group[:24]]})
counts=collections.defaultdict(collections.Counter)
p=M/'research/fade-blend-0.2.7/capture/20260916T024827Z.jsonl'
for line in p.open():
 r=json.loads(line)
 for c in r.get('playback',{}).get('channels',[]):
  if c['channel']==0 and c.get('query_chain'):
   n=c['query_chain'][-1].get('embedded_request',{}).get('resource_name',{}).get('text','')
   if '_lswd_' in n:counts[n.split('/')[-1]][r.get('limb_ik_count')]+=1
report={'draw_to_hold_blend':reports,'IK_counts':{k:dict(v) for k,v in counts.items()}}
(O/'BLEND-SUMMARY.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report,indent=2))
