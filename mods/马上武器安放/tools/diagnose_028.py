from pathlib import Path
import struct,json,collections,hashlib
M=Path(__file__).resolve().parents[1];O=M/'research/fade-failure-0.2.8';O.mkdir(exist_ok=True)
rows=[]
for p in (M/'research/runtime').glob('*0.2.7-24060-*.bin'):
 data=p.read_bytes();data=data[:len(data)//96*96];q=O/p.name
 if not q.exists():q.write_bytes(data)
 if p.name.startswith('frames'):rows=list(struct.iter_unpack('<12Q',q.read_bytes()))
(O/'runtime-tail.jsonl').write_text('\n'.join((M/'research/runtime/MaShangWuQiAnFang.jsonl').read_text().splitlines()[-100:]),encoding='utf8')
counts=collections.Counter((r[2],r[3]) for r in rows);changes=[];last=None
for i,r in enumerate(rows):
 key=(r[2],r[3],r[4],r[10])
 if key!=last:
  changes.append({'index':i,'row':r,'prior':rows[max(0,i-2):i]});last=key
out={'counts':{str(k):v for k,v in counts.items()},'changes':changes}
(O/'FRAME-CHANGES.json').write_text(json.dumps(out,indent=2),encoding='utf8')
print(json.dumps({'counts':out['counts'],'changes':[(x['index'],x['row'][:7],x['row'][10]) for x in changes]},indent=2))
