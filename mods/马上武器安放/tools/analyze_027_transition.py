from pathlib import Path
import json,struct,collections
M=Path(__file__).resolve().parents[1];O=M/'research/fade-blend-0.2.7'
p=sorted((O/'capture').glob('*.jsonl'))[-1]
last=None;transitions=[];types=collections.Counter();errors=[];draw=[]
for line in p.open(encoding='utf8'):
 try:r=json.loads(line)
 except json.JSONDecodeError:continue
 if 'error' in r:errors.append(r['error'])
 for ch in r.get('playback',{}).get('channels',[]):
  if ch['channel']!=0:continue
  chain=ch.get('query_chain',[])
  for n in chain:types[(n['vtable_rva'],n['query_rva'])]+=1
  leaf=chain[-1] if chain else {};req=leaf.get('embedded_request',{});name=req.get('resource_name',{}).get('text','')
  key=(name,req.get('record_id'))
  if key!=last:
   transitions.append({'t':r['t'],'name':name,'request':req.get('record_id'),'channel':ch,'layout':r.get('layout'),'equipment':r.get('equipment')});last=key
  if '_weapon_out_' in name:draw.append({'t':r['t'],'clock':leaf.get('query_fields'),'equipment':r.get('equipment')})
report={'path':str(p),'errors':dict(collections.Counter(errors)),'types':{str(k):v for k,v in types.items()},'transitions':transitions,'draw_samples':draw}
(O/'TRANSITIONS.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps({'types':report['types'],'errors':report['errors'],'transitions':[(x['t'],x['name'],x['request']) for x in transitions],'draw_samples':len(draw)},indent=2))
